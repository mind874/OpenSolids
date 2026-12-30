"""Verify the AlSi10Mg fatigue observations offline against the pinned research index.

With --raw .research-work, re-read both Mendeley v2 workbooks, including
merged geometry labels, mapping formulas, ancillary flags and summary counts.
No publication tables, illustrations or article files are inputs to this builder.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_reversals"
sys.path[:0] = [str(OBS), str(OUT)]
from _pins import RESEARCH_SHA256
from _reversals_pin import REVERSALS_SHA256
from _storage import checked_id, snapshot
from observations_pilot import LICENSE, require

LIFE, MAP, METHOD = "dur-al-life", "dur-al-map", "dur-al-method"
DOI = "10.17632/w4vsnk9z6w.2"
PAGE = "https://data.mendeley.com/datasets/w4vsnk9z6w/2"
BASE = "https://data.mendeley.com/public-files/datasets/w4vsnk9z6w/files/"
TITLE = "PartGeometry_17-4PHSS&AlSi10Mg"
SHEET = "AlSi10Mg Test Results"
MAPPING = "Specimen Mapping"
SUMMARY = "Based on Condition"
FILES = {
    LIFE: (
        "Fatigue results AlSi10Mg.xlsx",
        "6cb06a62-f77c-4d56-b7a1-292c0e8f3d13",
        "8683d5da31f666a18b7a1f5d44e8004c48e1c499ceaa6e1e41def0ba77d45972",
    ),
    MAP: (
        "Specimen_Mapping.xlsx",
        "12b85b96-19f4-4099-9301-441e013ca6d5",
        "4775c0e594b718fe53ba0770cf470c088276646c1ae8cbc2e926b840b067539d",
    ),
}
CREDIT = {
    "authors": "Keivan Rahmdel",
    "version": "Mendeley Data v2, 13 October 2026",
    "doi": DOI,
    "license": "CC BY 4.0",
    "license_url": LICENSE,
    "repository": PAGE,
    "changes": (
        "Selected tested AlSi10Mg specimens. Joined the workbooks, separated parent geometries "
        "and thicknesses, labeled censored counts, converted maximum stress to Pa and added case IDs. "
        "No endorsement by the contributor."
    ),
}
CREDITS = {
    LIFE: {
        **CREDIT,
        "locator": f"{FILES[LIFE][0]}, {SHEET}!A3:E74 and {SUMMARY}!B2:G12.",
    },
    MAP: {**CREDIT, "locator": f"{FILES[MAP][0]}, {MAPPING}!A53:J129."},
    METHOD: {
        "authors": "Keivan Rahmdel, Jonathan Pegues, Matthew Lowney, Austin Gagnier, Shuai Shao and Nima Shamsaei",
        "version": "Data in Brief 69 (2026), 113449",
        "doi": "10.1016/j.dib.2026.113449",
        "license": "CC BY-NC 4.0, citation only",
        "license_url": "https://creativecommons.org/licenses/by-nc/4.0/",
        "locator": "§4, test protocol",
        "changes": "Corroborating methods citation. No article content reproduced.",
    },
}

LIMIT = 10_000_000
PEAKS = (100, 110, 125, 150)
GEOMETRIES = {"w": "Wall", "s": "Small Block", "l": "Large Block"}
# Independently read from Based on Condition. Each tuple gives tests and
# runouts in increasing maximum stress order, followed by the test total.
GROUPS = {
    "w1": ((1, 1), (2, 2), (3, 0), (1, 0), 7),
    "s1": ((1, 1), (2, 2), (3, 0), (1, 0), 7),
    "l1": ((1, 1), (2, 1), (3, 0), (1, 0), 7),
    "w2": ((3, 1), (3, 1), (3, 0), (1, 0), 10),
    "s2": ((2, 1), (2, 0), (3, 0), (1, 0), 8),
    "l2": ((2, 2), (2, 0), (3, 0), (1, 0), 8),
    "w3": ((2, 1), (2, 1), (3, 0), (1, 0), 8),
    "s3": ((2, 1), (2, 0), (3, 0), (1, 0), 8),
    "l3": ((2, 2), (3, 1), (3, 0), (1, 0), 9),
}
# Specimen Mapping I–J. No assumption that a missing image implies a runout.
SCANNED = {"T1L_2 (1)", "T2L_2 (1)", "T3W_8 (1)", "T3S_2 (1)"}
NO_IMAGE_FAILURES = {
    "T1W_2 (3)",
    "T1S_5 (5)",
    "T1L_2 (18)",
    "T2L_2 (11)",
    "T3W_4 (4)",
    "T3W_7 (3)",
    "T3S_2 (5)",
    "T3L_2 (18)",
}
SHORT = {"T1S", "T1L", "T3w"}


def file_url(sid):
    return BASE + FILES[sid][1] + "/file_downloaded"


def check_manifests(folder):
    # Online metadata includes changing metrics and link expiry times. Compare
    # the identifying and rights fields, and pin each workbook's actual bytes.
    manifest = folder / "runout-public.json"
    if manifest.exists():
        f = json.loads(manifest.read_bytes())
        require(
            f["doi"]["id"] == DOI
            and f["version"] == 2
            and f["name"] == TITLE
            and f["available"]
            and not f["confidential"]
            and f["publish_date"].startswith("2026-10-13")
            and f["data_licence"]["short_name"] == "CC BY 4.0"
            and f["data_licence"]["url"].replace("http:", "https:").rstrip("/")
            == LICENSE.rstrip("/")
            and [a["first_name"] + " " + a["last_name"] for a in f["contributors"]]
            == [CREDIT["authors"]],
            "Review Mendeley version, rights and contributor",
        )
        for sid, (filename, uid, digest) in FILES.items():
            (entry,) = [item for item in f["files"] if item["filename"] == filename]
            info = entry["content_details"]
            require(
                entry["id"] == uid
                and entry["status"] == "COMPLETED"
                and info["sha256_hash"] == digest
                and info["download_url"] == file_url(sid),
                filename,
            )
        print("Checked Mendeley v2 edition, credit, license and file manifest")
    datacite = folder / "runout-meta.json"
    if datacite.exists():
        f = json.loads(datacite.read_bytes())["data"]["attributes"]
        require(
            f["doi"] == DOI
            and f["url"] == PAGE
            and f["publisher"] == "Mendeley Data"
            and [a["name"] for a in f["creators"]] == ["Rahmdel, Keivan"]
            and any(
                a.get("rightsIdentifier") == "cc-by-4.0"
                and a["rightsUri"] == LICENSE + "legalcode"
                for a in f["rightsList"]
            ),
            "Review DataCite credit and terms",
        )
        print("Checked DataCite DOI, creator and CC BY 4.0")


def merged(sheet, row, column):
    """Resolve only explicit merged ranges. Never fill an ordinary blank."""
    cell = sheet.cell(row, column)
    if cell.value is not None:
        return cell.value
    (span,) = [s for s in sheet.merged_cells.ranges if cell.coordinate in s]
    return sheet.cell(span.min_row, span.min_col).value


def check_summary(sheet):
    def row(index):
        return tuple(c.value for c in sheet[index][1:7])

    require(
        row(1)[0] == "AlSi10Mg"
        and row(2)
        == (
            "Condition",
            "100 MPa (Runouts)",
            "110 MPa (Runouts)",
            "125 MPa ",
            "150 MPa ",
            "Total Number",
        ),
        SUMMARY,
    )
    for i, (code, counts) in enumerate(GROUPS.items(), 3):
        heading = f"{GEOMETRIES[code[0]]}, {code[1]} mm"
        body = [f"{n} ({k})" if k else n for n, k in counts[:4]]
        require(row(i) == (heading, *body, counts[-1]), heading)
    require(row(12) == ("Total", 16, 20, 27, 9, 72), "Review stress totals")


def check_raw(folder, by_id):
    from openpyxl import load_workbook

    check_manifests(folder)

    def book(sid, *, data_only):
        name, _, digest = FILES[sid]
        raw = (folder / name).read_bytes()
        require(sha256(raw).hexdigest() == digest, f"Review changed input {name}")
        wb = load_workbook(io.BytesIO(raw), data_only=data_only)
        require(wb.properties.lastModifiedBy == CREDIT["authors"], name)
        return wb

    results = book(LIFE, data_only=True)
    mapping = book(MAP, data_only=True)
    formulas = book(MAP, data_only=False)
    require(
        results.sheetnames == [SHEET, SUMMARY] and mapping.sheetnames == [MAPPING],
        "Check workbook editions",
    )
    check_summary(results[SUMMARY])
    a, b = results[SHEET], mapping[MAPPING]
    require(
        a["A1"].value == "AlSi10Mg"
        and [c.value for c in a[2][:5]]
        == [
            "Thickness",
            "Geometry",
            "Specimen ID",
            "Max. Stress σmax (MPa)",
            "Reversals to Failure, 2Nf",
        ]
        and [c.value for c in b[1]]
        == [
            "Material",
            "Thickness (mm)",
            "Geometry",
            "Specimen ID",
            "Max. Stress σmax (MPa)",
            "Reversals to Failure 2Nf",
            "Runout",
            "Fatigue Tested",
            "XCT Scanned",
            "Fractography",
        ],
        "Check stress and reversal headers",
    )
    counts = {}
    for i in range(3, a.max_row + 1):
        name, peak, n = (c.value for c in a[i][2:5])
        if i > 74:
            require(name is peak is n is None, "Unexpected added test")
            continue
        thickness = merged(a, i, 1).replace(" ", "")
        require(
            thickness in {"1mm", "2mm", "3mm"}
            and name not in counts
            and type(n) is int
            and type(peak) is int,
            f"{SHEET} row {i}",
        )
        counts[name] = (i, int(thickness[0]), merged(a, i, 2), peak, n)
    require(counts.keys() == by_id.keys(), "Missing or extra fatigue ID")
    skipped = []
    for i in range(53, 130):
        require(merged(b, i, 1) == "AlSi10Mg", f"Mapping A{i}")
        name, peak, n, runout, tested, xct, images = (c.value for c in b[i][3:])
        formula = formulas[MAPPING][f"G{i}"].value
        require(
            formula == f'=IF(H{i}="No","–",IF(F{i}>=10000000,"Yes","No"))',
            f"Check G{i}",
        )
        if tested == "No":
            require(
                name not in counts
                and peak == n == runout == "–"
                and (xct, images) == ("Yes", "No"),
                name,
            )
            skipped.append(i)
            continue
        history = by_id[name]
        match = (history["workbook_row"], merged(b, i, 2), merged(b, i, 3), peak, n)
        require(
            tested == "Yes"
            and counts.pop(name) == match
            and match[1:]
            == (
                history["thickness_mm"],
                history["parent_geometry"],
                history["max_stress_MPa"],
                history["end_reversals"],
            )
            and history["mapping_row"] == i
            and runout == history["mapping_runout"] == ("Yes" if n >= LIMIT else "No")
            and xct == ("Yes" if history["xct_scanned"] else "No")
            and images == ("Yes" if history["fractography"] else "No"),
            f"Review specimen {name}, mapping row {i}",
        )
    require(
        not counts and skipped == [60, 68, 86, 95, 129], "Review untested specimens"
    )
    for workbook in (results, mapping, formulas):
        workbook.close()
    print(
        "Checked 72 raw rows, nine condition summaries, 77 mapping formulas and cached results"
    )


def condition_info(row):
    code = row["condition_id"].removeprefix("dur-al-")
    geometry = GEOMETRIES[code[0]]
    thickness = int(code[1])
    require(
        code in GROUPS
        and row["material"] == row["family"] == "AlSi10Mg"
        and row["route"] == "LPBF"
        and row["form"].startswith(geometry.capitalize())
        and f"specimen {thickness} mm thick" in row["form"]
        and row["orientation"].startswith("unknown")
        and row["state"]
        == "Stress relieved on plate, wire EDM, hand polished through P4000",
        f"Review geometry or specimen preparation for {code}",
    )
    # Only the geometry category and final thickness appear in the workbooks.
    # Do not promote an inferred axis, drawing dimensions or parameter tables.
    row.update(
        orientation="unknown",
        form=f"{geometry}, {thickness} mm specimen",
        details="Each thickness corresponds to a different parent size within this geometry. "
        "Preparation and loading are study-level protocol context. No per-specimen temperature or life uncertainty supplied.",
    )
    return code, geometry, thickness


def annotate(row, loading, condition):
    code, geometry, thickness = condition
    match = re.fullmatch(r"AlSi10Mg Test Results!C(\d+):E\1", row["locator"])
    load = json.loads(loading["details_json"])
    loc = re.fullmatch(r"Specimen Mapping!D(\d+):H\1", load["status_locator"])
    require(match and loc, "Check workbook locators")
    index = int(match[1])
    mapping_row = int(loc[1])
    name = load["specimen_id"]
    peak = int(load["max_stress_MPa"])
    n = int(row["value"])
    runout = n >= LIMIT
    require(
        loading["life_unit"] == "reversal"
        and loading["event_observed"] == int(not runout)
        and peak in PEAKS
        and name[:3].lower() == f"t{thickness}{code[0]}"
        and load
        == {
            "case_id": f"dur-al-{index:03}",
            "specimen_id": name,
            "temperature": "RT",
            "mode": "axial_fatigue",
            "control": "force",
            "max_stress_MPa": str(peak),
            "ratio": "0.1",
            "ratio_kind": "stress",
            "frequency_Hz": "5",
            "waveform": "sinusoidal",
            "thickness_mm": str(thickness),
            "endpoint": "complete_separation",
            "status_source_id": MAP,
            "status_locator": loc[0],
            "protocol_source_id": METHOD,
        },
        f"Check load or status {name}",
    )
    flags = ["RT only"]
    if runout:
        flags.append("right censored")
    flags.append("orientation partly unknown")
    require(
        row["value"] == str(n)
        and row["value_SI"] == n
        and 0 < n <= LIMIT
        and n % 2 == 0
        and row["unit"] == row["unit_SI"] == "1"
        and row["property"] == "fatigue_reversals"
        and row["basis"] == "measured"
        and row["n"] == "1"
        and row["statistic"] == ("right-censored runout" if runout else "failure")
        and row["flags"] == "|".join(flags)
        and not row["hold_ids"]
        and row["temperature"] == "RT"
        and row["T_K"] is row["uncertainty_SI"] is None
        and row["uncertainty"]
        == row["uncertainty_kind"]
        == row["temperature_unit"]
        == "",
        f"Check reversal count, censoring and missing data {name}",
    )
    if name in SHORT:
        flags.append("short specimen ID")
    row["flags"] = "|".join(flags)
    history = {
        "case_id": load["case_id"],
        "workbook_row": index,
        "mapping_row": mapping_row,
        "parent_geometry": geometry,
        "thickness_mm": thickness,
        "geometry_note": "Parent size and specimen thickness vary together. No unique parent ID assigned.",
        "temperature_role": "Study-level room temperature label. No numeric setpoint.",
        "max_stress_MPa": peak,
        "max_stress_Pa": peak * 1_000_000,
        "end_reversals": n,
        "failure_reversals": None if runout else n,
        "runout_threshold_reversals": LIMIT,
        "mapping_runout": "Yes" if runout else "No",
        "status_basis": "Specimen Mapping G formula and cached value for fatigue-tested row. Threshold uses reversals.",
        "xct_scanned": name in SCANNED,
        "fractography": not runout and name not in NO_IMAGE_FAILURES,
        "protocol_doi": CREDITS[METHOD]["doi"],
        "protocol_rights": CREDITS[METHOD]["license"],
        "protocol_context": "Study-level control, waveform, frequency, stress ratio and separation criterion. No load trace or calibration supplied in these two workbooks.",
    }
    return name, {
        "history": history,
        "method": "axial_fatigue",
        "transformations": [
            "Matched test and mapping cells by specimen ID, parent geometry, thickness, maximum stress and reversal count.",
            "Kept 2Nf in reversals. A runout is a lower bound. Converted maximum stress from MPa to Pa separately.",
        ],
    }


def check_totals(totals):
    for code, expected in GROUPS.items():
        pairs = [
            (totals[code, p, True] + totals[code, p, False], totals[code, p, False])
            for p in PEAKS
        ]
        require((*pairs, sum(n for n, _ in pairs)) == expected, code)
    require(
        [sum(totals[c, p, False] for c in GROUPS) for p in PEAKS] == [11, 8, 0, 0]
        and sum(totals[c, p, True] for c in GROUPS for p in PEAKS) == 53,
        "Review runouts and separations",
    )


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Review changed research snapshot")
    data = {k: [] for k in tables}
    data["sources"] = [s for s in tables["sources"] if s["source_id"] in CREDITS]
    require(
        {s["source_id"] for s in data["sources"]} == CREDITS.keys(), "Missing source"
    )
    for src in data["sources"]:
        sid = src["source_id"]
        credit = CREDITS[sid]
        require(
            src["doi"] == credit["doi"]
            and src["rights_url"] == credit["license_url"]
            and src["accessed"] == "2026-12-29",
            sid,
        )
        if sid == METHOD:
            require(src["rights"] == "CC BY-NC 4.0", sid)
            src.update(rights=credit["license"], notes=credit["changes"])
        else:
            require(
                src["url"] == PAGE
                and src["rights"] == credit["license"]
                and src["sha256"] == FILES[sid][2]
                and src["title"] == TITLE + " — " + FILES[sid][0],
                sid,
            )
    data["source_links"] = [s for s in tables["source_links"] if s["source_a"] == LIFE]
    require(
        {s["source_b"] for s in data["source_links"]} == {MAP, METHOD},
        "Check dependency links",
    )
    for k in ("observations", "loading", "holds"):
        data[k] = [r for r in tables[k] if r["source_id"] == LIFE]
    cids = {"dur-al-" + k for k in GROUPS}
    data["conditions"] = [c for c in tables["conditions"] if c["condition_id"] in cids]
    groups = {c["condition_id"]: condition_info(c) for c in data["conditions"]}
    loads = {(r["condition_id"], r["locator"]): r for r in data["loading"]}
    require(
        groups.keys() == cids
        and len(data["observations"]) == len(loads) == len(data["loading"]) == 72,
        "Unexpected test population",
    )
    details, by_id = {}, {}
    totals = Counter()
    for row in data["observations"]:
        cid = row["condition_id"]
        loading = loads.pop((cid, row["locator"]))
        name, detail = annotate(row, loading, groups[cid])
        details[checked_id(row)] = detail
        h = detail["history"]
        by_id[name] = h
        totals[
            groups[cid][0], h["max_stress_MPa"], bool(loading["event_observed"])
        ] += 1
    require(
        not loads
        and len(by_id) == len(details) == 72
        and {r["workbook_row"] for r in by_id.values()} == set(range(3, 75))
        and {r["mapping_row"] for r in by_id.values()}
        == set(range(53, 130)) - {60, 68, 86, 95, 129}
        and SHORT | SCANNED | NO_IMAGE_FAILURES <= by_id.keys()
        and sum(r["fractography"] for r in by_id.values()) == 45,
        "Review tested IDs, ancillary flags or sheet ranges",
    )
    check_totals(totals)
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in details
    ]
    require(
        not data["holds"]
        and not any(r["row_id"] in details for r in tables["row_holds"])
        and {s["row_id"]: s["split_block"] for s in data["screening"]}
        == dict.fromkeys(details, LIFE),
        "Review holds and dependence block",
    )
    if raw is not None:
        check_raw(raw / "durability", by_id)
    references = [
        {
            "url": file_url(sid),
            "sha256": FILES[sid][2],
            "locator": CREDITS[sid]["locator"],
        }
        for sid in (LIFE, MAP)
    ]
    return {
        "tables": data,
        "credits": CREDITS,
        "support": {LIFE: references},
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
        help="Directory containing durability/ and the two v2 workbooks. Requires openpyxl.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Regenerate only the reviewed reversals.json.",
    )
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    data = (
        json.dumps(
            payload, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
        )
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Reversals SHA-256", digest)
    require(
        digest == REVERSALS_SHA256, "Review the reversals pack before changing its pin"
    )
    path = OUT / "reversals.json"
    if args.write:
        require(
            path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1),
            "Refusing linked output",
        )
        path.write_bytes(data)
    require(
        path.read_bytes() == data, "Reversals pack differs from the checked evidence"
    )
    print(
        "Verified 72 AlSi10Mg counts in reversals, 53 separations and 19 right-censored runouts"
    )


if __name__ == "__main__":
    main()
