"""Rebuild the pinned ARL and Aerojet observation pack without network access.

The manual controls are from ARL-TR-10325, Figures 2–3 and Table 3, and
NASA CR-71751, Tables 22–23. See credits below and docs/report_observations.md.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_reports"
sys.path[:0] = [str(OBS), str(OUT)]
from _pins import RESEARCH_SHA256
from _report_pin import REPORTS_SHA256
from _storage import _ROW_KEY, canonical, checked_id, snapshot
from observations_pilot import read_csv, require

ARL = "t6-casem"
NASA = "cv-aerojet"
COPPER = "arl-c110-hv"
NASA_META = "checks/ntrs_snapshot.csv:19660013527.json"
DIGESTS = {
    ARL: "acafb0ac5495184f2fa06a7565ab8237db22ca8390dfede45fb9196b9be4d01d",
    NASA: "1954be3a5f61e1f54f9b9d96b96ad4469e247b669763271b337512121bc18a84",
    NASA_META: "478d6d261a0561a17bf21f93db670b3afa1f08feb15dca6d4d465871712ee9cb",
}
CREDITS = {
    ARL: {
        "authors": "Daniel Casem and Timothy Walter, DEVCOM Army Research Laboratory",
        "version": "ARL-TR-10325, April 2026",
        "license": "Distribution Statement A. Approved for public release, unlimited distribution.",
        "license_url": "https://arl.devcom.army.mil/arlreport/arl-tr-10325/",
        "locator": "PDF pp. 1, 3–4, 8–9, 12–13 and 19–20",
        "changes": (
            "Grouped individual Table 3 indentation pressures and digitized Figure 3 markers. "
            "Added SI values and review notes. The three ETP copper pressures extend the ledger."
        ),
    },
    NASA: {
        "authors": "Aerojet-General Corporation, Rocket Engine Operations – Nuclear",
        "version": "Report 2712, 1 January 1964, NASA CR-71751",
        "license": "NASA NTRS GOV_PUBLIC_USE_PERMITTED. No third-party content flagged.",
        "license_url": "https://ntrs.nasa.gov/citations/19660013527",
        "locator": "PDF pp. 1–2, 17, 31–32 and 123–127",
        "changes": (
            "Selected individual unnotched strengths in Tables 22–23. "
            "Added SI conversions, source-row context and holds on estimated strain."
        ),
    },
}
# ARL Table 3, p. 13. Keep the two original diagonals and *printed* load.
AL_INDENTS = (
    ("41.67", "41.67", 1047),
    ("41.37", "37.70", 1163),
    ("40.97", "40.53", 1095),
    ("40.16", "40.17", 1127),
    ("38.88", "41.23", 1133),
    ("41.69", "42.61", 1024),
    ("41.72", "39.38", 1106),
    ("40.93", "43.68", 1016),
)
CU_INDENTS = (
    ("175.10", "178.10", 583),
    ("176.90", "175.70", 585),
    ("173.20", "174.20", 603),
)
# Table 22 plate and Table 23 rolled ring forging. UTS, reported 0.2% yield in
# psi, ordered as printed within each temperature. "-" in the scan stays absent.
STRENGTHS = {
    ("cv-plate", "RT"): [(44800, 42000), (45100, 41800)],
    ("cv-plate", "-423"): [(72300, 53000), (71600, 52000)],
    ("cv-ring", "RT"): [(41400, 38400), (43700, 39500), (45400, 41100), (48700, 43400)],
    ("cv-ring", "-100"): [
        (46900, 44400),
        (48400, 43500),
        (51700, 43000),
        (53500, 44300),
    ],
    ("cv-ring", "-320"): [
        (61800, 46500),
        (62800, 44200),
        (64300, 45900),
        (64700, 49100),
    ],
    ("cv-ring", "-423"): [
        (63800, None),
        (65600, 51100),
        (68100, 54300),
        (68200, 53400),
    ],
    ("cv-ring", "200"): [
        (45900, 40800),
        (46400, 41100),
        (46500, 41000),
        (47200, 41700),
    ],
    ("cv-ring", "400"): [
        (38200, 35000),
        (38300, 35500),
        (38400, 34800),
        (38500, 35500),
    ],
}
ADDED_HOLDS = {
    "aerojet-head-travel": (
        "Table 22 estimates strain from machine head travel for all plate yields. "
        "Do not treat them as extensometer results."
    ),
    "author-grade-link": (
        "Section 3.2 describes the ETP plate using the C11000 designation. "
        "Table 3 labels the material ETP Cu. Confirm lot identity before grade-specific use."
    ),
}


def copper_rows():
    """ARL Table 3 copper entries outside the 5,720-row research snapshot."""
    for number, (d1, d2, pressure) in enumerate(CU_INDENTS, 1):
        row = {
            "source_id": ARL,
            "condition_id": COPPER,
            "locator": f"Table 3, p. 13, ETP Cu row {number}",
            "property": "vickers_hardness",
            "temperature": "294",
            "temperature_unit": "K",
            "T_K": 294.0,
            "value": str(pressure),
            "unit": "MPa",
            "value_SI": pressure * 1e6,
            "unit_SI": "Pa",
            "basis": "derived",
            "statistic": "single indentation",
            "n": "1",
            "uncertainty": "",
            "uncertainty_SI": None,
            "uncertainty_kind": "",
            "reference_K": None,
            "expansion_kind": "",
            "hold_ids": "",
            "flags": "report extension",
            "track": "report_extension",
            "csv_row": None,
            "notes": (
                f"Table 3 reports a Vickers pressure in MPa. Diagonals {d1} and {d2} µm. "
                "No tensile strength measurement. Additional transcription outside the research snapshot."
            ),
        }
        row["row_id"] = sha256(canonical([row[k] for k in _ROW_KEY])).hexdigest()[:24]
        yield row


def strength_details(row, expected):
    cid, temp, prop = row["condition_id"], row["temperature"], row["property"]
    plate = cid == "cv-plate"
    table = 22 if plate else 23
    index = int(row["locator"].split()[-1])
    key = (cid, temp, index, prop)
    require(
        row["locator"]
        == f"PDF p. {table + 102}, Table {table}, {temp}, unnotched row {index}",
        key,
    )
    require(int(row["value"]) == expected.pop(key) and row["unit"] == "psi", key)
    if temp == "RT":
        require(row["T_K"] is None and not row["temperature_unit"], key)
    else:
        kelvin = (Decimal(temp) - 32) * 5 / 9 + Decimal("273.15")
        require(
            row["T_K"] == float(round(kelvin, 12))
            and row["temperature_unit"] == "degF",
            key,
        )
    is_yield = prop == "sigma_y"
    estimated = plate and is_yield
    history = {
        "table": table,
        "unnotched_row": index,
        "strain_rate_nominal_per_min": 0.005,
        "stress_control_possible": temp == "-423",
        "temperature_role": "test",
        "yield_cell_present": STRENGTHS[cid, temp][index - 1][1] is not None,
    }
    if not plate:
        history["heat"] = "4034"
    if is_yield:
        history["yield_definition"] = (
            "0.2% as printed. Offset interpretation unverified."
        )
        history["strain_basis"] = (
            "estimated from head travel"
            if estimated
            else "instrument uncertain"
            if temp == "-423"
            else "not identified by specimen"
        )
    return {
        "method": "uniaxial_tensile",
        "history": history,
        "transformations": [
            "Unnotched individual strength. Row number resets within each temperature group."
        ],
    }


def indent_details(row):
    cu = row["condition_id"] == COPPER
    index = int(row["locator"].split()[-1])
    d1, d2, value = (CU_INDENTS if cu else AL_INDENTS)[index - 1]
    load_N, load_gf = (9.81, 1000) if cu else (0.98, 100)
    material = "ETP Cu" if cu else "Al"
    require(
        row["locator"] == f"Table 3, p. 13, {material} row {index}"
        and row["value"] == str(value)
        and f"{d1} and {d2} µm" in row["notes"],
        row["locator"],
    )
    return {
        "method": "vickers_indentation",
        "history": {
            "table": 3,
            "indentation": index,
            "dwell_s": 15,
            "diagonals_um": [float(d1), float(d2)],
            "load_N": load_N,
            "load_gf": load_gf,
            "temperature_role": "test",
            "printed_label": "ETP Cu" if cu else "6061-T6511 Al",
        },
        "transformations": [
            "Retained the reported indentation pressure in MPa. No conventional HV scale or tensile conversion."
        ],
    }


def flow_details(row, loading):
    # Recompute marker ordinates independently and compare the log-axis
    # abscissae to the rates printed in Fig. 2. No fits enter the catalog.
    marker = json.loads(loading["details_json"])
    y, x, rate = map(float, (marker["y_pt"], marker["x_pt"], marker["rate_per_s"]))
    stress = 360 + (311.514 - y) * 80 / (311.514 - 76.294)
    rate_at_x = 10 ** (-3 + 8 * (x - 138.618) / (490.308 - 138.618))
    require(
        marker["compression_true_strain"] == "0.1"
        and abs(rate_at_x / rate - 1) < 0.03
        and round(stress, 1) == float(row["value"])
        and row["uncertainty"] == "0.5"
        and row["uncertainty_SI"] == 500000.0,
        row["locator"],
    )
    return {
        "method": "uniaxial_compression",
        "history": {
            "figure": 3,
            "rate_figure": 2,
            "temperature_role": "initial",
            "thermal_regime": "largely isothermal" if rate < 1 else "adiabatic",
            "true_strain": 0.1,
            "instantaneous_strain_rate_per_s": rate,
        },
        "transformations": [
            (
                "Read a Figure 3 marker at 0.1 true strain. Rate from Figure 2. "
                "The 0.5 MPa reading allowance covers placement and rounding only."
            )
        ],
    }


def source_checks(sources, raw):
    archive = {r["reference"]: r for r in read_csv("archive.csv")}
    for key, pin in DIGESTS.items():
        require(archive[key]["sha256"] == pin, key)
        if raw:
            require(
                sha256((raw / archive[key]["path"]).read_bytes()).hexdigest() == pin,
                key,
            )
    for source in sources:
        sid = source["source_id"]
        require(
            source["sha256"] == DIGESTS[sid]
            and source["url"] == archive[sid]["origin"],
            sid,
        )
        prefix = (
            "Distribution Statement A"
            if sid == ARL
            else "NASA NTRS metadata states GOV_PUBLIC_USE_PERMITTED"
        )
        require(source["rights"].startswith(prefix), sid)
    (meta,) = (
        r
        for r in read_csv("checks/ntrs_snapshot.csv")
        if r["citation_id"] == "19660013527"
    )
    require(
        meta["sha256"] == DIGESTS[NASA_META]
        and meta["distribution"] == "PUBLIC"
        and meta["disseminated"] == "DOCUMENT_AND_METADATA"
        and meta["determination_type"] == "GOV_PUBLIC_USE_PERMITTED"
        and meta["nested_third_party"] == "false"
        and not meta["top_third_party"],
        "Review NTRS rights",
    )
    if raw:
        citation = json.loads((raw / archive[NASA_META]["path"]).read_bytes())
        require(
            citation["copyright"]["containsThirdPartyMaterial"] is False
            and citation["copyright"]["determinationType"] == meta["determination_type"]
            and citation["distribution"] == meta["distribution"]
            and citation["disseminated"] == meta["disseminated"],
            "Unexpected NTRS metadata",
        )
    return {
        NASA: [
            {
                "url": meta["endpoint"],
                "sha256": meta["sha256"],
                "notice": meta["determination_type"],
            }
        ],
        ARL: [
            {
                "url": CREDITS[ARL]["license_url"],
                "notice": "Distribution Statement A, PDF pp. 1, 3 and 4.",
            }
        ],
    }


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Unreviewed snapshot")
    data = {key: [] for key in tables}
    sources = data["sources"] = [
        s for s in tables["sources"] if s["source_id"] in CREDITS
    ]
    require(len(sources) == 2, "Missing sources")
    support = source_checks(sources, raw)

    rows = [
        r
        for r in tables["observations"]
        if r["source_id"] == ARL
        or (r["source_id"] == NASA and r["property"] in {"sigma_y", "sigma_uts"})
    ]
    require(
        Counter(r["source_id"] for r in rows) == {ARL: 20, NASA: 55},
        "Review source scope",
    )
    ids = {checked_id(r) for r in rows}
    cids = {r["condition_id"] for r in rows}
    data["conditions"] = [c for c in tables["conditions"] if c["condition_id"] in cids]
    data["conditions"].append(
        {
            "condition_id": COPPER,
            "family": "C110",
            "material": "ETP Cu",
            "grade": "C11000",
            "route": "unknown",
            "state": "annealed",
            "orientation": "through thickness",
            "form": "face of nominal 6.35 mm plate",
            "track": "report_extension",
            "details": (
                "ARL §3.2 names ETP copper as 110 or C11000. Lot chemistry unverified. "
                "Table 3 reports indentation on planes parallel to the plate face. "
                "CM-400AT, 9.81 N (1000 gf), 15 s dwell."
            ),
        }
    )
    rows.extend(copper_rows())
    rows.sort(key=checked_id)
    require(len({checked_id(r) for r in rows}) == 78, "Repeated observation")
    data["observations"] = rows
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in ids
    ]
    data["screening"].extend(
        {"row_id": r["row_id"], "split_block": ARL}
        for r in rows
        if r["condition_id"] == COPPER
    )
    data["loading"] = [r for r in tables["loading"] if r["condition_id"] in cids]
    loads = {(r["condition_id"], r["locator"]): r for r in data["loading"]}
    require(len(loads) == 12, "Missing compression metadata")
    data["row_holds"] = [h for h in tables["row_holds"] if h["row_id"] in ids]
    require(
        Counter(h["rule"] for h in data["row_holds"]) == {"aerojet-extensometer": 5},
        "Unexpected holds",
    )
    data["holds"] = [h for h in tables["holds"] if h["rule"] == "aerojet-extensometer"]
    data["holds"].extend(
        {"rule": rule, "reason": text} for rule, text in ADDED_HOLDS.items()
    )
    expected = {
        (cid, temp, index, prop): value
        for (cid, temp), group in STRENGTHS.items()
        for index, pair in enumerate(group, 1)
        for prop, value in zip(("sigma_uts", "sigma_y"), pair, strict=True)
        if value is not None
    }
    details = {}
    for row in rows:
        uid, cid = row["row_id"], row["condition_id"]
        require(row["n"] == "1" and row["unit_SI"] == "Pa", uid)
        scale = 1e6 if row["source_id"] == ARL else 6894.757293168
        require(
            math.isclose(float(row["value"]) * scale, row["value_SI"], rel_tol=1e-12),
            uid,
        )
        rule = None
        if row["source_id"] == NASA:
            detail = strength_details(row, expected)
            if cid == "cv-plate" and row["property"] == "sigma_y":
                rule = "aerojet-head-travel"
                row["basis"] = "estimated"
                row["flags"] += "|estimated strain"
        else:
            require(
                row["unit"] == "MPa"
                and row["T_K"] == 294
                and row["temperature_unit"] == "K",
                uid,
            )
            if row["property"] == "vickers_hardness":
                detail = indent_details(row)
                if cid == COPPER:
                    rule = "author-grade-link"
            else:
                detail = flow_details(row, loads.pop((cid, row["locator"])))
        if rule:
            data["row_holds"].append({"row_id": uid, "rule": rule})
            row["hold_ids"] = "|".join(filter(None, [row["hold_ids"], rule]))
            if "specific hold" not in row["flags"].split("|"):
                row["flags"] = "|".join(filter(None, [row["flags"], "specific hold"]))
        details[uid] = detail
    require(not loads and not expected, "Incomplete report controls")
    return {
        "credits": CREDITS,
        "tables": data,
        "support": support,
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
        help="Verify both PDFs and the NTRS record against a local cache",
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    content = (
        json.dumps(
            payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
        )
        + "\n"
    ).encode()
    digest = sha256(content).hexdigest()
    print("Reports SHA-256", digest)
    require(
        digest == REPORTS_SHA256,
        "Review report observations before changing their digest",
    )
    path = OUT / "reports.json"
    if args.write:
        path.write_bytes(content)
    require(path.read_bytes() == content, "Pack differs from report controls")
    print("Verified 75 snapshot measurements and 3 additional report observations")


if __name__ == "__main__":
    main()
