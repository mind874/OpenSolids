"""Compare both public identity paths with frozen source cells using separate SI arithmetic."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import sys
from collections import Counter, defaultdict
from decimal import Decimal as D
from decimal import localcontext
from pathlib import Path

import opensolids as osl

ROOT = Path(__file__).resolve().parents[1]
CONTROLS = ROOT / "tests/fixtures/verification/point_controls.csv"
STEEL = ROOT / "tests/fixtures/verification/eichler_controls.csv"
COPPER = ROOT / "tools/data/krishna2012.json"
CONTROLS_SHA = "d30044739aadf876588e5a7f7a91117be89cc24c6ab4d35796fcc22e166dc941"
STEEL_SHA = "333d00a8175ec87c4507ce51945f6ed22d50fbd3743cb0fa8cd38ff6f5a8240b"
COPPER_SHA = "607a8d21aaad32ad2bba89ff18891b4069fa56767519954cc070c04f078c54aa"
SCALES = {
    "W/(m*K)": ("W/(m*K)", 1),
    "1": ("1", 1),
    "mm^2/s": ("m^2/s", "1e-6"),
    "g/cm^3": ("kg/m^3", 1000),
    "J/(kg*K)": ("J/(kg*K)", 1),
    "MPa": ("Pa", "1e6"),
    "GPa": ("Pa", "1e9"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def control_file(path, expected):
    raw = path.read_bytes()
    require(
        hashlib.sha256(raw).hexdigest() == expected,
        f"Changed source controls {path.name}",
    )
    return raw


def controls():
    raw = control_file(CONTROLS, CONTROLS_SHA)
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf8"))))
    rows.extend(
        csv.DictReader(io.StringIO(control_file(STEEL, STEEL_SHA).decode("utf8")))
    )
    copper = json.loads(control_file(COPPER, COPPER_SHA))
    sid = "curated-public-src:krishna-2012"
    cid = "c101-annealed-krishna"
    for row in copper["values"]:
        t = str(row["temperature_K"])
        rows.append(
            {
                "row_id": hashlib.sha256(f"{sid}|{cid}|k|{t}K".encode()).hexdigest()[
                    :24
                ],
                "source_id": sid,
                "condition_id": cid,
                "property": "k",
                "temperature": t,
                "temperature_unit": "K",
                "statistic": copper["statistic"],
                "value": str(row["k_W_per_m_K"]),
                "unit": "W/(m*K)",
                "basis": "derived",
                "n": "3",
                "uncertainty": "",
                "uncertainty_kind": "",
                "locator": copper["value_locator"],
                "sha256": COPPER_SHA,
                "material": "C101",
                "grade": copper["grade"],
                "route": "unspecified",
                "orientation": "unknown",
                "state": copper["state"],
                "form": "12.7 mm diameter × 3 mm disc",
            }
        )
    require(
        len(rows) == 460 and len({r["row_id"] for r in rows}) == 460,
        "Unexpected control set",
    )
    return rows


def to_si(row):
    t = D(row["temperature"])
    if row["temperature_unit"] == "degC":
        t += D("273.15")
    elif row["temperature_unit"] == "degF":
        t = (t - 32) * 5 / 9 + D("273.15")
    else:
        require(row["temperature_unit"] == "K", "Unrecognized temperature scale")
    if row["unit"] == "psi":
        # Exact pound and inch definitions and standard gravity.
        unit, scale = "Pa", D("0.45359237") * D("9.80665") / D("0.0254") ** 2
    else:
        unit, factor = SCALES[row["unit"]]
        scale = D(factor)
    return (
        t,
        D(row["value"]) * scale,
        unit,
        None if not row["uncertainty"] else D(row["uncertainty"]) * scale,
    )


def check_one(r):
    label = r["row_id"]
    t, y, unit, error = to_si(r)
    actual = osl.point(label, purpose="reference")
    require(
        actual.row_ids == (label,)
        and actual.query == label
        and actual.property_key == r["property"],
        f"{label} identity",
    )
    require(
        len(actual.sources) == 1
        and actual.sources[0].metadata["sha256"] == r["sha256"],
        f"{label} source",
    )
    mat = osl.material(actual.material_id)
    expected = {
        "family": r["material"],
        "route": r["route"],
        "condition_id": r["condition_id"],
        "state": r["state"],
        "form": r["form"],
        "orientation": r["orientation"],
    }
    require(
        all(mat.metadata[k] == v for k, v in expected.items()), f"{label} condition"
    )
    require(
        mat.metadata.get("reported_grade", mat.metadata["grade"]) == r["grade"],
        f"{label} grade",
    )
    if r["route"] == "DED":
        expected_variant = "WAAM" if r["source_id"] == "ni-718-waam" else "LP-DED"
        require(
            mat.metadata["process_variant"] == expected_variant,
            f"{label} deposition process",
        )
        if expected_variant == "LP-DED":
            require(expected_variant in r["locator"], f"{label} laser powder route")
    e = actual.evidence[0]
    for k in (
        "source_id",
        "statistic",
        "value",
        "basis",
        "locator",
        "temperature",
        "temperature_unit",
        "unit",
        "condition_id",
        "uncertainty_kind",
    ):
        require((e.get(k) or "") == r[k], f"{label} {k}")
    if r["source_id"].endswith("bhandari"):
        require(e["protocol_discs"] == 3 and not e["n"], f"{label} protocol")
    else:
        require((e.get("n") or "") == r["n"], f"{label} sample count")
    require(
        abs(actual.temperature_K - float(t)) <= 2 * math.ulp(float(t)),
        f"{label} unit conversion to kelvin",
    )
    require(
        actual.evaluated_temperature_K == actual.temperature_K
        and not actual.clamped
        and not actual.extrapolated,
        f"{label} temperature adjustment",
    )
    require(
        actual.units == unit
        and math.isclose(actual.value, float(y), rel_tol=2e-13, abs_tol=0),
        f"{label} SI value",
    )
    if error is None:
        require(
            actual.uncertainty is None and not e.get("uncertainty"),
            f"{label} invented uncertainty",
        )
    else:
        require(D(e["uncertainty"]) == D(r["uncertainty"]), f"{label} uncertainty")
        require(
            actual.uncertainty
            and math.isclose(
                actual.uncertainty[0]["value"], float(error), rel_tol=2e-13
            ),
            f"{label} SI uncertainty",
        )
        require(
            actual.uncertainty[0]["kind"] == r["uncertainty_kind"],
            f"{label} uncertainty definition",
        )
    provider_id = mat.metadata["source_material_id"]
    for name in (actual.material_id, provider_id):
        trace = osl.evaluate(
            name,
            actual.property_key,
            actual.temperature_K,
            purpose="reference",
            units=r["unit"],
        )
        require(
            trace.row_ids == (label,)
            and trace.data_revision == actual.data_revision
            and trace.sources == actual.sources,
            f"{label} trace did not round-trip through {name}",
        )
        require(
            math.isclose(trace.value, float(r["value"]), rel_tol=2e-13),
            f"{label} original unit",
        )
    return actual


def closes(reported):
    """Intervals for half the last printed unit, using Table A1's original units."""

    def bounds(text):
        value = D(text)
        delta = D("0.5") * D(10) ** value.as_tuple().exponent
        return value - delta, value + delta

    lo, hi = bounds(reported["k"])
    factors = [bounds(reported[key]) for key in ("diffusivity", "rho", "cp")]
    # Original product uses mm²/s, g/cm³, and J/(kg K).
    return (
        math.prod(lower for lower, _ in factors) / 1000 <= hi
        and math.prod(upper for _, upper in factors) / 1000 >= lo
    )


def check():
    rows = controls()
    packed = []
    curves = 0
    for hit in osl.search():
        for key in hit.property_coverage:
            curve = osl.material(hit.id).curve(key)
            if curve.temperatures is not None:
                curves += 1
                packed.extend(r["row_id"] for r in curve.metadata["evidence"])
    require(
        Counter(packed) == Counter(r["row_id"] for r in rows),
        "Extraneous, duplicate or missing evidence",
    )
    thermal = defaultdict(dict)
    strength = defaultdict(dict)
    with localcontext() as ctx:
        ctx.prec = 44
        for r in rows:
            result = check_one(r)
            if r["condition_id"] == "ni-718-thermal":
                thermal[r["temperature"]][r["property"]] = (
                    r["value"],
                    r["row_id"],
                    result.evidence[0].get("inputs"),
                )
            if r["property"] in ("sigma_y", "sigma_uts"):
                strength[result.material_id, result.temperature_K][r["property"]] = (
                    result.value
                )
        for temp, terms in thermal.items():
            require(
                closes({k: v[0] for k, v in terms.items()}),
                f"Unreconciled IN718 conductivity at {temp} °C",
            )
            parents = {k: v[1] for k, v in terms.items() if k != "k"}
            require(terms["k"][2] == parents, f"Wrong IN718 operands at {temp} °C")
        for key, values in strength.items():
            require(
                0 < values["sigma_y"] <= values["sigma_uts"],
                f"Review tensile strengths for {key}",
            )
        # Source DOI 10.3390/app15031372, Table A1. Keep the entire unresolved row out.
        require(
            not closes(
                {"diffusivity": "5.026", "rho": "7.860", "cp": "424.235", "k": "18.732"}
            ),
            "Invalid negative control for IN718",
        )
        for key in ("k", "rho", "cp", "diffusivity"):
            require(
                not osl.material("in718-lpbf-as-deposited")
                .curve(key)
                .supports(1273.15),
                f"Released inconsistent IN718 {key} at 1000 °C",
            )
    return {
        "status": "passed",
        "version": osl.__version__,
        "points": len(rows),
        "curves": curves,
        "by_basis": dict(Counter(r["basis"] for r in rows)),
        "reported_uncertainties": sum(bool(r["uncertainty"]) for r in rows),
        "strength_pairs": len(strength),
        "thermal_products": len(thermal),
        "excluded_inconsistent_cells": 4,
        "control_sha256": [CONTROLS_SHA, COPPER_SHA, STEEL_SHA],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        results = check()
    except (KeyError, ValueError, TypeError, ArithmeticError, OSError) as exc:
        print(f"Point verification failed. {exc}", file=sys.stderr)
        return 1
    print(json.dumps(results, indent=2 if args.json else None, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
