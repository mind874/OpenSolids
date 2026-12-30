"""Verify the 54 NIST IN718 rotating bending observations offline.

Use --raw .research-work for independent checks against the archived NIST
metadata, logbook, plot definitions, methods manuscript and instrument exports.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_bending"
sys.path[:0] = [str(OBS), str(OUT)]
from _bending_pin import BENDING_SHA256
from _pins import RESEARCH_SHA256
from _storage import checked_id, snapshot

LOG, PLOT, PAPER = "nl-kafka-log", "nl-kafka-plot", "nl-kafka-paper"
BOOK, EXPORT, SCRIPT = (
    "RBF_Results_30um.xlsx",
    "RBF_Results_30um.csv",
    "Fig8_SN_plotting.m",
)
GUIDE, CAPTURES, META = "fatigue_data_readme.txt", "logs.zip", "nist.json"
SHEET = "30um Layer Height"
NIST = "National Institute of Standards and Technology"
DOI = "10.18434/mds2-3044"
METHODS = "10.1016/j.ijfatigue.2023.107872"
TERMS = "https://www.nist.gov/open/license"
PDF = "https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=936456"
FILES = {
    BOOK: "5b03cd4ab7c12ebbdb17cf4b9ca68cc50bd23b5990c1280612d02f992922f174",
    EXPORT: "e4f96731bf6d1f54e72582bc4f9e8cd76f389e48c39029b4f81e5b0b5370fa1f",
    SCRIPT: "f55d2806456835717fcf9f0b883374e3c43be350e725ba5f77cce550a0b5b449",
    GUIDE: "725f5ea26a157ee58632fa907818b32f14af91dac73e4c850329533c16a812d6",
    CAPTURES: "9639f1d47aa9d99929e53de0c100bc8ca74664af78d127e822e7999ffb5e3de4",
    META: "8b95a9e48312932f804c425bc7cd35c9795baac94726b7c04e6d31131396bbb0",
    "kafka.pdf": "3d81fe68ad52791c511cdd68d27d516e8d1829845ae7441a36f9527e8c5c4002",
}
BASE = "https://data.nist.gov/od/ds/"
URLS = {
    **{k: BASE + "ark:/88434/mds2-3044/fatigue_data/" + k for k in (BOOK, EXPORT)},
    GUIDE: BASE + "ark:/88434/mds2-3044/fatigue_data/readme.txt",
    SCRIPT: BASE + "mds2-3044/fatigue_data%2F" + SCRIPT,
    CAPTURES: BASE + "mds2-3044/fatigue_data%2FIN718_30um_RBF_test_logs.zip",
    META: "https://data.nist.gov/od/id/mds2-3044",
    "kafka.pdf": PDF,
}
AUTHORS = (
    "Orion Landauer Kafka, Jake Benzing, Nicholas Derimow, Philipp Schumacher, "
    "Lucas Koepke, Chad Beamer, Donald Godfrey, Nikolas Hrabe"
)
RECORD = {
    "authors": AUTHORS,
    "version": f"{NIST} (NIST), mds2-3044 v1.0.3 (2023), accessed 2026-12-29",
    "doi": DOI,
    "license_url": TERMS,
}
CREDITS = {
    LOG: {
        **RECORD,
        "license": "NIST terms for non-SRD data",
        "changes": (
            "OpenSolids, 2026-12-29. Selected 54 NIST logbook counts, calculated mean diameters, "
            "converted nominal stresses to Pa and recorded method and review flags. Retained end counts "
            "and represented runouts by the published lower bound, distinguishing inferred status. "
            "No endorsement or warranty by NIST. Check accuracy, currency, terms and suitability."
        ),
    },
    PLOT: {
        **RECORD,
        "license": "NIST software terms, citation only",
        "changes": "Status and count cross-check only. No software or figures reproduced.",
    },
    PAPER: {
        "authors": AUTHORS.replace("Landauer", "L."),
        "version": "International Journal of Fatigue (2023), article 107872, NIST manuscript",
        "doi": METHODS,
        "license": "Publication rights retained, citation only",
        "license_url": PDF,
        "changes": "Cited for preparation, geometry, testing and stop definitions. No publication content reproduced.",
    },
}
LIMIT = 10_000_000
INFERRED = {"3.4", "4.4", "10.4", "20.2"}
DISPUTE = "1bad6cb52a00e24f45bec856"
# Workbook suffix -> C column, condition, plot series and event/runout totals.
GROUPS = {
    "1": ("2-border", "nl-718-two", "two_contour_30", (8, 6)),
    "2": ("1-border", "nl-718-one", "one_contour_30", (12, 4)),
    "3": ("0-border (hatch only)", "nl-718-zero", "zero_contour_30", (13, 1)),
    "4": ("Cylinder", "nl-718-polished", "polished_30", (5, 5)),
}
CAUTIONS = {
    "1.1": "possible force bias",
    "1.4": "possible anomaly",
    "3.2": "possible fillet failure or warping",
    "5.3": "no separation",
    "6.2": "multiple restarts",
    "6.4": "disputed count",
    "8.2": "possible fillet failure",
    "17.2": "possible fillet failure",
}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def support(filename, locator):
    return {"url": URLS[filename], "sha256": FILES[filename], "locator": locator}


def raw_files(folder):
    files = {}
    for name, expected in FILES.items():
        files[name] = (folder / name).read_bytes()
        require(
            sha256(files[name]).hexdigest() == expected, f"Review changed input {name}"
        )
    record = json.loads(files[META])
    require(
        (record["doi"], record["version"], record["license"])
        == ("doi:" + DOI, "1.0.3", TERMS)
        and record["accessLevel"] == "public"
        and record["status"] == "available"
        and ", ".join(" ".join(a["fn"].split()) for a in record["authors"]) == AUTHORS
        and [a["affiliation"][0]["title"] for a in record["authors"]]
        == [
            NIST,
            NIST,
            NIST,
            "SLM Solutions",
            NIST,
            "Quintus Technologies",
            "SLM Solutions",
            NIST,
        ],
        "Recheck edition, contributors and rights",
    )
    manifest = {
        c["downloadURL"]: c["checksum"] for c in record["components"] if "checksum" in c
    }
    for name in (BOOK, EXPORT, SCRIPT, GUIDE, CAPTURES):
        checksum = manifest[URLS[name]]
        require(
            checksum["algorithm"]["tag"] == "sha256"
            and checksum["hash"] == FILES[name],
            name,
        )
    return files


def check_methods(files):
    import pymupdf

    with pymupdf.open(stream=files["kafka.pdf"], filetype="pdf") as pdf:
        require(len(pdf) == 36, "Review manuscript edition")
        for page, anchors in {
            9: (
                "Table 3",
                "1065 °C",
                "1150 °C",
                "1066 °C",
                "718 °C",
                "621 °C",
                "ADMET",
            ),
            10: (
                "6000 RPM",
                "100 Hz",
                "R = −1",
                "28 °C",
                "32 °C",
                "50 %",
                "107 cycles",
                "304 730 636",
            ),
            16: ("107 cycles", "hollow"),
            27: ("OLK:", "data curation", "AM builds", "heat treatments"),
            28: ("SLM Solutions", "after production"),
        }.items():
            text = " ".join(pdf[page - 1].get_text().split())
            require(
                all(a in text for a in anchors),
                f"Review methods or authorship p. {page}",
            )


def check_plot(script, pairs):
    # Compare distributions including duplicates. The plot has no specimen keys.
    plotted = Counter()
    text = script.decode("utf-8")
    for _, cid, matrix, _ in GROUPS.values():
        hit = re.search(r"^" + matrix + r" = \[([^\]]+)\];", text, re.MULTILINE)
        require(
            hit and all(matrix + "(1,:)" + op + "10^7" in text for op in (">=", "<")),
            matrix,
        )
        counts, stresses, _ = hit[1].replace("...", "").split(";")
        lives = [LIMIT if v.strip() == "10^7" else int(v) for v in counts.split(",")]
        peaks = [int(v) for v in stresses.split(",")]
        if cid == "nl-718-polished":
            require((peaks[5], lives[5]) == (700, 396199), "Check polished column 6")
        plotted.update((cid, stress, n) for stress, n in zip(peaks, lives, strict=True))
    require(
        pairs - plotted == {("nl-718-polished", 700, 396119): 1}
        and plotted - pairs == {("nl-718-polished", 700, 396199): 1},
        "Review plot discrepancies",
    )


def check_captures(archive, targets):
    # Sampling files can check specimen membership and the disputed trace,
    # but their Cycle field cannot corroborate any terminal count.
    hashes = {}
    samples = 0
    with ZipFile(io.BytesIO(archive)) as files:
        for name in files.namelist():
            if not name.endswith(".csv"):
                continue
            match = re.fullmatch(
                r"30um/IN718_(?:30um_)?(\d+)[p.](\d)(?:_buffer_full|_test2)?\.csv", name
            )
            require(match, name)
            specimen = ".".join(match.groups())
            raw = files.read(name)
            hashes.setdefault(specimen, []).append(sha256(raw).hexdigest())
            # Five CSVs have a separate metadata footer after a blank line.
            lines = raw.strip().split(b"\n\n", 1)[0].splitlines()
            samples += len(lines) - 1
            require(
                lines[0].endswith(b", Cycle")
                and 1 < len(lines) <= 15_000
                and all(s.endswith(b", 1") for s in lines[1:]),
                name,
            )
            if specimen == "6.4":
                time, force, *_ = map(float, lines[-1].split(b","))
                require(
                    (time, force) == (4040, 76.78)
                    and round(100 * force / targets[specimen], 3) == 83.596,
                    name,
                )
    require(
        samples == 538351
        and hashes.keys() == targets.keys()
        and {k for k, v in hashes.items() if len(v) > 1} == {"1.1", "6.2"}
        and sum(map(len, hashes.values())) == 56
        and len(set(hashes["1.1"])) == 1
        and len(set(hashes["6.2"])) == 2,
        "Check duplicate 1.1 and restarted 6.2 captures",
    )


def check_raw(folder, by_id):
    from openpyxl import load_workbook

    files = raw_files(folder)
    check_methods(files)
    export = list(
        csv.reader(io.StringIO(files[EXPORT].decode("utf-8-sig")), strict=True)
    )
    book = load_workbook(io.BytesIO(files[BOOK]), data_only=True)
    require(
        book.properties.creator
        == book.properties.lastModifiedBy
        == "Kafka, Orion L. (Fed)",
        "Review authorship of the NIST logbook",
    )
    sheet = book[SHEET]
    require(
        sheet.max_row == len(export) == 71
        and sheet["I1"].value == "Cycles to failure"
        and "MPa" in sheet["G1"].value
        and "Stress variability" == sheet["N1"].value,
        SHEET,
    )
    targets, pairs = {}, Counter()
    for index, csv_row in enumerate(export[1:], 2):
        cells = sheet[index]
        values = [c.value for c in cells]
        specimen = csv_row[1]
        for col in (0, 1, 2, 3, 4, 5, 6, 8, 10, 11, 12):
            value = values[col]
            require(
                csv_row[col] == ("" if value is None else str(value)),
                cells[col].coordinate,
            )
        peak, target, end = values[6:9]
        if end is None:
            require(specimen not in by_id, f"Empty count for {specimen}")
            continue
        row, load, history = by_id[specimen]
        group, cid, _, _ = GROUPS[specimen.split(".")[1]]
        mean_mm = sum(values[3:6]) / 3
        target_n = peak * 1e6 * math.pi * (mean_mm / 1000) ** 3 / 1.6
        require(
            cells[1].fill.fgColor.value != "FFFF0000"
            and values[0] == 30
            and values[2] == group
            and cid == row["condition_id"]
            and history["workbook_row"] == index
            and peak == int(load["max_stress_MPa"])
            and type(end) is int
            and end == history["end_cycles"]
            and min(end, LIMIT) == row["value_SI"]
            and round(mean_mm, 6) == float(load["gauge_diameter_mm"])
            and abs(target_n - target) < 1e-10
            and abs(float(csv_row[7]) - target) < 1e-6,
            f"Review logbook row {index}",
        )
        note = csv_row[10].lower()
        if "runout" in note:
            basis = "explicit_runout"
        elif end >= LIMIT:
            require(not note, f"Unexpected K{index}")
            basis = "inferred_runout"
        else:
            basis = "load_drop_by_protocol"
        require(
            history["status_basis"] == basis
            and ("restarted" in note) == (specimen == "6.2")
            and ("not separated" in note) == (specimen == "5.3")
            and ("fillet" in note) == (specimen in {"3.2", "8.2", "17.2"})
            and ("anomalous" in note) == (specimen == "1.4")
            and ("cables" in csv_row[11]) == (specimen == "1.1"),
            f"K–L {index}",
        )
        spread = history["stress_variability_MPa"]
        if spread is None:
            require(
                specimen == "1.4"
                and values[12] is values[13] is None
                and not csv_row[13],
                specimen,
            )
        else:
            require(
                float(csv_row[13]) == spread
                and abs(spread - values[13]) < 1e-7
                and abs(values[13] - values[12] * peak / (2 * target_n)) < 1e-10,
                f"N{index}",
            )
        require(specimen not in targets, f"Repeated specimen {specimen}")
        targets[specimen] = target
        pairs[cid, peak, min(end, LIMIT)] += 1
    book.close()
    require(targets.keys() == by_id.keys(), "Missing workbook tests")
    check_plot(files[SCRIPT], pairs)
    check_captures(files[CAPTURES], targets)
    print(
        "Verified NIST metadata, manuscript, 70 logbook rows, 54 plot pairs (one hold) and 56 captures"
    )


def annotate(row, loading):
    load = json.loads(loading["details_json"])
    specimen = load["specimen_id"]
    _, cid, matrix, _ = GROUPS[specimen.split(".")[1]]
    locator = re.fullmatch(
        r"30um Layer Height!I(\d+) \| specimen (\d+\.\d)", row["locator"]
    )
    end, peak = int(load["end_cycles"]), int(load["max_stress_MPa"])
    censor = end >= LIMIT
    count = min(end, LIMIT)
    disputed = specimen == "6.4"
    plotted = 396199 if disputed else count
    column = "_ro" if censor else "_no_ro"
    require(
        locator
        and locator[2] == specimen
        and cid == row["condition_id"]
        and 250 <= peak <= 700
        and end > 0
        and loading["life_unit"] == "cycle"
        and loading["event_observed"] == int(not censor)
        and load
        == {
            "case_id": "nl-" + specimen.replace(".", "-"),
            "specimen_id": specimen,
            "mode": "rotating_beam_fatigue",
            "control": "force",
            "frequency_Hz": "100",
            "max_stress_MPa": str(peak),
            "ratio": "-1",
            "ratio_kind": "stress",
            "endpoint": "load_drop_50pct",
            "end_cycles": str(end),
            "gauge_diameter_mm": load["gauge_diameter_mm"],
            "protocol_source_id": PAPER,
            "status_source_id": PLOT,
            "status_locator": f"{matrix} rows 1–2, {matrix}{column} | {peak} MPa, {plotted} cycles",
            **({"broken": "No"} if specimen == "5.3" else {}),
        },
        f"Check loading {specimen}",
    )
    require(
        row["property"] == "fatigue_life_cycles"
        and row["n"] == "1"
        and row["unit"] == row["unit_SI"] == "1"
        and row["value"] == str(count)
        and row["value_SI"] == count
        and row["basis"] == ("derived" if censor else "measured")
        and row["statistic"]
        == (
            "right-censored runout at published limit"
            if censor
            else "criterion reached"
        )
        and row["T_K"] is row["uncertainty_SI"] is None
        and row["temperature"]
        == row["temperature_unit"]
        == row["uncertainty"]
        == row["uncertainty_kind"]
        == "",
        f"Check count or missing fields {specimen}",
    )
    require(
        row["hold_ids"] == ("ni-cycles" if disputed else "")
        and (row["row_id"] == DISPUTE) == disputed,
        f"Check holds {specimen}",
    )
    flags = (["specific hold"] if disputed else []) + ["test T unspecified"]
    if censor:
        flags.append("right censored")
    require(row["flags"] == "|".join(flags), f"Review flags {specimen}")
    basis = "load_drop_by_protocol"
    steps = [
        "Mean caliper diameter from D–F rounded to six decimal places in mm. Converted nominal G stress from MPa to Pa.",
        "Used the paper and plotting rule for endpoint classification. Instrument captures cannot verify terminal counts.",
    ]
    if censor:
        explicit = specimen not in INFERRED
        basis = "explicit_runout" if explicit else "inferred_runout"
        require(
            ("K labels runout." if explicit else "K blank.") in row["notes"], specimen
        )
        flags.append("explicit runout" if explicit else "inferred runout")
        steps.append(
            "Censored at 10⁷ cycles for comparison. Retained column I separately as end_cycles."
        )
    if specimen in CAUTIONS:
        flags.append(CAUTIONS[specimen])
    row["flags"] = "|".join(flags)
    spread = re.search(r"Stress variability \(N column\) ([0-9.]+) MPa", row["notes"])
    require(bool(spread) == (specimen != "1.4"), specimen)
    history = {
        "case_id": load["case_id"],
        "workbook_row": int(locator[1]),
        "status_basis": basis,
        "end_cycles": end,
        "criterion_cycles": None if censor else end,
        "runout_threshold_cycles": LIMIT,
        "load_drop_pct": 50,
        "separated": False if specimen == "5.3" else None,
        "restarts": "multiple at same nominal stress" if specimen == "6.2" else None,
        "uninterrupted_isothermal_verified": False,
        "gauge_diameter_mm": float(load["gauge_diameter_mm"]),
        "fillet_radius_mm": 20 if cid == "nl-718-polished" else 10.15,
        "rotation_rpm": 6000,
        "nominal_stress_amplitude_Pa": peak * 1_000_000,
        "stress_basis": "Nominal rotating bending at R = −1. Warping can alter actual loads and stress ratio.",
        "stress_variability_MPa": float(spread[1]) if spread else None,
        "specimen_temperature_approx_degC": [28, 32],
        "temperature_role": "Approximate steady specimen range in lab air across the study. Individual test temperature unavailable.",
    }
    if disputed:
        history.update(
            plot_cycles=plotted,
            count_resolution="Unresolved. Capture ended above the nominal load-drop threshold.",
        )
    return load, {"history": history, "transformations": steps}


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Review changed research snapshot")
    data = {key: [] for key in tables}
    data["sources"] = [s for s in tables["sources"] if s["source_id"] in CREDITS]
    require(
        {s["source_id"] for s in data["sources"]} == CREDITS.keys(), "Missing sources"
    )
    for source in data["sources"]:
        sid = source["source_id"]
        filename = {LOG: BOOK, PLOT: SCRIPT, PAPER: "kafka.pdf"}[sid]
        credit = CREDITS[sid]
        require(
            source["sha256"] == FILES[filename]
            and source["url"] == URLS[filename]
            and source["doi"] == credit["doi"]
            and source["rights_url"] == credit["license_url"]
            and source["accessed"] == "2026-12-29",
            sid,
        )
        source["rights"] = credit["license"]
    data["source_links"] = [s for s in tables["source_links"] if s["source_a"] == LOG]
    require(
        {s["source_b"] for s in data["source_links"]} == {PAPER, PLOT},
        "Review dependencies",
    )
    for key in ("observations", "loading", "holds"):
        data[key] = [r for r in tables[key] if r["source_id"] == LOG]
    cids = {cid for _, cid, _, _ in GROUPS.values()}
    data["conditions"] = [c for c in tables["conditions"] if c["condition_id"] in cids]
    require(
        len(data["conditions"]) == 4
        and all(
            c["material"] == c["family"] == "IN718"
            and c["route"] == "LPBF"
            and c["orientation"] == "Vertical, specimen axis parallel to build Z"
            and "HIP in Ar" in c["state"]
            and "Aged" in c["state"]
            and "layer 30 µm" in c["details"]
            for c in data["conditions"]
        ),
        "Check preparation and orientation",
    )
    loads = {(r["condition_id"], r["locator"]): r for r in data["loading"]}
    require(
        len(loads) == len(data["loading"]) == len(data["observations"]) == 54,
        "Check case counts",
    )
    details, by_id = {}, {}
    totals = Counter()
    for row in data["observations"]:
        key = row["condition_id"], row["locator"]
        loading = loads.pop(key)
        load, detail = annotate(row, loading)
        details[checked_id(row)] = detail
        by_id[load["specimen_id"]] = row, load, detail["history"]
        totals[key[0], loading["event_observed"]] += 1
    require(
        len(by_id) == len(details) == 54
        and INFERRED <= by_id.keys()
        and all(
            (totals[cid, 1], totals[cid, 0]) == counts
            for _, cid, _, counts in GROUPS.values()
        ),
        "Review specimens, events or censoring",
    )
    data["row_holds"] = [r for r in tables["row_holds"] if r["row_id"] in details]
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in details
    ]
    require(
        [h["rule"] for h in data["holds"]] == ["ni-cycles"]
        and data["row_holds"] == [{"row_id": DISPUTE, "rule": "ni-cycles"}]
        and {s["row_id"]: s["split_block"] for s in data["screening"]}
        == dict.fromkeys(details, LOG),
        "Check disputed count and dependence block",
    )
    if raw is not None:
        check_raw(raw / "ni_life", by_id)
    references = [
        support(
            BOOK,
            f"{SHEET} rows 2–71, columns B–I and K–N. See observation locator for I cell.",
        ),
        support(EXPORT, "Same logbook, second format."),
        support(
            SCRIPT,
            "Figure 8 count and status cross-check only. See loading.status_locator.",
        ),
        support(
            "kafka.pdf",
            "Methods §§2.1–2.5, pp. 9–10, runouts p. 16 and Fig. 8, contributions pp. 27–28.",
        ),
        support(
            CAPTURES,
            "Instrument CSVs. Partial traces only, terminal counts unavailable.",
        ),
        support(GUIDE, "Logbook and red-cell convention."),
        support(
            META, "NIST public data record v1.0.3, file digests, authors and terms."
        ),
    ]
    return {
        "tables": data,
        "credits": CREDITS,
        "support": {LOG: references},
        "row_details": details,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw",
        type=Path,
        help="Root containing ni_life/. Requires openpyxl and PyMuPDF.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Regenerate the reviewed bending.json only.",
    )
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    data = (
        json.dumps(
            payload, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False
        )
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Bending SHA-256", digest)
    require(
        digest == BENDING_SHA256, "Review bending observations before changing the pin"
    )
    path = OUT / "bending.json"
    if args.write:
        require(
            path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1),
            "Refusing linked output",
        )
        path.write_bytes(data)
    require(
        path.read_bytes() == data, "Bending pack differs from the reviewed evidence"
    )
    print(
        "Verified 54 IN718 tests, 38 endpoint events (1 held) and 16 runouts (4 inferred)"
    )


if __name__ == "__main__":
    main()
