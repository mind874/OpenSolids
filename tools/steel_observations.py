"""Reproduce the SS316 observation pack offline from the pinned research index.

Controls transcribed directly from the scanned NASA CR-54151, Tables 1, B-1
and B-2. SHA-256 pins bind this review to one PDF and one NTRS API response.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_steel"
sys.path[:0] = [str(OBS), str(OUT)]
from _pins import RESEARCH_SHA256
from _steel_pin import STEEL_SHA256
from _storage import checked_id, snapshot

SOURCE = "ss-nasa65"
NTRS = "https://ntrs.nasa.gov/citations/19650024830"
API = "https://ntrs.nasa.gov/api/citations/19650024830"
PDF = API + "/downloads/19650024830.pdf"
PDF_SHA256 = "e49fc04ec2e4a894c2f8f5032a1ec8eb19dc9b55669d206e8741ff7a8ac75a27"
API_SHA256 = "874a44892ba7ae52787e3135664c6ee39bdb8d761b14fbaab91a2133df17e59f"
PERMISSION = "GOV_PUBLIC_USE_PERMITTED"
DENSITY_HOLD = "matolich-density-method"
CREDIT = {
    "authors": "J. Matolich, Jr., Battelle Memorial Institute, Columbus, Ohio, for NASA",
    "version": "NASA CR-54151, BATT-7096, September 15, 1965",
    "license": (
        "NASA NTRS GOV_PUBLIC_USE_PERMITTED. Public contractor report. "
        "No third-party material flagged. No copyright owner named in the record."
    ),
    "license_url": NTRS,
    "locator": "PDF pp. 2–3, 7–12, 25–26, 28–30. Tables 1, B-1 and B-2.",
    "changes": (
        "Selected Battelle density and conductivity observations by heat and equilibrium, "
        "added SI conversions, method context and review holds. Excluded the rejected value."
    ),
    "disclaimer": (
        "The report's notice on PDF p. 2 disclaims warranties of accuracy, completeness, "
        "usefulness and noninfringement, and liability for use or resulting damages."
    ),
}
# Specimen label, heat number, square stock side in inches, table suffix.
HEATS = {
    "ss-nasa-3a": ("3A", "38514", "1.5", 1),
    "ss-nasa-4a": ("4A", "18227", "1.25", 2),
}
# Fahrenheit section mean, conductivity as printed, chronological equilibrium.
# B-1 (PDF p. 29) and B-2 (PDF p. 30), left and then right column groups.
# Exclude the 4A 879 °F cell marked (b) "Rejected, loss of precision."
# Blank k at 73 °F (3A) and at 70 and 82 °F (4A) also stays absent.
CONDUCTIVITY = {
    "3A": [
        (33, "7.50", 2),
        (143, "8.23", 2),
        (159, "8.45", 1),
        (240, "8.92", 1),
        (245, "8.92", 2),
        (285, "9.14", 3),
        (292, "9.08", 6),
        (316, "9.55", 1),
        (317, "9.19", 2),
        (363, "9.44", 2),
        (370, "9.54", 1),
        (407, "9.88", 1),
        (442, "10.02", 4),
        (466, "10.11", 3),
        (477, "10.12", 6),
        (602, "10.93", 5),
        (630, "11.00", 3),
        (645, "10.93", 6),
        (727, "11.33", 4),
        (747, "11.24", 3),
        (764, "11.49", 6),
        (823, "11.54", 3),
        (840, "11.77", 6),
        (980, "12.78", 4),
        (982, "12.69", 5),
        (1155, "13.63", 4),
        (1265, "14.08", 4),
        (1309, "14.23", 5),
        (1544, "15.33", 5),
        (1675, "16.00", 5),
    ],
    "4A": [
        (31, "7.66", 1),
        (144, "8.43", 1),
        (164, "8.58", 2),
        (216, "9.08", 1),
        (250, "9.07", 2),
        (276, "8.92", 3),
        (321, "9.62", 1),
        (329, "9.23", 6),
        (332, "9.56", 2),
        (367, "9.82", 1),
        (391, "9.78", 2),
        (430, "9.84", 2),
        (444, "9.84", 4),
        (453, "9.83", 3),
        (545, "10.33", 6),
        (616, "10.5", 3),
        (622, "10.8", 5),
        (724, "11.1", 4),
        (733, "11.1", 3),
        (742, "11.2", 6),
        (807, "11.3", 3),
        (966, "12.0", 6),
        (974, "12.2", 4),
        (1020, "12.9", 5),
        (1147, "13.2", 4),
        (1255, "13.7", 4),
        (1362, "14.5", 5),
        (1594, "16.3", 5),
        (1734, "16.8", 5),
    ],
}
# The report does not identify a Btu variant. Use the ledger's stated IT
# convention, converting the denominator temperature *interval* separately.
K_SCALE = Decimal("1055.05585262") * 9 / (3600 * Decimal("0.3048") * 5)


def require(ok, detail):
    if not ok:
        raise ValueError(f"Review NASA CR-54151 controls: {detail}")


def check_rights(citation):
    rights = citation["copyright"]
    require(
        citation["id"] == 19650024830
        and {"NASA-CR-54151", "BATT-7096"} <= set(citation["otherReportNumbers"])
        and citation["stiType"] == "CONTRACTOR_REPORT"
        and citation["distribution"] == "PUBLIC"
        and citation["disseminated"] == "DOCUMENT_AND_METADATA"
        and citation["downloadsAvailable"] is True
        and citation["onlyAbstract"] is False
        and rights["determinationType"] == PERMISSION
        and rights["containsThirdPartyMaterial"] is False
        and "containsThirdPartyMaterial" not in citation
        and rights.get("owner") is None
        and all(
            rights["belongsTo" + party] is False
            for party in ("UsGov", "Contractor", "Publisher", "Authors")
        ),
        "NTRS distribution, third-party and ownership fields",
    )


def source_checks(source, raw):
    require(
        source["url"] == PDF
        and source["sha256"] == PDF_SHA256
        and source["rights_url"] == NTRS
        and PERMISSION in source["rights"]
        and source["year"] == "1965"
        and source["track"] == "stainless",
        "ledger citation",
    )
    if raw is not None:
        pdf = (raw / "stainless/nasa.pdf").read_bytes()
        citation = (raw / "steel-review/19650024830.json").read_bytes()
        require(sha256(pdf).hexdigest() == PDF_SHA256, "PDF bytes")
        require(sha256(citation).hexdigest() == API_SHA256, "NTRS record bytes")
        check_rights(json.loads(citation))
    return [
        {
            "url": API,
            "sha256": API_SHA256,
            "accessed": "2026-12-29",
            "notice": PERMISSION,
            "distribution": "PUBLIC",
            "disseminated": "DOCUMENT_AND_METADATA",
            "category": "CONTRACTOR_REPORT",
            "third_party": "copyright.containsThirdPartyMaterial=false, no top-level flag",
            "ownership": "No owner supplied. All belongsTo fields false.",
        }
    ]


def annotate(row, expected):
    uid = checked_id(row)
    specimen, heat, _, table = HEATS[row["condition_id"]]
    history = {"heat": heat, "specimen_id": specimen}
    require(
        row["basis"] == "measured"
        and row["statistic"] == "single test"
        and row["n"] == "1"
        and not row["hold_ids"]
        and not row["uncertainty"]
        and row["uncertainty_SI"] is None
        and row["track"] == "stainless",
        uid,
    )
    if row["property"] == "rho":
        require(
            row["locator"] == f"Table 1, PDF p. 8, {specimen}"
            and row["temperature"] == "20"
            and row["temperature_unit"] == "degC"
            and row["T_K"] == 293.15
            and row["value"] == "7.95"
            and row["unit"] == "g/cm^3"
            and row["value_SI"] == 7950.0
            and row["unit_SI"] == "kg/m^3",
            uid,
        )
        row.update(hold_ids=DENSITY_HOLD, flags="specific hold", n="")
        history.update(
            table="1", pdf_page=8, temperature_role="reported test temperature"
        )
        return {
            "method": "density_method_unspecified",
            "history": history,
            "transformations": [
                (
                    "Table 1 footnote (c) attributes density to Battelle. One result per specimen. "
                    "Cleared the ledger count of one because replicate count and method are unspecified."
                )
            ],
        }

    temp = int(row["temperature"])
    value, equilibrium = expected.pop((specimen, temp))
    kelvin = Decimal(temp - 32) * 5 / 9 + Decimal("273.15")
    require(
        row["locator"]
        == f"Table B-{table}, {specimen}, equilibrium {equilibrium}, {temp} °F"
        and row["temperature_unit"] == "degF"
        and row["T_K"] == float(round(kelvin, 12))
        and row["value"] == value
        and row["unit"] == "Btu/(hr*ft*delta_degF)"
        and row["unit_SI"] == "W/(m*K)"
        and row["flags"] == "IT Btu assumed"
        and math.isclose(
            row["value_SI"], float(Decimal(value) * K_SCALE), rel_tol=1e-14
        ),
        (uid, specimen, temp, value, equilibrium),
    )
    history.update(
        table=f"B-{table}",
        pdf_page=28 + table,
        equilibrium=equilibrium,
        temperature_role="mean of a specimen section between adjacent thermocouples",
        lower_temperature_recheck=equilibrium == 6,
        reference_material="Armco iron",
        approximate_vacuum_Torr=2e-5,
        absolute_error_estimate_pct=5,
        reproducibility_same_reference_pct=2,
        interpretation=(
            "One section observation. Six chronological equilibria on one specimen. "
            "Method-level error estimates from report p. 6 and Appendix A, no per-point scatter."
        ),
    )
    return {
        "method": "longitudinal_steady_state_comparison",
        "history": history,
        "transformations": [
            (
                "Btu per hour per square foot times foot per degree Fahrenheit. "
                "Assume IT Btu (1055.05585262 J) and use 5/9 K per °F interval. "
                "The report does not name a Btu variant."
            )
        ],
    }


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "unreviewed evidence database")
    data = {key: [] for key in tables}
    (source,) = data["sources"] = [
        s for s in tables["sources"] if s["source_id"] == SOURCE
    ]
    support = source_checks(source, raw)
    data["conditions"] = [c for c in tables["conditions"] if c["condition_id"] in HEATS]
    require(len(data["conditions"]) == 2, "specimen conditions")
    for condition in data["conditions"]:
        specimen, heat, width, _ = HEATS[condition["condition_id"]]
        require(
            condition["grade"] == "AISI Type 316"
            and condition["family"] == condition["material"] == "SS316"
            and condition["route"] == "wrought"
            and condition["state"] == "hot rolled, annealed and pickled"
            and condition["form"] == f"{width} in square × 12 in bar"
            and condition["orientation"] == "longitudinal test along specimen"
            and condition["details"].startswith(f"{specimen}, heat {heat}."),
            specimen,
        )
        condition["details"] = (
            f"{specimen}, heat {heat}. As received. Conductivity along a machined "
            "0.900 in diameter × 5.715 in measuring section. Relation to the rolling "
            "direction unreported. Density method unspecified."
        )
    rows = data["observations"] = [
        r
        for r in tables["observations"]
        if r["source_id"] == SOURCE and r["property"] in {"k", "rho"}
    ]
    ids = {checked_id(r) for r in rows}
    require(len(rows) == len(ids) == 61, "observation count")
    require(
        not any(r["row_id"] in ids for r in tables["row_holds"]),
        "unexpected ledger hold",
    )
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in ids
    ]
    require(
        {r["row_id"] for r in data["screening"] if r["split_block"] == SOURCE} == ids,
        "shared source block",
    )
    data["holds"] = [
        {
            "rule": DENSITY_HOLD,
            "reason": "Table 1 gives Battelle density at 20 °C without a method, replicate count or uncertainty.",
        }
    ]
    expected = {
        (specimen, temp): (value, eq)
        for specimen, measurements in CONDUCTIVITY.items()
        for temp, value, eq in measurements
    }
    details = {}
    for row in rows:
        uid = row["row_id"]
        detail = details[uid] = annotate(row, expected)
        if row["hold_ids"]:
            data["row_holds"].append({"row_id": uid, "rule": DENSITY_HOLD})
        # The common loader reads the specimen filter from the loading sidecar.
        data["loading"].append(
            {
                "source_id": SOURCE,
                "condition_id": row["condition_id"],
                "locator": row["locator"],
                "details_json": json.dumps(
                    {"specimen_id": detail["history"]["specimen_id"]}
                ),
                "event_observed": None,
                "life_unit": None,
            }
        )
    require(not expected and len(data["row_holds"]) == 2, "missing table controls")
    return {
        "credits": {SOURCE: CREDIT},
        "support": {SOURCE: support},
        "tables": data,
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
        help="Additionally verify the cached report and NASA API response",
    )
    parser.add_argument(
        "--write", action="store_true", help="Restore the reviewed pack only"
    )
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    content = (
        json.dumps(
            payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
        )
        + "\n"
    ).encode()
    digest = sha256(content).hexdigest()
    print("Steel SHA-256", digest)
    require(digest == STEEL_SHA256, "pack digest")
    path = OUT / "steel.json"
    if args.write:
        path.write_bytes(content)
    require(path.read_bytes() == content, "pack differs from the reviewed controls")
    print("Verified 59 SS316 conductivity observations and 2 held densities")


if __name__ == "__main__":
    main()
