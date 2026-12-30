"""Reproduce the BAM resonance bars and 14 strain-controlled fatigue tests offline."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import statistics
import sys
from decimal import ROUND_HALF_UP, Decimal
from hashlib import md5, sha256
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/opensolids/observations"
RESEARCH = ROOT / "research"
# Keep the pack builder independent of installed packages and provider loading.
sys.path.insert(0, str(OUT))
from _pins import MANIFEST_SHA256, PILOT_SHA256, RESEARCH_SHA256
from _storage import canonical, checked_id, snapshot

ALLOY = "el-bam-in718"
FATIGUE = "dur-bam"
FATIGUE_ID = "f2bd19ae58cf6cff76a31db6"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
CREDITS = {
    ALLOY: {
        "authors": "Birgit Rehmer, Faruk Bayram, Luis Alexander Ávila Calderón, Gunther Mohr and Birgit Skrotzki",
        "version": "1.1",
        "doi": "10.5281/zenodo.14617176",
        "license": "CC BY 4.0",
        "license_url": LICENSE,
        "changes": "Selected and reorganized workbook values and processing history. Added SI conversions, method bounds and review flags.",
    },
    FATIGUE: {
        "authors": "Luis Ávila and Birgit Skrotzki",
        "version": "1.0",
        "doi": "10.5281/zenodo.23694926",
        "license": "CC BY 4.0",
        "license_url": LICENSE,
        "changes": "Selected 14 graphical fatigue criteria. Reorganized workbook values and cycle extrema. Added amplitude, duration and sensor checks, SI conversions and a history warning.",
    },
}

# Independent controls from J227, the radius extrema through J250 and the
# diagnostic cycle numbers *after* J250 (strain, stress). No clock reconstruction.
AUDIT = {
    "001A06f": (44.1, 13.0, 17.1, [], []),
    "001A07f": (17.6, 530.8, 534.7, [5418, 5419], []),
    "001A14f": (4.9, 531.4, 534.4, [], []),
    "002A02f": (14.2, 350.2, 353.4, [1626], [1625, 1626]),
    "002A15f": (23.0, 12.6, 15.9, [], []),
    "003A01f": (51.0, 349.9, 353.7, [], []),
    "003A18f": (36.4, 12.6, 16.0, [5125], [5125]),
    "004A09f": (94.0, 11.9, 17.2, [], []),
    "004A11f": (91.3, 13.7, 534.7, [], []),
    "004A12f": (6.9, 531.3, 534.4, [], []),
    "2013P04f": (7.1, 531.3, 534.2, [1254], [1254]),
    "2013P05f": (26.3, 350.2, 353.3, [4992], [4992]),
    "2013P06f": (22.2, 350.3, 353.4, [], []),
    "2013P10f": (5.6, 531.0, 534.5, [1487], []),
}
# Example points on a separate sacrificial bar, not in-test gauge readings.
PROFILE = {400: (30, 351, 399, 402, 404), 600: (90, 533, 597, 600, 604)}
SUMMARY = "LCF-PBF-LB-316L-eta-vs.-Nf.lis"
CALIBRATION = "LCF-PBF-LB-316L-T-Profile-Adjustment.lis"
CHEMISTRY = "BAM-chemistry.lis"
SHARED = {CHEMISTRY, SUMMARY, CALIBRATION}


def require(test, message):
    if not test:
        raise ValueError(message)


def read_csv(name):
    manifest = (RESEARCH / "manifest.sha256").read_bytes()
    require(sha256(manifest).hexdigest() == MANIFEST_SHA256, "Review research manifest")
    digests = dict(line.split("  ", 1)[::-1] for line in manifest.decode().splitlines())
    path = RESEARCH / name
    require(sha256(path.read_bytes()).hexdigest() == digests[name], f"Changed {name}")
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def history():
    (summary,) = (
        r
        for r in read_csv("ss_service/fatigue_check.csv")
        if r["specimen"] == "004A11f"
    )
    samples = []
    for row in read_csv("ss_service/waveform.csv"):
        require(row["specimen"] == "004A11f", "Specimen mismatch")
        sample = {}
        for key, value in row.items():
            if key in {"cycle", "samples", "repeated_timestamp_pairs"}:
                sample[key] = int(value)
            elif key == "review":
                sample[key] = value == "yes"
            elif key == "file":
                sample[key] = value
            elif key != "specimen":
                sample[key.replace("sensor", "radius")] = float(value)
        samples.append(sample)
    require(
        len(samples) == 7 and sum(r["samples"] for r in samples) == 41178,
        "Unexpected cycle data",
    )
    return {
        "nominal_temperature_degC": int(summary["nominal_T"]),
        "radius_target_degC": 533,
        "radius_calibration": {
            "sacrificial_specimen": True,
            "minute": 90,
            "radius_degC": 533,
            "gauge_top_middle_bottom_degC": [597, 600, 604],
        },
        "sensor_locator": "004A11f!J137,J153:J154,J213:J219 and profile adjustment, minute 90",
        "summary_labeled_amplitude_pct": float(
            summary["summary_labeled_amplitude_pct"]
        ),
        "strain_range_pct": float(summary["range_pct"]),
        "strain_amplitude_pct": float(summary["amplitude_pct"]),
        "median_range_to_criterion_pct": float(summary["median_range_to_nf_pct"]),
        "strain_review_cycles": list(
            map(int, summary["strain_review_cycles_to_nf"].split("|"))
        ),
        "stress_same_sign_cycles": list(
            map(int, summary["stress_same_sign_cycles_to_nf"].split("|"))
        ),
        "criterion_cycles": int(summary["nf_cycles"]),
        "end_cycles": int(summary["last_cycle"]),
        "broken": summary["broken"] == "Yes",
        "uninterrupted_isothermal_verified": False,
        "cycles": samples,
        "interpretation": (
            "The summary calls the full range amplitude. Use half the difference of the signed limits. "
            "The 10% maximum-stress change criterion is distinct from test end and fracture. "
            "Cycles 7001 and 7002 span more than 522 s each with large drops at the radius sensor. "
            "Cycle 14002 also has anomalous extrema. The workbook records no applicable interruption "
            "in J30–33. Cause and cycle-by-cycle gauge temperatures remain unresolved."
        ),
    }


def case_detail(row, load, summary, files):
    name = load["specimen_id"]
    duration, low, high, post_strain, post_stress = AUDIT[name]
    temperature = summary["nominal_T"]
    nominal = None if temperature == "RT" else int(temperature)
    profile = PROFILE.get(nominal)
    nf, end = int(summary["nf_cycles"]), int(summary["last_cycle"])
    amplitude = Decimal(load["strain_max_pct"])
    require(
        row["locator"] == name + "!J250"
        and row["temperature"] == load["temperature"] == temperature
        and row["T_K"] == (None if nominal is None else nominal + 273.15)
        and row["property"] == "fatigue_life_cycles"
        and row["value"] == str(nf)
        and nf == row["value_SI"] < end
        and load["end_cycles"] == str(end)
        and load["broken"] == summary["broken"]
        and load["endpoint"] == "maximum_stress_change_10pct"
        and load["strain_rate_per_s"] == "0.001"
        and amplitude
        == -Decimal(load["strain_min_pct"])
        == Decimal(summary["amplitude_pct"])
        and amplitude * 2
        == Decimal(load["strain_range_pct"])
        == Decimal(summary["summary_labeled_amplitude_pct"])
        == Decimal(summary["range_pct"]),
        f"Conflicting test fields for {name}",
    )
    # At 0.001/s each triangular cycle traverses the range twice.
    hours = 4 * amplitude * nf / 100 / Decimal(load["strain_rate_per_s"]) / 3600
    require(
        hours.quantize(Decimal(".1"), rounding=ROUND_HALF_UP) == Decimal(str(duration)),
        name,
    )
    if row["row_id"] == FATIGUE_ID:
        require(name == "004A11f" and row["hold_ids"] == "bam-interruption", name)
        return {}  # Retain the original history and seven supporting inputs.
    require(
        not any(
            [
                row["hold_ids"],
                summary["strain_review_cycles_to_nf"],
                summary["stress_same_sign_cycles_to_nf"],
            ]
        ),
        name,
    )
    support = [
        f
        for f in files
        if f["filename"] in SHARED or f["filename"] == name + "-LCF-MaxMin.lis"
    ]
    require(len(support) == 4, name)
    flags = list(filter(None, row["flags"].split("|")))
    flags.append("graphical criterion only")
    if not nominal:
        flags.append("summary labels RT as 25 °C")
    if summary["broken"] == "No":
        flags.append("unbroken at test end")
    elif load["break_location"] != "within gauge length":
        flags.append("review fracture location")
    row["flags"] = "|".join(flags)
    row["notes"] = (
        "J206 graphical criterion. No fracture life assigned. "
        "Only the bottom radius temperature was recorded. "
        "MaxMin series checked, full time history unverified."
    )
    return {
        "support": support,
        "transformations": [
            "Graphical maximum-stress criterion. Strain amplitude from half the signed-limit range. No gauge temperature reconstruction."
        ],
        "history": {
            "nominal_temperature_degC": nominal,
            "summary_temperature_degC": int(summary["summary_degC"]),
            "radius_target_degC": profile[1] if profile else None,
            "radius_calibration": {
                "sacrificial_specimen": True,
                "minute": profile[0],
                "radius_degC": profile[1],
                "gauge_top_middle_bottom_degC": list(profile[2:]),
            }
            if profile
            else None,
            "sensor_locator": name + "!J137,J150,J153:J154,J213:J219",
            "radius_extrema_to_criterion_degC": [low, high],
            "summary_labeled_amplitude_pct": float(
                summary["summary_labeled_amplitude_pct"]
            ),
            "strain_range_pct": float(summary["range_pct"]),
            "strain_amplitude_pct": float(amplitude),
            "median_range_to_criterion_pct": float(summary["median_range_to_nf_pct"]),
            "strain_review_cycles": [],
            "stress_same_sign_cycles": [],
            "post_criterion_strain_review_cycles": post_strain,
            "post_criterion_stress_same_sign_cycles": post_stress,
            "criterion_cycles": nf,
            "end_cycles": end,
            "broken": summary["broken"] == "Yes",
            "reported_duration_h": duration,
            "interruption_fields_J30_J33": "Not applicable",
            "uninterrupted_isothermal_verified": False,
            "cycles": [],
            "interpretation": (
                "The summary labels full range as amplitude. The 10% maximum-stress criterion "
                "precedes test end. J227 agrees with nominal cycling to criterion only. "
                "The MaxMin file covers all cycles, without timestamps. No individual waveform "
                "samples were reviewed. The workbook lists no applicable interruption. "
                + (
                    "Gauge temperatures during testing are unknown. The profile was measured separately."
                    if nominal
                    else "Retain RT. The summary gives 25 °C. The radius channel is outside the stated 300–1000 °C calibration range."
                )
            ),
        },
    }


def attachments(files):
    support = [
        {
            "filename": row["path"].split("/")[-1],
            "url": row["origin"],
            "sha256": row["sha256"],
        }
        for row in read_csv("archive.csv")
        if row["reference"].startswith("support/elasticity/")
    ]
    fatigue = [
        row
        for row in files
        if row["filename"].startswith("004A11f-") or row["filename"] in SHARED
    ]
    require(
        len(support) == 2 and len(fatigue) == 7, "Review attribution and input scope"
    )
    return {ALLOY: support, FATIGUE: fatigue}


def build(path):
    tables, digest = snapshot(path)
    require(digest == RESEARCH_SHA256, "Review research database revision")
    data = {key: [] for key in tables}
    rows = [row for row in tables["observations"] if row["source_id"] in CREDITS]
    require(len(rows) == 234, "Review pilot selection")
    ids = {checked_id(r) for r in rows}
    conditions = {r["condition_id"] for r in rows}
    require(len(conditions) == 11 and len(ids) == len(rows), "Changed condition groups")
    data["observations"] = rows
    data["sources"] = [s for s in tables["sources"] if s["source_id"] in CREDITS]
    for src in data["sources"]:
        require(
            src["doi"] == CREDITS[src["source_id"]]["doi"]
            and src["rights"]
            in {"Creative Commons Attribution 4.0 International", "CC BY 4.0"},
            "Unreviewed source",
        )
    for key in ("screening", "row_holds"):
        data[key] = [r for r in tables[key] if r["row_id"] in ids]
    data["holds"] = [h for h in tables["holds"] if h["rule"] == "bam-interruption"]
    data["conditions"] = [
        c for c in tables["conditions"] if c["condition_id"] in conditions
    ]
    data["chemistry"] = [
        r
        for r in tables["chemistry"]
        if r["condition_id"] in conditions and r["source_id"] == FATIGUE
    ]
    data["loading"] = [r for r in tables["loading"] if r["source_id"] == FATIGUE]
    require(
        len(data["loading"]) == 14
        and len(data["sources"]) == 2
        and data["row_holds"] == [{"rule": "bam-interruption", "row_id": FATIGUE_ID}]
        and all(
            r["event_observed"] == 1 and r["life_unit"] == "cycle"
            for r in data["loading"]
        ),
        "Unexpected pilot sources",
    )
    files = read_csv("ss_service/inputs.csv")
    summaries = {r["specimen"]: r for r in read_csv("ss_service/fatigue_check.csv")}
    loads = {r["locator"]: json.loads(r["details_json"]) for r in data["loading"]}
    require(
        summaries.keys() == AUDIT.keys() == {r["specimen_id"] for r in loads.values()},
        "BAM specimen set",
    )
    details = {uid: {} for uid in ids}
    for row in rows:
        if row["source_id"] == FATIGUE:
            load = loads[row["locator"]]
            details[row["row_id"]] = case_detail(
                row, load, summaries[load["specimen_id"]], files
            )
    # The original 221 rows and their ancillary tables must remain identical.
    original = dict(data)
    for key in ("observations", "screening"):
        original[key] = [r for r in data[key] if not details[r["row_id"]]]
    original["loading"] = [r for r in data["loading"] if r["locator"] == "004A11f!J250"]
    require(
        sha256(canonical(original)).hexdigest()
        == "c4043d1ecf51303737e58a82a9661d0c6d5e20d2691664f75fb7c55e5780e10c",
        "Original pilot tables changed",
    )
    return {
        "credits": CREDITS,
        "tables": data,
        "support": attachments(files),
        "row_details": details,
        "history": history(),
    }


def raw_files(root):
    """Check archived bytes before parsing. Zenodo additionally publishes MD5 for complete files."""
    inputs = {r["filename"]: r for r in read_csv("ss_service/inputs.csv")}
    archive = {r["path"]: r["sha256"] for r in read_csv("archive.csv")}
    archive["elasticity/zenodo.json"] = (
        "09f30198a7f4b597e8d902a2303570faa7111a88fb1325712a0d13d603825459"
    )

    def read(rel):
        path = root / rel
        require(
            path.resolve().is_relative_to(root.resolve()) and not path.is_symlink(),
            path,
        )
        data = path.read_bytes()
        require(
            sha256(data).hexdigest() == archive[rel], f"Unexpected SHA-256 for {rel}"
        )
        return data

    def inventory(rel, sid):
        record = json.loads(read(rel))
        meta = record["metadata"]
        require(
            record["doi"] == CREDITS[sid]["doi"]
            and meta["license"]["id"] == "cc-by-4.0"
            and meta["access_right"] == "open"
            and meta["version"] == CREDITS[sid]["version"],
            rel,
        )
        return {r["key"]: r for r in record["files"]}

    def complete(data, spec):
        require(
            len(data) == spec["size"]
            and spec["checksum"]
            == "md5:" + md5(data, usedforsecurity=False).hexdigest(),
            spec["key"],
        )
        return data

    alloy = inventory("elasticity/zenodo.json", ALLOY)
    for filename in alloy:
        complete(read("elasticity/" + filename), alloy[filename])
    read("elasticity/methods.pdf")
    refs = inventory("durability/23694926.json", FATIGUE)
    workbook = complete(
        read("durability/316.xlsx"), refs["LCF-PBF-LB-316L_MD-TR_v1.0.xlsx"]
    )
    files = {}
    for name, r in inputs.items():
        if r["kind"] not in {"complete BAM file", "inclusive byte range"}:
            continue
        spec = refs[r["url"].split("/")[-2]]
        data = files[name] = read("ss_service/" + name)
        require(
            spec["links"]["self"] == r["url"]
            and spec["size"] == int(r["source_bytes"])
            and sha256(data).hexdigest() == r["sha256"],
            name,
        )
        if r["kind"] == "complete BAM file":
            complete(data, spec)
        else:
            start, stop = int(r["first_byte"]), int(r["last_byte"])
            require(
                spec["key"] == "004A11f-LCF-TestData.lis"
                and 0 <= start < stop < spec["size"]
                and len(data) == stop - start + 1,
                name,
            )
    require(len(files) == 20, "Incomplete BAM inventory")
    return read("elasticity/IN718_final.xlsx"), workbook, files


def check_sheet(j, load, name, summary):
    rt = load["temperature"] == "RT"
    broken = load["broken"] == "Yes"
    controls = {
        4: name,
        7: "ISO 12106:2017",
        8: "Room temperature" if rt else load["temperature"],
        11: load["strain_range_pct"],
        12: load["ratio"],
        13: load["strain_min_pct"],
        14: load["strain_max_pct"],
        15: load["waveform"],
        16: load["strain_rate_per_s"],
        17: "Tension",
        18: load["control"],
        19: "Not applicable",
        20: "Change of 10 % in the maximum stress",
        21: "14",
        22: "Test piece break" if broken else "Test piece failure",
        23: "Test piece broken" if broken else "Test piece failed",
        26: "2 kN",
        27: "0 kN",
        29: "Air",
        **{i: "Not applicable" for i in range(30, 34)},
        38: "PBF-LB/M/316L",
        57: "Heat treated at 450 °C for 4 h. Cooling in furnace. Argon atmosphere.",
        95: "Polished",
        150: "300 - 1000 °C",
        153: "Outside",
        154: "Thermocouple 1: Transition radius at bottom",
        210: load["gauge_diameter_mm"],
        211: "10",
        212: "12",
        223: "Not applicable" if rt else "5 min",
        224: "Not applicable" if rt else "20 min",
        227: str(AUDIT[name][0]),
        228: load["end_cycles"],
        230: load["broken"],
        231: load["break_location"],
        250: summary["nf_cycles"],
    }
    for i, value in controls.items():
        require(j[i] == value, f"{name}!J{i} expected {value}, found {j[i]}")
    for i, parts in {
        43: ["275 W", "50 µm", "120 µm", "700 mm/s", "90°"],
        75: ["MeasuredChem.Comp"],
        98: ["load axis are aligned"],
        137: ["sacrificial test piece"],
        206: ["determined graphically"],
        213: ["351°C", "533 °C"],
        219: ["only one thermocouple"],
    }.items():
        require(all(part in j[i] for part in parts), f"{name}!J{i}")


def check_extrema(data, j, summary, selected):
    name = j[4]
    records = csv.reader(io.StringIO(data.decode()), delimiter="\t")
    header = [next(records) for _ in range(38)]
    # Row labels and units, then redundant metadata common to the two files.
    require(
        header[35][0] == "[MAX-MIN]"
        and header[37] == ["Nr", "MPa", "MPa", "%", "%", "°C", "°C"],
        name,
    )
    for line, cell in [
        (5, 4),
        (7, 8),
        (8, 12),
        (9, 13),
        (10, 14),
        (11, 15),
        (12, 16),
        (23, 210),
        (26, 228),
        (27, 227),
        (28, 250),
        (30, 230),
        (31, 231),
    ]:
        require(header[line][3] == j[cell], f"{name} MaxMin line {line + 1}")
    nf = int(j[250])
    amplitude = Decimal(j[14])
    spans = []
    strain, stress, post_strain, post_stress = [], [], [], []
    lo, hi = math.inf, -math.inf
    count = 0
    for count, row in enumerate(filter(bool, records), 1):
        cycle, smax, smin, emax, emin, tmax, tmin = row
        stress_pair = float(smax), float(smin)
        e1, e2 = Decimal(emax), Decimal(emin)
        t1, t2 = float(tmax), float(tmin)
        require(
            int(cycle) == count
            and stress_pair[0] >= stress_pair[1]
            and e1 >= e2
            and t1 >= t2
            and all(map(math.isfinite, (*stress_pair, e1, e2, t1, t2))),
            f"{name} cycle {count}",
        )
        if count <= nf:
            spans.append(e1 - e2)
            lo, hi = min(lo, t2), max(hi, t1)
        if max(abs(e1 - amplitude), abs(e2 + amplitude)) > amplitude / 20:
            (strain if count <= nf else post_strain).append(count)
        if stress_pair[0] <= 0 or stress_pair[1] >= 0:
            (stress if count <= nf else post_stress).append(count)
        if name == "004A11f" and count in selected:
            selected[count] = tuple(map(float, row[1:]))
    require(
        count == int(j[228])
        and statistics.median(spans) == Decimal(summary["median_range_to_nf_pct"])
        and "|".join(map(str, strain)) == summary["strain_review_cycles_to_nf"]
        and "|".join(map(str, stress)) == summary["stress_same_sign_cycles_to_nf"]
        and (lo, hi, post_strain, post_stress) == AUDIT[name][1:],
        name + " extrema diagnostics",
    )
    return count


def check_windows(files, cycles, selected):
    header = files["004A11f-0-4095.part"]
    require(
        b"Test ID\t\t\t004A11f" in header
        and b"Time\tCycle\tEngineering stress\tEngineering strain\tTemperature"
        in header,
        "Waveform column order",
    )
    for filename in {s["file"] for s in cycles}:
        # Truncated lines and partial cycles at either edge are deliberately excluded.
        points = [
            tuple(map(float, line.split()))
            for line in files[filename].splitlines()[1:-1]
        ]
        require(
            all(len(p) == 5 and all(map(math.isfinite, p)) for p in points), filename
        )
        require(
            all(
                p[0] <= q[0] and q[1] - p[1] in (0, 1) and p != q
                for p, q in pairwise(points)
            ),
            filename,
        )
        for sample in cycles:
            if sample["file"] != filename:
                continue
            c = sample["cycle"]
            block = [p for p in points if p[1] == c]
            require(
                points[0][1] < c < points[-1][1] and len(block) == sample["samples"], c
            )
            times = [p[0] for p in block]
            require(
                times[0] == sample["first_s"]
                and times[-1] == sample["last_s"]
                and round(times[-1] - times[0], 3) == sample["span_s"]
                and len(times) - len(set(times)) == sample["repeated_timestamp_pairs"],
                c,
            )
            measured = tuple(
                f(p[i] for p in block) for i in (2, 3, 4) for f in (max, min)
            )
            reported = tuple(
                sample[f"{bound}_{key}"]
                for key in ("MPa", "strain_pct", "radius_degC")
                for bound in ("max", "min")
            )
            require(measured == reported == selected[c], f"Cycle {c} extrema")


def verify_raw(root, pack):
    from contextlib import closing

    from openpyxl import load_workbook

    alloy, workbook, files = raw_files(root)
    tables = pack["tables"]
    with closing(load_workbook(io.BytesIO(alloy), data_only=True)) as book:
        for row in tables["observations"]:
            if row["source_id"] != ALLOY:
                continue
            name, cell = row["locator"].split("!")
            sheet = book[name]
            require(
                sheet[cell].value == int(row["value"])
                and sheet["A" + cell[1:]].value == int(row["temperature"])
                and sheet[cell[0] + "2"].value == row["unit"] == "GPa",
                row["locator"],
            )
    (chemistry,) = tables["chemistry"]
    assay = [
        line.split("\t")
        for line in files[CHEMISTRY].decode().splitlines()[2:]
        if line.strip()
    ]
    require(
        len(assay) == 11
        and all(chemistry[el + "_wt_pct"] == value for el, value, *_ in assay),
        "BAM chemistry",
    )
    for profile in PROFILE.values():
        require(
            "\t".join(map(str, profile)) + "\t" in files[CALIBRATION].decode(), profile
        )
    lines = files[SUMMARY].decode("latin1").splitlines()
    require("strain amplitude" in lines[0] and "Cycles" in lines[1], "Summary headers")
    labels = {
        name: values
        for name, *values in [r.split("\t") for r in lines[2:] if r.strip()]
    }
    checks = {r["specimen"]: r for r in read_csv("ss_service/fatigue_check.csv")}
    loads = {r["locator"]: json.loads(r["details_json"]) for r in tables["loading"]}
    cycles = pack["history"]["cycles"]
    selected = {r["cycle"]: None for r in cycles}
    total = 0
    with closing(
        load_workbook(io.BytesIO(workbook), read_only=True, data_only=True)
    ) as book:
        require(
            set(book.sheetnames) == labels.keys() == AUDIT.keys(),
            "Unmatched fatigue sheets",
        )
        for sheet in book:
            name = sheet.title
            summary = checks[name]
            require(
                labels[name]
                == [
                    summary["summary_degC"],
                    summary["summary_labeled_amplitude_pct"],
                    summary["nf_cycles"],
                ],
                name,
            )
            j = {
                i: r[0]
                for i, r in enumerate(
                    sheet.iter_rows(
                        min_col=10, max_col=10, max_row=250, values_only=True
                    ),
                    1,
                )
            }
            check_sheet(j, loads[name + "!J250"], name, summary)
            total += check_extrema(
                files[name + "-LCF-MaxMin.lis"], j, summary, selected
            )
    require(total == 164928, "Missing cycles")
    check_windows(files, cycles, selected)
    print(
        "Checked 220 modulus cells, 14 fatigue sheets, 164,928 cycle extrema rows and 41,178 selected waveform samples."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--write", action="store_true", help="Regenerate only the pinned pilot"
    )
    parser.add_argument(
        "--raw",
        type=Path,
        help="Check archived BAM inputs, including both workbooks (requires openpyxl)",
    )
    args = parser.parse_args()
    pack = build(args.database)
    if args.raw:
        verify_raw(args.raw, pack)
    data = (
        json.dumps(pack, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Pilot SHA-256", digest)
    require(digest == PILOT_SHA256, "Review generated pilot before changing the pin")
    path = OUT / "pilot.json"
    if args.write:
        path.write_bytes(data)
    require(path.read_bytes() == data, "Pack differs from source")
    print("Matched 234 observations spanning 11 conditions in 2 BAM datasets")


if __name__ == "__main__":
    main()
