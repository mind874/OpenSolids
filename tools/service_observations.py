"""Check or rebuild the 316L service observations from the pinned local index.

The independent controls follow the printed columns of Ávila Calderón et al.
With --raw .research-work, also check all four tables against the archived
publisher PDF, including header spans, units, blanks and repeated stresses.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from decimal import ROUND_HALF_UP, Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_service"
sys.path[:0] = [str(OBS), str(OUT)]
from _pins import RESEARCH_SHA256
from _service_pin import SERVICE_SHA256
from _storage import checked_id, snapshot
from observations_pilot import LICENSE, require

SOURCE = "ht-avila"
OLD_HOLD = "ss316l-avila"
GAP = "avila-rate-gap"
GAP_REASON = (
    "Data acquisition gap near 150 h, 650 °C and 200 MPa. Confirm the minimum-rate fit interval "
    "and treatment of missing samples for the hot-rolled test. Rupture at 640 h is reported."
)
PDF = "721677a24a9707b79ecb8790e95001cd31b3c8f76c814d497c86dfae991f119f"
PDF_URL = (
    "https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf"
)
BAM = "https://opus4.kobv.de/opus4-bam/frontdoor/index/index/docId/53937"
CREDIT = {
    "authors": (
        "Luis Ávila Calderón, Birgit Rehmer, Sina Schriever, Alexander Ulbricht, "
        "Leonardo Agudo Jácome, Konstantin Sommer, Gunther Mohr, Birgit Skrotzki and Alexander Evans"
    ),
    "version": "Materials Science and Engineering A 830 (2022), 142223. Published online 27 October 2021.",
    "doi": "10.1016/j.msea.2021.142223",
    "urn": "urn:nbn:de:kobv:b43-539373",
    "repository": BAM,
    "license": "CC BY 4.0",
    "license_url": LICENSE,
    "locator": "PDF pp. 1–8, 10 and 17. Tables 1–4, §§2.1, 2.3, 3.2, 4.2.3 and Eqs. 1, 2 and 9.",
    "changes": (
        "Reorganized individual results and source summaries. Linked composition and loading, "
        "added SI values and specimen keys, and verified the original table layout and methods."
    ),
}

# Table 1. Each analysis describes one piece, shared by both test series.
ELEMENTS = "Fe C Si Mn P S Cr Ni Mo N"
COMPOSITION = {
    "LPBF": "Balance 0.013 0.53 0.97 0.007 0.0044 17.70 12.70 2.33 0.077",
    "HR": "Balance 0.017 0.46 1.28 0.030 0.0044 16.90 10.10 2.03 0.045",
}
# Table 2. Per material: three pieces at 600 °C, mean, SD, then one at 650 °C.
TENSILE = {
    "sigma_y": "315 323 316 318 4 282 120 128 117 122 6 118",
    "sigma_uts": "372 381 385 379 7 328 360 365 362 362 3 305",
    "elongation": "43 43 37 41 3 21 – 63 56 60 5 42",
    "reduction_of_area": "52 53 50 52 2 32 – 81 84 83 2 82",
}
# Tables 3 and 4. Three pieces each at LPBF 600, LPBF 650, HR 600 and HR 650.
INITIAL = "200 225 250 175 200 225 225 250 275 200 225 250"
AT_MINIMUM = "201 226 251 176 201 226 240 270 302 218 243 276"
CREEP = {
    "creep_rupture_time": "402 260 79.3 155 42 16.4 4287 716 184 640 33.9 9.6",
    "minimum_creep_rate": "0.58 0.7 2.5 2.4 7.6 19 0.21 2.2 7.1 5.0 100 360",
    "initial_loading_strain": "0.19 0.17 0.3 0.18 0.18 0.22 4.4 5.8 7.2 3.3 4.5 6.1",
    "creep_strain": "2.4 4.6 2.2 9.2 6.6 4.9 8.4 14.3 18.5 18.7 19.9 15.6",
    "creep_reduction_area": "7.9 6.5 11 13 10 12 74 75 71 76 74 73",
}
UNITS = {
    "MPa": ("Pa", 1e6),
    "%": ("1", 0.01),
    "h": ("s", 3600),
    "1/s": ("1/s", 1),
}
# Published symbols, normalized source units and statistics.
PROPERTIES = {
    "sigma_y": ("Rp0.2", "MPa", "individual"),
    "sigma_uts": ("Rm", "MPa", "individual"),
    "elongation": ("A", "%", "individual"),
    "reduction_of_area": ("Z", "%", "individual"),
    "creep_rupture_time": ("tu", "h", "rupture"),
    "minimum_creep_rate": ("˙es", "1/s", "minimum"),
    "initial_loading_strain": ("eti", "%", "end of load application"),
    "creep_strain": ("ef", "%", "time-dependent component"),
    "creep_reduction_area": ("Zu", "%", "after rupture"),
}


def check_pdf(raw):
    """Compare text and alignment on the four original, visually checked PDF pages."""
    import pymupdf

    pdf = (raw / "316-review/avila.pdf").read_bytes()
    require(sha256(pdf).hexdigest() == PDF, "Check changed PDF against BAM")
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        first = doc[0].get_text()
        require(
            "CC BY license (http://creativecommons.org/licenses/by/4.0/)" in first
            and CREDIT["doi"] in first,
            "Review license or DOI",
        )

        methods = " ".join(doc[6].get_text().split())
        require(
            "gap in the data at 650 ◦C/200 MPa at approximately 150 h" in methods
            and "grips outside the extensometer gauge length" in methods,
            "Review data gaps and fracture positions",
        )

        # Round top-left y in PDF points. A dash sits three points below the baseline.
        def read_rows(page, targets):
            words = doc[page - 1].get_text("words")
            result = []
            for y, expected in targets.items():
                line = sorted(
                    (x, w) for x, top, _, _, w, *_ in words if abs(top - y) < 3.7
                )
                require([w for _, w in line] == expected.split(), f"Page {page}, y={y}")
                result.append([x for x, _ in line])
            return result

        chem = read_rows(
            3,
            {
                707: ELEMENTS,
                721: "LPBF " + COMPOSITION["LPBF"],
                729: "Hot rolled " + COMPOSITION["HR"],
            },
        )
        require(all(aligned(xs[-10:], chem[0]) for xs in chem[1:]), "Table 1 columns")
        for page, offset, header, tests, units, values in (
            (
                6,
                (639, 652, 665),
                "1 2 3 Mean SD 1",
                (678, 687, 700, 708),
                ("MPa", "", "%", ""),
                TENSILE,
            ),
            (
                10,
                (76, 89, 102),
                "1 2 3 1 2 3",
                (116, 131, 146, 161, 172, 182),
                ("MPa", "h", "x 10-8 1/s", "%", "", ""),
                {"Ro": INITIAL, **CREEP},
            ),
            (
                17,
                (651, 665, 678),
                "1 2 3 1 2 3",
                (691, 701),
                ("MPa", ""),
                {"Ro": INITIAL, "R": AT_MINIMUM},
            ),
        ):
            rows = {
                offset[0]: "LPBF HR",
                offset[1]: "T ◦C 600 650 600 650",
                offset[2]: f"Test piece no. – {header} {header}",
            }
            for y, unit, (key, vals) in zip(tests, units, values.items(), strict=True):
                symbol = PROPERTIES[key][0] if key in PROPERTIES else key
                rows[y] = f"{symbol} {unit} {vals}"
            route, temp, pieces, *results = read_rows(page, rows)
            columns = pieces[-12:]
            starts = (0, 5, 6, 11) if page == 6 else (0, 3, 6, 9)
            require(
                aligned(route, columns[::6])
                and aligned(temp[-4:], [columns[i] for i in starts])
                and all(aligned(xs[-12:], columns) for xs in results),
                f"Review route, temperature and specimen spans on page {page}",
            )
        read_rows(17, {717: "no 6.5 8.2 17.6 19.3", 727: "n 6.5 8.3 15.3 17.9"})
    print(
        "Verified the license, DOI, Tables 1–4, units, header spans and specimen alignment"
    )


def aligned(left, right):
    return all(abs(x - y) < 1 for x, y in zip(left, right, strict=True))


def group_summary(fields, unit):
    """Retain printed group statistics. Singletons have no reported scatter."""
    sample = [int(v) for v in fields[:3] if v != "–"]
    mean, sd = map(int, fields[3:5])
    for calc, printed in (
        (statistics.mean(sample), mean),
        (statistics.stdev(sample), sd),
    ):
        require(
            Decimal(str(calc)).quantize(Decimal(1), rounding=ROUND_HALF_UP) == printed,
            "Table 2 summary mismatch",
        )
    return {"n": len(sample), "reported_mean": mean, "reported_sd": sd, "unit": unit}


def check_cell(row, expected, temp):
    prop = row["property"]
    symbol, unit, statistic = PROPERTIES[prop]
    si, scale = UNITS[unit]
    derived = prop in {"minimum_creep_rate", "creep_strain"}
    text = expected + ("e-8" if prop == "minimum_creep_rate" else "")
    require(
        row["unit"] == unit
        and row["unit_SI"] == si
        and row["value"] == text
        and math.isclose(row["value_SI"], float(text) * scale, rel_tol=1e-13)
        and row["statistic"] == statistic
        and row["basis"] == ("derived" if derived else "measured")
        and row["temperature"] == str(temp)
        and row["temperature_unit"] == "degC"
        and row["T_K"] == temp + 273.15
        and row["n"] == "1"
        and not row["uncertainty"]
        and not row["uncertainty_kind"]
        and row["uncertainty_SI"] is None,
        row["row_id"],
    )
    return symbol


def check_load(load, locator, case, piece, idx):
    info = json.loads(load["details_json"])
    require(
        load["event_observed"] == 1
        and load["life_unit"] == "h"
        and info["case_id"] == case
        and info["specimen_id"] == piece
        and info["status_locator"] == locator
        and info["stress_locator"] == locator.replace("Table 3", "Table 4")
        and info["control"] == "constant_load"
        and info["mode"] == "tensile_creep"
        and info["broken"] == "Yes"
        and info["endpoint"] == "rupture"
        and info["break_location"] == "outside extensometer gauge length"
        and info["gauge_diameter_mm"] == "8"
        and info["stress_MPa"] == INITIAL.split()[idx]
        and info["stress_at_min_rate_MPa"] == AT_MINIMUM.split()[idx]
        and info["temperature"] == case.split("-")[-2]
        and info["temperature_unit"] == "degC",
        f"Loading mismatch for {case}",
    )


def protocol(tensile):
    if tensile:
        return {
            "pdf_page": 6,
            "standard": "DIN EN ISO 6892-2",
            "instrument": "Instron 4505",
            "diameter_mm": 6,
            "parallel_length_mm": 36,
            "extensometer_gauge_mm": 21,
            "approximate_ramp_h": 3,
            "approximate_soak_min": 70,
            "initial_strain_rate_per_s": 7e-5,
            "approximate_switch_strain_pct": 20,
            "crosshead_mm_per_s_if_switched": 0.00252,
            "ductility_method": "Dimensions before and after fracture",
        }
    return {
        "pdf_page": 10,
        "standard": "DIN EN ISO 204:2019-04",
        "control": "constant force to rupture",
        "diameter_mm": 8,
        "parallel_length_mm": 60,
        "extensometer_gauge_options_mm": [50, 52],
        "approximate_ramp_h": 2.5,
        "approximate_soak_min": 90,
        "loading_time_range_s": [15, 90],
        "stress_basis": "Initial nominal stress in Table 3. Stress at minimum rate calculated by the authors using Eq. 9 in Table 4.",
        "strain_basis": "Eq. 1 separates initial and time-dependent strain. No creep elongation measured after fracture.",
    }


def cases():
    """Yield original test columns. Skip the mean and SD and retain the local piece number."""
    for side, route in enumerate(("LPBF", "HR")):
        for table, group in ((2, "tension"), (3, "creep")):
            cid = f"ht-{route.lower()}-{group}"
            for idx in range(side * 6, side * 6 + 6):
                k = idx % 6
                if table == 2 and k in (3, 4):
                    continue
                temp = 600 if k < 3 else 650
                piece = str(1 if table == 2 and temp == 650 else k % 3 + 1)
                locator = f"Table {table} | {route} | {temp} °C | test piece {piece}"
                yield cid, locator, piece, temp, table, idx


def annotate(row, case, piece, temp, table, idx, cells):
    prop = row["property"]
    tensile = table == 2
    symbol = check_cell(row, cells[idx], temp)
    history = {
        **protocol(tensile),
        "case_id": case,
        "table": table,
        "symbol": symbol,
        "temperature_role": "test",
        "superseded_hold": OLD_HOLD,
        "chemistry_sample_count_per_material": 1,
    }
    require(
        row["hold_ids"] == OLD_HOLD and row["flags"] == "specific hold|file unverified",
        "Review changed holds",
    )
    row["hold_ids"] = ""
    flags = []
    if tensile:
        summary = None
        if temp == 600:
            summary = group_summary(cells[6 * (idx // 6) :], row["unit"])
        else:
            flags.append("single tensile test at this temperature")
        history["group_summary"] = summary
        history["group_n"] = summary["n"] if summary else 1
        history["tests_at_temperature"] = 3 if temp == 600 else 1
        if prop == "sigma_y":
            history["proof_offset_pct"] = 0.2
    else:
        flags.extend(("one test at this load", "fracture outside extensometer gauge"))
        history["tests_at_initial_stress_and_temperature"] = 1
        if prop == "minimum_creep_rate":
            history.update(
                printed_coefficient=cells[idx],
                factor_per_s=1e-8,
                extraction="Authors' linear fit to the strain history, pp. 7–8 and Figure 4a",
            )
        # Both routes were tested at this temperature and stress. Only HR ran beyond 150 h.
        if case == "ht-hr-creep-650-1":
            flags.append("data acquisition gap")
            history.update(
                approximate_gap_time_h=150,
                gap_assignment="Page 7 and Figure 4a. Same nominal loading, LPBF ruptured at 42 h and HR at 640 h.",
            )
            if prop == "minimum_creep_rate":
                row["hold_ids"] = GAP
                flags.append("specific hold")
    row["flags"] = "|".join(flags)
    return {
        "specimen_id": piece,
        "method": "uniaxial_tensile" if tensile else "tensile_creep",
        "history": history,
        "transformations": [
            "Verified specimen column and units in the BAM publisher copy. Superseded the local ss316l-avila source hold."
        ],
    }


def verify_cases(rows, loads):
    """Map every nonblank printed result exactly once, then annotate its history."""
    lookup = {(r["condition_id"], r["locator"], r["property"]): r for r in rows}
    loading = {(r["condition_id"], r["locator"]): r for r in loads}
    require(
        len(lookup) == len(rows) == 90 and len(loading) == len(loads) == 12,
        "Unexpected scope",
    )
    details = {}
    for cid, locator, piece, temp, table, idx in cases():
        case = f"{cid}-{temp}-{piece}"
        if table == 3:
            check_load(loading.pop((cid, locator)), locator, case, piece, idx)
        values = TENSILE if table == 2 else CREEP
        for prop, fields in values.items():
            cells = fields.split()
            if cells[idx] == "–":
                continue
            row = lookup.pop((cid, locator, prop))
            details[checked_id(row)] = annotate(
                row, case, piece, temp, table, idx, cells
            )
    require(
        not lookup and not loading and len(details) == 90,
        "Unassigned observations or tests",
    )
    return details


def check_materials(conditions, chemistry):
    by_id = {c["condition_id"]: c for c in conditions}
    require(len(by_id) == len(chemistry) == 4, "Check material count")
    for analysis in chemistry:
        condition = by_id.pop(analysis["condition_id"])
        side = analysis["sample"]
        lpbf = side == "LPBF"
        require(
            condition["family"] == condition["material"] == "SS316L"
            and condition["route"] == ("LPBF" if lpbf else "wrought")
            and condition["condition_id"].startswith(f"ht-{side.lower()}-")
            and condition["orientation"]
            == ("Load parallel to build Z" if lpbf else "Load parallel to rolling")
            and (
                "450 °C for 4 h in Ar and furnace cool"
                if lpbf
                else "1100 °C and water quenched"
            )
            in condition["state"]
            and [analysis[f"{el}_wt_pct"] for el in ELEMENTS.split()]
            == COMPOSITION[side].split(),
            condition["condition_id"],
        )


def build(database, raw):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Review changed research snapshot")
    if raw:
        check_pdf(raw)

    def selected(name):
        return [r for r in tables[name] if r["source_id"] == SOURCE]

    (source,) = selected("sources")
    require(
        source["doi"] == CREDIT["doi"] and not source["sha256"],
        "Review source identity",
    )
    source.update(
        url=PDF_URL,
        sha256=PDF,
        rights=CREDIT["license"],
        rights_url=LICENSE,
        notes="Publisher PDF archived via BAM. The institutional record and p. 1 confirm CC BY 4.0. Tables 1–4 reviewed. LPBF material may share stock with dur-bam and ss-bam.",
    )
    rows = selected("observations")
    ids = {checked_id(row) for row in rows}
    holds = [h["rule"] for h in tables["row_holds"] if h["row_id"] in ids]
    require(holds == [OLD_HOLD] * 90, "Unexpected research holds")
    conditions = {r["condition_id"] for r in rows}
    data = {k: [] for k in tables}
    data.update(
        observations=rows,
        sources=[source],
        conditions=[c for c in tables["conditions"] if c["condition_id"] in conditions],
        loading=selected("loading"),
        chemistry=selected("chemistry"),
        screening=[
            {"row_id": s["row_id"], "split_block": s["split_block"]}
            for s in tables["screening"]
            if s["row_id"] in ids
        ],
    )
    require(
        len(data["screening"]) == 90
        and all(s["split_block"] == "dur-bam" for s in data["screening"]),
        "Review dependence block",
    )
    check_materials(data["conditions"], data["chemistry"])
    details = verify_cases(rows, data["loading"])
    (held,) = [r for r in rows if r["hold_ids"]]
    require(
        held["hold_ids"] == GAP and held["property"] == "minimum_creep_rate",
        "Review gap hold",
    )
    data["holds"] = [{"rule": GAP, "reason": GAP_REASON}]
    data["row_holds"] = [{"row_id": held["row_id"], "rule": GAP}]
    return {
        "credits": {SOURCE: CREDIT},
        "tables": data,
        "row_details": details,
        "support": {
            SOURCE: [{"url": PDF_URL, "sha256": PDF, "locator": CREDIT["locator"]}]
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw",
        type=Path,
        help="Directory containing 316-review/avila.pdf. Requires PyMuPDF.",
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    data = (
        json.dumps(
            payload, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
        )
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Service SHA-256", digest)
    require(digest == SERVICE_SHA256, "Review the service pack before changing its pin")
    path = OUT / "service.json"
    if args.write:
        path.write_bytes(data)
    require(path.read_bytes() == data, "Service pack differs from the checked evidence")
    print("Verified 30 tensile results and 60 creep results across 20 individual tests")


if __name__ == "__main__":
    main()
