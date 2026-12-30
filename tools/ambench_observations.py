"""Rebuild the IN625 AM Bench observation set from the pinned source archive.

Requires openpyxl for reading source cells. No downloads and no extraction to disk.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from opensolids.observations._pins import RESEARCH_SHA256
from opensolids.observations._storage import checked_id, snapshot

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "src/opensolids/observations/_ambench/ambench.json"
DATASET = "ni-nist-2588"
DOI = "10.18434/mds2-2588"
ARCHIVE = "9c4c9452b927fe83338b96caeb284ec77b10f39386b0047aeaa8b4b0cdd31907"
METADATA = "6404dacd1de9f4a423ccc1fff35cb3f8c332e9f13cc818f8b267a847c645c8c7"
GUIDE = "f68454270c238b3025094cf58adc8d22ffa9800e82d945a15beaa638205e31cf"
RAW = "68f385be62e58a85759d39284f6dd81817e1dcc00dc9d2dbeaabf3dd44739a2a"
BOOK = "3c5c9e75af96015a60ee6b3435bf45a180d2cd3f4c1ec294cc42007de79518cb"
LICENSE = "https://www.nist.gov/open/license"
AUTHORS = "Jake Benzing, Newell Moser, Orion Kafka, Jordan Weaver, Nicholas Derimow, Nik Hrabe"
NIST = "National Institute of Standards and Technology"
XLSX = "mini-tensile results_TRUE stress strain.xlsx"
ZIP = "raw tensile data ENGINEERING.zip"
SHEETS = {
    "true Elastic Modulus": ("E", "GPa"),
    "true 0.2% YS": ("sigma_y_true", "MPa"),
    "true UTS": ("sigma_uts_true", "MPa"),
    "true strain @ UTS": ("strain_at_uts_true", "mm/mm"),
    **{
        f"true stress @ {i / 100:.2f} true strain": (f"stress_true_{i:03}", "MPa")
        for i in (5, 10, 20)
    },
}
CREDITS = {
    "authors": AUTHORS,
    "version": "National Institute of Standards and Technology (NIST), AM Bench 2022, v1.1.1",
    "doi": DOI,
    "license": "NIST terms for non-SRD data",
    "license_url": LICENSE,
    "changes": (
        "OpenSolids, 2026-12-29. Selected individual LPBF 625 results, matched specimen files, "
        "computed engineering ultimate stress from peak force and original area, converted units and flagged discrepancies. "
        "The stress-strain curves, prediction tables and raw data files remain with NIST."
    ),
    "methods_doi": "10.1007/s40192-023-00333-3",
    "disclaimer": "No NIST endorsement or warranty. Verify data, applicable terms, currency and fitness for use.",
}


def ensure(test, reason):
    if not test:
        raise ValueError(reason)


def inputs(folder):
    meta = (folder / "2588.json").read_bytes()
    ensure(sha256(meta).hexdigest() == METADATA, "Check the public data record")
    (publication,) = json.loads(meta)["ResultData"]
    ensure(
        publication["version"] == "1.1.1"
        and publication["license"] == LICENSE
        and publication["accessLevel"] == "public"
        and publication["status"] == "available"
        and publication["doi"].endswith(DOI),
        "Review the NIST edition",
    )
    authors = publication["authors"]
    ensure(
        ", ".join(" ".join(a["fn"].split()) for a in authors) == AUTHORS,
        "Review source credit",
    )
    ensure(
        all([org["title"] for org in a["affiliation"]] == [NIST] for a in authors),
        "Review external contributors",
    )
    digests = {
        item["checksum"]["hash"]
        for item in publication["components"]
        if item.get("checksum")
    }
    ensure(
        {GUIDE, ARCHIVE} <= digests,
        "Archive and method guide must match NIST file metadata",
    )
    ensure(
        sha256((folder / "2588.pdf").read_bytes()).hexdigest() == GUIDE,
        "Unrecognized method guide",
    )
    raw = (folder / "2588.zip").read_bytes()
    ensure(sha256(raw).hexdigest() == ARCHIVE, "Unrecognized NIST ZIP")
    with ZipFile(io.BytesIO(raw)) as files:
        entries = {name.rsplit("/", 1)[-1]: name for name in files.namelist()}
        book = files.read(entries[XLSX])
        instrument = files.read(entries[ZIP])
    ensure(
        sha256(book).hexdigest() == BOOK and sha256(instrument).hexdigest() == RAW,
        "Changed engineering measurements",
    )
    return book, instrument


def workbook(data):
    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(data), data_only=True)
    ensure(list(SHEETS) == book.sheetnames, "Unexpected NIST response sheets")
    results = defaultdict(dict)
    for name, (prop, unit) in SHEETS.items():
        sheet = book[name]
        for col in range(2, 17, 2):
            ensure(f"({unit})" in sheet.cell(1, col).value, f"Header changed on {name}")
            group = []
            for row in range(2, 14):
                sid = sheet.cell(row, col - 1).value
                cell = sheet.cell(row, col)
                if sid is None and cell.value is None:
                    continue
                ensure(
                    re.fullmatch(r"(?:0|30|45|60|90)-XY?\.\d{2}-[1-4]", sid)
                    and prop not in results[sid],
                    "Duplicate specimen or unexpected label",
                )
                ensure(
                    cell.data_type == "n" and math.isfinite(cell.value),
                    f"Unusable cell {sid}.{prop}",
                )
                group.append(cell.value)
                results[sid][prop] = (
                    cell.value,
                    unit,
                    f"{XLSX} | {name}!{cell.coordinate} | {sid}",
                )
            ensure(len(group) == (9 if col == 6 else 12), "Unexpected group size")
            for n, expected in (
                (14, statistics.mean(group)),
                (15, statistics.stdev(group)),
            ):
                ensure(
                    math.isclose(
                        sheet.cell(n, col).value, expected, abs_tol=1e-10, rel_tol=1e-11
                    ),
                    f"Group disagreement in {name}",
                )
    book.close()
    ensure(
        len(results) == 93 and all(len(x) == 7 for x in results.values()),
        "Expected 93 complete specimens",
    )
    return results


def tensile_inputs(data, results):
    details = {}
    total_samples = 0
    with ZipFile(io.BytesIO(data)) as archive:
        folders = {
            s.split("/")[1] for s in archive.namelist() if s.endswith("/specimen.dat")
        }
        ensure(
            folders - set(results) == {f"TH{i}-{j}" for i in (1, 2, 3) for j in "CFI"},
            "Unexpected raw specimens",
        )
        for sid, items in sorted(results.items()):
            path = f"raw data/{sid}/specimen.dat"
            lines = archive.read(path).decode("latin1").splitlines()
            header = "Sec\tmm\tmm\tN"
            ensure(lines.count(header) == 1, f"Unexpected measurement sections {sid}")
            fields = [s.split("\t") for s in lines if s.startswith("Specimen ")]
            ensure(
                len(fields) == 3 and fields[1][-1] == fields[2][-1] == "mm",
                f"Invalid original dimensions {sid}",
            )
            info = {k: v for k, v, *_ in fields}
            width = Decimal(info["Specimen Width"])
            thickness = Decimal(info["Specimen Thickness"])
            ensure(width > 0 and thickness > 0, "Invalid specimen geometry")
            instrument = info["Specimen ID"]
            if instrument != sid:
                ensure(
                    (instrument.startswith("O-") and sid == "0" + instrument[1:])
                    or (instrument == "90-X.08-2a" and sid == "90-X.08-2"),
                    f"Unresolved raw ID {instrument}",
                )
            samples = [
                s.split("\t") for s in lines[lines.index(header) + 1 :] if s.strip()
            ]
            ensure(
                all(len(row) == 4 and row[0][0].isdigit() for row in samples),
                f"Bad raw input {sid}",
            )
            total_samples += len(samples)
            peak = max(Decimal(row[-1]) for row in samples)
            uts = peak / (width * thickness)
            recovered = items["sigma_uts_true"][0] * math.exp(
                -items["strain_at_uts_true"][0]
            )
            delta = recovered - float(uts)
            passed = abs(delta) <= 0.001
            ensure(passed == (sid != "90-XY.17-4"), f"Recheck UTS discrepancy {sid}")
            items["sigma_uts"] = (
                float(f"{uts:.3f}"),
                "MPa",
                f"{ZIP} | {path} | peak axial force",
            )
            angle, block, bar = sid.split("-")
            details[sid] = {
                "build": "AMB2022-625-CBM-B2",
                "block": block,
                "bar": int(bar),
                "scan": block.split(".")[0],
                "angle_from_build_deg": int(angle),
                "instrument_id": instrument,
                "instrument_id_matches": instrument == sid,
                "nominal_rate_per_s": 0.001,
                "gauge_mm": 3,
                "width_mm": float(width),
                "thickness_mm": float(thickness),
                "peak_force_N": float(peak),
                "force_samples": len(samples),
                "uts_inverse_MPa": round(recovered, 6),
                "inverse_minus_engineering_MPa": round(delta, 6),
                "closure_passed": passed,
            }
    ensure(
        total_samples == 1043322
        and sum(not s["instrument_id_matches"] for s in details.values()) == 10,
        "Review raw instrument records",
    )
    return details


def build(database, raw):
    book, signals = inputs(raw / "nickel")
    measurements = workbook(book)
    specimens = tensile_inputs(signals, measurements)
    tables, digest = snapshot(database)
    ensure(digest == RESEARCH_SHA256, "Review research revision")
    ref = {
        locator: (s, prop, unit, value)
        for s, group in measurements.items()
        for prop, (value, unit, locator) in group.items()
    }
    data = {key: [] for key in tables}
    (source,) = [s for s in tables["sources"] if s["source_id"] == DATASET]
    ensure(
        source["doi"] == DOI
        and source["sha256"] == ARCHIVE
        and source["rights_url"] == LICENSE,
        "Wrong dataset",
    )
    data["sources"] = [
        {
            **source,
            "rights": "NIST terms for non-SRD data. Credit NIST and identify adaptations.",
        }
    ]
    rows = [r for r in tables["observations"] if r["source_id"] == DATASET]
    ids = {checked_id(r) for r in rows}
    conditions = {r["condition_id"] for r in rows}
    ensure(
        len(ids) == len(rows) == len(ref) == 744 and len(conditions) == 8,
        "Unexpected row count",
    )
    for row in rows:
        sid, prop, unit, value = ref.pop(row["locator"])
        meta = specimens[sid]
        expected = f"ni-625-b2-{meta['scan'].lower()}-{meta['angle_from_build_deg']}"
        ensure(
            row["condition_id"] == expected
            and row["property"] == prop
            and row["unit"] == unit
            and float(row["value"]) == value
            and row["temperature"] == "RT"
            and row["T_K"] is None,
            f"Mismatch in {sid}.{prop}",
        )
        ensure(
            bool(row["hold_ids"]) == (not meta["closure_passed"]),
            f"Incorrect hold {sid}",
        )
        ensure(
            math.isclose(
                row["value_SI"],
                value * {"GPa": 1e9, "MPa": 1e6, "mm/mm": 1}[unit],
                rel_tol=1e-13,
            ),
            f"SI mismatch {sid}.{prop}",
        )
    data["observations"] = rows
    data["conditions"] = [
        c for c in tables["conditions"] if c["condition_id"] in conditions
    ]
    data["screening"] = [{"row_id": i, "split_block": DATASET} for i in sorted(ids)]
    data["holds"] = [h for h in tables["holds"] if h["rule"] == "tensile-closure"]
    data["row_holds"] = [h for h in tables["row_holds"] if h["row_id"] in ids]
    ensure(
        Counter(h["rule"] for h in data["row_holds"]) == {"tensile-closure": 8},
        "Unexpected holds",
    )
    return {
        "tables": data,
        "credits": {DATASET: CREDITS},
        "specimens": specimens,
        "support": {
            DATASET: [
                {
                    "url": "https://data.nist.gov/od/ds/ark:/88434/mds2-2588/read%20me_CHAL-AMB2022-04-MaTTO.pdf",
                    "sha256": GUIDE,
                },
                {"locator": XLSX, "sha256": BOOK},
                {"locator": ZIP, "sha256": RAW},
            ]
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument("--raw", type=Path, default=ROOT / ".research-work")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    data = (
        json.dumps(
            payload, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False
        )
        + "\n"
    ).encode()
    print("AM Bench SHA-256", sha256(data).hexdigest())
    from opensolids.observations._ambench import AMBENCH_SHA256

    ensure(
        sha256(data).hexdigest() == AMBENCH_SHA256,
        "Review the source cells before changing the pin",
    )
    if args.write:
        OUTPUT.write_bytes(data)
    ensure(data == OUTPUT.read_bytes(), "Unexpected AM Bench pack")
    print(
        "93 specimens, 651 workbook cells, 93 engineering stresses, 56 group means and SDs, 8 held observations"
    )


if __name__ == "__main__":
    main()
