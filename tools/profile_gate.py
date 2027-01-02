"""Pin estimate recipes separately and replay every released/observation input by row ID."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import itertools
import json
import math
from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as Q
from pathlib import Path

import numpy as np

import opensolids as osl
from opensolids import _profiles as historical
from opensolids._profiles import ENTRIES, _build, _handbook
from opensolids.units import conversion_factor, convert_values

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "src/opensolids/_profiles/_revisions.py"


CONTROLS = ROOT / "tests/fixtures/verification/profile_controls.csv"
CONTROL_SHA256 = "bd276a035769e20006c4bc832a997569954283d5ba42080f9e9aa321a7ee959c"
# Separate dimensional calculation. Temperatures are absolute. A per-degree
# quantity instead uses a ratio of temperature differences.
LB = Q("0.45359237")
INCH = Q("0.0254")
IT_BTU = Q("1055.05585262")
INVERSE_F = Q(9, 5)
THERMAL = IT_BTU / 3600 / (12 * INCH) * INVERSE_F
SCALE = {
    "W/(m*K)": {
        "W/(m*K)": 1,
        "Btu_it/(ft*h*delta_degF)": THERMAL,
        "Btu_it/(hr*ft*delta_degF)": THERMAL,
    },
    "Pa": {
        "Pa": 1,
        "MPa": 10**6,
        "GPa": 10**9,
        "ksi": 1000 * LB * Q("9.80665") / INCH**2,
        "Mpsi": 10**6 * LB * Q("9.80665") / INCH**2,
    },
    "kg/m^3": {"kg/m^3": 1, "g/cm^3": 1000, "kg/dm^3": 1000, "lb/in^3": LB / INCH**3},
    "J/(kg*K)": {
        "J/(kg*K)": 1,
        "kJ/(kg*K)": 1000,
        "J/(g*K)": 1000,
        "Btu_it/(lb*delta_degF)": IT_BTU * INVERSE_F / LB,
    },
    "m^2/s": {"m^2/s": 1, "mm^2/s": Q("1e-6")},
    "1": {"1": 1, "ppm": Q("1e-6"), "mm/mm": 1, "um/m": Q("1e-6")},
    "1/K": {"1/K": 1, "ppm/K": Q("1e-6"), "ppm/delta_degF": Q("1e-6") * INVERSE_F},
}
SI = {
    "k": "W/(m*K)",
    "rho": "kg/m^3",
    "cp": "J/(kg*K)",
    "diffusivity": "m^2/s",
    "E": "Pa",
    "E_dynamic": "Pa",
    "sigma_y": "Pa",
    "sigma_uts": "Pa",
    "nu": "1",
    "nu_dynamic": "1",
    "eps_th": "1",
    "alpha": "1/K",
    "alpha_mean": "1/K",
    "alpha_model": "1/K",
}


def _temperature(text, scale):
    if scale == "nominal" and not text:
        return None
    if scale == "K":
        return float(Q(text))
    if scale == "degC":
        return float(Q(text) + Q("273.15"))
    if scale == "degF":
        return float((Q(text) + Q("459.67")) * 5 / 9)
    raise ValueError(f"Unknown profile control scale {scale!r}")


def controls():
    raw = CONTROLS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONTROL_SHA256:
        raise ValueError("Profile controls changed. Recheck the original source cells.")
    refs = {}
    for r in csv.DictReader(io.StringIO(raw.decode("utf8"))):
        key = r["source"], r["property"]
        if key in refs:
            raise ValueError(f"Duplicate profile control {key}")
        refs[key] = r
    return refs


def conversion(s):
    native = s["unit"]
    target = SI[s["key"]]
    factor = SCALE[target][native]
    if target != s["output_unit"] or not math.isclose(
        conversion_factor(native, target), float(factor), rel_tol=2e-14
    ):
        raise ValueError(
            f"Profile unit mismatch for {s['source']['identifier']} / {s['key']}"
        )
    for v in s["values"]:
        expected = float(Q(str(v)) * factor)
        if not math.isclose(
            float(convert_values(v, native, target)), expected, rel_tol=2e-14
        ):
            raise ValueError(f"Profile conversion changed for {v} {native}")
    return factor


# Independent transcription of NASA SNP-HDBK-0008, rev 3.1, pp. 79–95 and
# 228–236 of the PDF. Calculate SI values in decimal, without reading the
# runtime coefficient list. Keep branch decisions on the exact binary input.
HANDBOOK_DOMAINS = {
    ("snp-718", "k"): (115, 1367),
    ("snp-718", "cp"): (5, 1100),
    ("snp-718", "rho"): (5, 1500),
    ("snp-718", "E"): (100, 1367),
    ("snp-718", "nu"): (100, 1367),
    ("snp-84", "k"): (80, 1173),
    ("snp-84", "cp"): (293, 1173),
    ("snp-84", "rho"): (70, 1273),
}


def handbook_si(pair, temperature):
    with localcontext() as ctx:
        ctx.prec = 42
        t = D(temperature)
        lo, hi = HANDBOOK_DOMAINS[pair]
        if not lo <= t <= hi:
            raise ValueError(f"Outside reviewed handbook limits {pair}")
        x = t / 1000
        if pair == ("snp-718", "cp"):
            p = D("0.03356") - D("3.836") * x + 223 * x**2 + D("344.1") * x**3
            return p / (D("0.009237") - D("0.1071") * x + x**2)
        if pair == ("snp-718", "k"):
            return (
                D("6.29") + D("16.05") * x + D("0.1944") * x**2 - D("0.008603") / x**2
            )
        if pair == ("snp-718", "E"):
            return D("1e9") * (
                D("223.8") - D("95.22") * x + D("98.49") * x**2 - D("69.59") * x**3
            )
        if pair == ("snp-718", "nu"):
            return (
                D("0.2236")
                + D("0.5184") * x
                - D("1.286") * x**2
                + D("1.197") * x**3
                - D("0.3448") * x**4
            )
        if pair == ("snp-718", "rho"):
            if t <= 294:
                dl = (
                    -D("0.2477")
                    + D("0.03602") * x
                    + D("3.907") * x**2
                    - D("4.015") * x**3
                )
            else:
                dl = (
                    -D("0.2537")
                    + D("0.5934") * x
                    + D("0.9545") * x**2
                    - D("0.1713") * x**3
                )
            return 8220 / (1 + dl / 100) ** 3
        if pair == ("snp-84", "k"):
            z = t.ln()
            return 6893 - 3466 * z + D("599.5") * z**2 - D("34.18") * z**3
        if pair == ("snp-84", "cp"):
            return D("253.9") + D("656.3") * x - D("890.3") * x**2 + D("429.2") * x**3
        dl = D("0.0002265") * t ** D("1.285") - D("0.3287")
        return 8620 / (1 + dl / 100) ** 3


def handbook_checks():
    """Check the full underlying curves even when an AM series takes priority."""
    count = 0
    for grade in ("IN718", "GRCop-84"):
        for s in _handbook.series(grade):
            pair = s.source.identifier, s.key
            lo, hi = HANDBOOK_DOMAINS[pair]
            if s.temperatures != (lo, hi):
                raise ValueError(f"Changed handbook domain {pair}")
            grid = list(range(lo, hi + 1))
            if pair == ("snp-718", "rho"):
                grid.extend((math.nextafter(294, 0), math.nextafter(294, math.inf)))
            expected = [float(handbook_si(pair, t)) for t in grid]
            actual = (
                _handbook.evaluate(s, np.array(grid, dtype=float))
                * SCALE[SI[s.key]][s.unit]
            )
            if not np.allclose(actual, expected, rtol=5e-14, atol=0):
                raise ValueError(f"Handbook calculation changed {pair}")
            count += len(grid)
    return count


def literature(s, r, factor):
    name = s["source"]["identifier"], s["key"]
    t = _temperature(r["temperature"], r["scale"])
    baseline = float(r["reference_K"]) if r["reference_K"] else None
    if (
        r["material"] != s["source"]["material"]
        or r["origin"] != s["origin"]
        or baseline != s["reference_K"]
        or (t is None) != (s["method"] == "nominal")
    ):
        raise ValueError(f"Profile condition mismatch {name}")
    if s["method"] == "handbook":
        printed = D(r["value_SI"])
        if handbook_si(name, t).quantize(printed) != printed:
            raise ValueError(f"Handbook spot check changed {name}")
        return
    if s["method"] == "polynomial":
        if not s["temperatures"][0] <= t <= s["temperatures"][-1]:
            raise ValueError(f"Out-of-bounds control {name}")
        v = sum(Q(str(c)) * Q(str(t)) ** i for i, c in enumerate(s["coefficients"]))
    else:
        i = 0 if t is None else s["temperatures"].index(t)
        v = Q(str(s["values"][i]))
    if not math.isclose(float(v * factor), float(Q(r["value_SI"])), rel_tol=2e-14):
        raise ValueError(f"Profile control changed {name} at {t} K")


def _decision(candidates, t):
    """Independently rank every eligible source. Do not call the runtime selector."""
    ranked = []
    for i, s in candidates:
        xs = s["temperatures"]
        if not xs:
            numeric = False
        elif (
            len(xs) == 1
            or s["key"] in ("sigma_y", "sigma_uts")
            or (s["key"] == "E" and s["source"]["identifier"] == "lt-han")
        ):
            numeric = t in xs
        else:
            numeric = xs[0] <= t <= xs[-1]
        if numeric or (s["room"] and 293.15 <= t <= 303.15):
            ranked.append((bool(s["proxy"]), not numeric, i, s))
    if not ranked:
        return None
    _, ambient, i, s = min(ranked)
    xs, values = s["temperatures"], s["values"]
    factor = SCALE[SI[s["key"]]][s["unit"]]
    if not xs:
        return i, "nominal", (), float(Q(str(values[0])) * factor)
    if ambient:
        loc = min(range(len(xs)), key=lambda j: abs(xs[j] - 298.15))
        return i, "ambient", (xs[loc],), float(Q(str(values[loc])) * factor)
    if s["origin"] == "equation":
        result = osl.evaluate(s["material_ids"][0], s["key"], t, purpose="reference")
        return i, "equation", (t,), result.value
    if s["method"] == "handbook":
        pair = s["source"]["identifier"], s["key"]
        return i, "handbook", (t,), float(handbook_si(pair, t))
    if s["coefficients"]:
        value = sum(Q(str(c)) * Q(t) ** n for n, c in enumerate(s["coefficients"]))
        return i, "polynomial", (t,), float(value * factor)
    if t in xs:
        return i, "point", (t,), float(Q(str(values[xs.index(t)])) * factor)
    j = next(j for j, x in enumerate(xs) if x > t)
    left, right = xs[j - 1], xs[j]
    weight = (Q(t) - Q(left)) / (Q(right) - Q(left))
    if s["method"] == "secant":
        start = Q(s["reference_K"])
        lower = Q(str(values[j - 1])) / (Q(left) - start)
        upper = Q(str(values[j])) / (Q(right) - start)
        expected = ((1 - weight) * lower + weight * upper) * (Q(t) - start)
        return i, "secant", (left, right), float(expected * factor)
    expected = (1 - weight) * Q(str(values[j - 1])) + weight * Q(str(values[j]))
    return i, "linear", (left, right), float(expected * factor)


def decisions(profile, recipe):
    """Check values, input selection and refusals on both sides of each boundary."""
    tested = refused = 0
    for key in recipe["properties"]:
        candidates = [(i, s) for i, s in enumerate(recipe["series"]) if s["key"] == key]
        anchors = sorted(
            {
                293.15,
                298.15,
                303.15,
                *(t for _, s in candidates for t in s["temperatures"]),
                *(t for _, s in candidates for t in s["breakpoints_K"]),
            }
        )
        probes = {0.0, 5000.0, *anchors}
        probes.update((a + b) / 2 for a, b in itertools.pairwise(anchors))
        for t in anchors:
            probes.update((math.nextafter(t, -math.inf), math.nextafter(t, math.inf)))
        for t in sorted(probes):
            tested += 1
            expected = _decision(candidates, t)
            context = f"{profile.name} / {key} / {t} K"
            try:
                r = profile.estimate(key, t)
            except osl.NoEstimateError as exc:
                if expected is not None:
                    raise ValueError(f"Missing supported estimate {context}") from exc
                refused += 1
                continue
            if expected is None:
                raise ValueError(f"Unsupported estimate was returned {context}")
            i, method, basis, value = expected
            s = recipe["series"][i]
            if (
                (r.series_number, r.method, r.basis_K) != (i + 1, method, basis)
                or (r.units, r.temperature_K) != (SI[key], t)
                or r.source.identifier != s["source"]["identifier"]
                or r.source.condition != s["source"]["condition"]
                or r.reference_K != s["reference_K"]
                or r.proxy != s["proxy"]
                or r.revision != s["revision"]
                or r.purpose != "estimate"
                or not math.isclose(
                    r.value,
                    value,
                    rel_tol=5e-14 if method == "handbook" else 3e-14,
                    abs_tol=5e-18 if key == "eps_th" else 0,
                )
            ):
                raise ValueError(
                    f"Unexpected source, basis or value {context}: {expected} versus {r!r}"
                )
    return tested, refused


def revisions():
    values = {e.name: _build(e).revision for e in ENTRIES}
    return (
        "# Generated by tools/profile_gate.py after reviewing the recipes.\n"
        "REVISIONS = " + json.dumps(values, indent=4).rstrip()[:-2] + ",\n}\n"
    ).encode()


def check():
    if LOCK.read_bytes() != revisions():
        raise ValueError(
            "Estimate profile revisions changed. Review sources before repinning."
        )
    cells = controls()
    checked = set()
    standalone = {}
    conversions = 0
    fit_ids = set()
    db = osl.observations.bundled()
    consumed = set()
    curves = 0
    points = 0
    probes = refusals = 0
    for name in historical.profiles():
        profile = historical.get(name)
        recipe = profile.describe()
        tested, refused = decisions(profile, recipe)
        probes += tested
        refusals += refused
        for series in recipe["series"]:
            curves += 1
            unit = series["output_unit"]
            key = series["key"]
            factor = conversion(series)
            conversions += len(series["values"])
            if not series["row_ids"]:
                if series["method"] == "equation":
                    (mid,) = series["material_ids"]
                    curve = osl.material(mid).curve(key)
                    if (
                        tuple(series["temperatures"])
                        != (curve.valid_T_min, curve.valid_T_max)
                        or tuple(series["breakpoints_K"])
                        != tuple(
                            sorted(
                                t
                                for t in curve.model._boundaries()
                                if curve.valid_T_min < t < curve.valid_T_max
                            )
                        )
                        or curve.units != unit
                        or curve.reference_temperature != series["reference_K"]
                    ):
                        raise ValueError(f"Equation support changed {mid} / {key}")
                    fit_ids.add((mid, key))
                else:
                    identity = series["source"]["identifier"], key
                    if identity not in cells:
                        raise ValueError(f"Uncontrolled profile input {identity}")
                    literature(series, cells[identity], factor)
                    checked.add(identity)
                    content = {k: v for k, v in series.items() if k != "proxy"}
                    if standalone.setdefault(identity, content) != content:
                        raise ValueError(
                            f"Profile source disagrees across recipes {identity}"
                        )
                continue
            for i, group in enumerate(series["row_ids"]):
                kelvin = series["temperatures"][i] if series["temperatures"] else None
                vals = []
                for rid in group:
                    consumed.add(rid)
                    if series["origin"].startswith("reference"):
                        result = osl.point(rid, purpose="reference")
                        if (
                            result.material_id not in series["material_ids"]
                            or result.data_revision != series["revision"]
                            or result.units != unit
                            or result.temperature_K != kelvin
                            or result.property_key != key
                            or osl.material(result.material_id)
                            .curve(key)
                            .metadata["data_origin"]
                            != series["input_basis"][i]
                        ):
                            raise ValueError(f"Inconsistent reference input {rid}")
                        vals.append(result.value)
                    else:
                        row = db.get(rid)
                        expected_key = {"E_dynamic": "E", "nu_dynamic": "nu"}.get(
                            key, key
                        )
                        source_K = row.T_K
                        if (
                            row.original["temperature_unit"] == "degF"
                            and source_K is not None
                        ):
                            reading = row.original["temperature"]
                            if tuple(series["original_temperatures"][i]) != (
                                float(reading),
                                "degF",
                            ):
                                raise ValueError(
                                    f"Observation native temperature mismatch {rid}"
                                )
                            source_K = _temperature(reading, "degF")
                            if not math.isclose(
                                row.T_K, source_K, rel_tol=0, abs_tol=1e-12
                            ):
                                raise ValueError(
                                    f"Observation temperature mismatch {rid}"
                                )
                        if (
                            row.held
                            or row.property != expected_key
                            or row.basis != series["input_basis"][i]
                            or (row.method or "") != series["source"]["test_method"]
                            or row.unit_SI != unit
                            or source_K != kelvin
                            or (kelvin is None and row.temperature_kind != "RT")
                            or row.condition.route != series["source"]["route"]
                            or row.condition.material != series["source"]["material"]
                            or row.source_id != series["source"]["identifier"]
                            or row.revision != series["revision"]
                        ):
                            raise ValueError(f"Inconsistent observation input {rid}")
                        vals.append(row.value_SI)
                actual = float(Q(str(series["values"][i])) * factor)
                if not math.isclose(actual, math.fsum(vals) / len(vals), rel_tol=2e-14):
                    raise ValueError(f"Estimate input changed {name}, {key}, {kelvin}")
                points += 1
            if series["source"]["identifier"] == "lt-tobler":
                expected = (2, 2, 3) if key == "sigma_uts" else (2, 2, 2)
                if (
                    tuple(map(len, series["row_ids"])) != expected
                    or series["method"] != "point"
                ):
                    raise ValueError(f"Wrong forging tests for {name}, {key}")
            elif len(set(map(len, series["row_ids"]))) != 1:
                raise ValueError(f"Panel composition changed {name}, {key}")
    if checked != cells.keys():
        raise ValueError(f"Unused profile controls {cells.keys() - checked}")
    return {
        "status": "passed",
        "checked_table_values_including_reuse": conversions,
        "standalone_controls": len(checked),
        "standalone_source_ids": len({k[0] for k in checked}),
        "standalone_values": sum(len(s["values"]) for s in standalone.values()),
        "linked_equations": len(fit_ids),
        "handbook_fits": len(HANDBOOK_DOMAINS),
        "handbook_checks": handbook_checks(),
        "profiles": len(historical.profiles()),
        "am_profiles": len(historical.profiles(process="AM")),
        "series_uses": curves,
        "replayed_knots": points,
        "distinct_input_rows": len(consumed),
        "lookup_probes": probes,
        "expected_refusals": refusals,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="Rebuild revision pins after reviewing the changes",
    )
    args = parser.parse_args()
    if args.write:
        LOCK.write_bytes(revisions())
        print("Updated profile pins. Run the gate again to verify them.")
        return
    print(json.dumps(check(), indent=2))


if __name__ == "__main__":
    main()
