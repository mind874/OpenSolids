"""Check the imported OpenSolids against the frozen TRC transcription, offline.

Invoke in a candidate environment. This script never adds the checkout to sys.path.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from decimal import Context, Decimal, localcontext
from functools import partial
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

import numpy as np

import opensolids as osl

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "research/checks"
FIXTURES = ROOT / "tests/fixtures/verification"
FITS_PIN = "aa3147a05f9ca8059988b7ae88086d9446a28f9ff342408698074a4adac9f0e3"
POINTS_PIN = "1024d7eae0a0b1a6bb68f31082ae24db4d551867893fc91f18297480e24852c8"
CANONICAL = {
    "aluminum-6061-t6": "al-6061-t6",
    "stainless-steel-304": "ss304",
    "stainless-steel-316": "ss316",
    "inconel-718": "in718-nist",
    "oxygen-free-copper": "ofhc",
    **{f"oxygen-free-copper-rrr{n}": f"ofhc-rrr{n}" for n in (50, 100, 150, 300, 500)},
}
UNITS = {"k": "W/(m*K)", "cp": "J/(kg*K)", "E": "Pa", "alpha": "1/K", "eps_th": "1"}
SCALE = {
    "W/(m*K)": 1,
    "J/(kg*K)": 1,
    "GPa": 10**9,
    "1e-5": Decimal("1e-5"),
    "ppm/K": Decimal("1e-6"),
}
PRECISION = 40
POINTS = 4097
RTOL = 1e-9
STRAIN_ATOL = 1e-15
STRAIN_FLOOR = 1e-6


class GateError(ValueError):
    """A release control failed."""


def _require(condition, message):
    if not condition:
        raise GateError(message)


def _read(name, digest):
    # Never mask a missing or changed control inside an existing research tree.
    path = CHECKS / name if CHECKS.exists() else FIXTURES / Path(name).name
    data = path.read_bytes().replace(b"\r\n", b"\n")
    _require(sha256(data).hexdigest() == digest, f"Changed control file: {path}")
    return data.decode("utf-8")


def _controls():
    reference = json.loads(_read("nist_reference.json", FITS_PIN))
    fits = reference["fits"]
    csv_text = _read("results/nist_checkpoints.csv", POINTS_PIN)
    columns = defaultdict(list)
    pages = defaultdict(list)
    for fit in fits:
        columns[fit["id"], fit["property"]].append(fit)
        pages[fit["url"]].append(_source_column(fit))
    names = {f"nist-cryo:{slug}": slug for slug in CANONICAL}
    names.update({name: slug for slug, name in CANONICAL.items()})
    points = defaultdict(list)
    for row in csv.DictReader(csv_text.splitlines()):
        # The historical actual_SI and abs_diff_SI describe a different release.
        key = names[row["material_id"]], row["property"]
        points[key].append(row)
    _require(
        columns.keys() == points.keys() and len(columns) == 21 and len(fits) == 24,
        "Incomplete fit or checkpoint coverage",
    )
    hashes = {
        url: sha256(
            json.dumps(page, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        for url, page in pages.items()
    }
    return columns, points, hashes, "nist-trc-cryogenics-" + reference["accessed"]


def _source_column(fit):
    column = {k: v for k, v in fit.items() if k not in ("id", "url", "segment")}
    if "-rrr" in fit["id"]:
        column["rrr"] = int(fit["id"].split("-rrr")[-1])
    return column


def _domain(fit):
    limits = [fit["equation_K"]]
    if fit["data_K"] is not None:
        limits.append(fit["data_K"])
    return max(v[0] for v in limits), min(v[1] for v in limits)


def _oracle(fit):
    """Compute authored quantities in decimal native units, then convert to SI.

    Use direct powers instead of the package's binary64 Horner implementation.
    """
    coeffs = tuple(map(Decimal, fit["coefficients"]))
    scale = SCALE[fit["unit"]]
    formula = fit["formula"]
    ln10 = Decimal(10).ln()

    def value(point):
        t = Decimal.from_float(float(point))
        if formula == "sqrt_rational_log10":
            a, b, c, d, e, f, g, h, i = coeffs
            z = t.sqrt()
            y = (a + c * z + e * t + g * t * z + i * t * t) / (
                1 + b * z + d * t + f * t * z + h * t * t
            )
            return float((y * ln10).exp() * scale)
        if formula == "plateau_polynomial" and t < fit["below_K"]:
            return float(Decimal(fit["constant"]) * scale)
        log = formula == "log10_polynomial"
        x = t.log10() if log else t
        y = sum(c * x**j for j, c in enumerate(coeffs))
        return float(((y * ln10).exp() if log else y) * scale)

    _require(
        formula
        in {
            "sqrt_rational_log10",
            "polynomial",
            "log10_polynomial",
            "plateau_polynomial",
        },
        f"Unknown source formula {formula}",
    )
    return value


def _neighbors(t):
    return math.nextafter(t, -math.inf), float(t), math.nextafter(t, math.inf)


def _zero_bracket(oracle, lo, hi):
    """Stress cancellation at the strain sign change down to adjacent binary64 inputs."""
    _require(oracle(lo) < 0 < oracle(hi), "Strain zero not bracketed")
    while math.nextafter(lo, hi) < hi:
        mid = (lo + hi) / 2
        if oracle(mid) < 0:
            lo = mid
        else:
            hi = mid
    return _neighbors(lo) + _neighbors(hi)


def _samples(fits, points):
    """Each printed column owns its lower bound. Plateaus get their own grids."""
    fits = sorted(fits, key=_domain)
    lo, hi = _domain(fits[0])[0], _domain(fits[-1])[1]
    landmarks = set()
    grids = []
    evaluators = []
    for index, fit in enumerate(fits):
        lower, upper = _domain(fit)
        if index:
            _require(
                _domain(fits[index - 1])[1] == lower, "Gap or overlap at printed branch"
            )
        for point in (*fit["equation_K"], *(fit["data_K"] or [])):
            landmarks.update(_neighbors(point))
        splits = [lower, upper]
        oracle = _oracle(fit)
        if "below_K" in fit:
            splits.insert(1, fit["below_K"])
            landmarks.update(_neighbors(fit["below_K"]))
            landmarks.update(_neighbors(fit["reference_K"]))
            landmarks.update(_zero_bracket(oracle, lower, upper))
        for a, b in pairwise(splits):
            last = b if b == hi else math.nextafter(b, a)
            grids.extend((np.linspace(a, last, POINTS), np.geomspace(a, last, POINTS)))
        evaluators.append((lower, oracle))

    def reference(t):
        # High column takes equality. The plateaus use the explicit '<' above.
        return next(fn(t) for lower, fn in reversed(evaluators) if t >= lower)

    historic = [float(r["T_K"]) for r in points]
    landmarks.update(historic)
    valid = sorted(t for t in landmarks if lo <= t <= hi)
    rejected = sorted(landmarks.difference(valid))
    temps = np.unique(np.concatenate([*grids, valid]))
    _require(temps[0] == lo and temps[-1] == hi, "Invalid control grid")
    expected = np.fromiter((reference(t) for t in temps), dtype=float, count=len(temps))
    _require(np.isfinite(expected).all(), "Nonfinite TRC reference")
    for row, t in zip(points, historic, strict=True):
        if lo <= t <= hi:
            ref = float(row["expected_SI"])
            # Check the historical oracle itself, independently of the library.
            atol = 1e-17 if row["property"] == "eps_th" else 0.0
            _require(
                math.isclose(ref, reference(t), rel_tol=1e-13, abs_tol=atol),
                f"Oracle disagrees with {row['material_id']}.{row['property']} at {t} K",
            )
    return temps, expected, valid, rejected, len(grids) // 2


def _peak(errors, temps, values, expected):
    index = int(np.argmax(errors))
    return {
        "error": float(errors[index]),
        "T_K": float(temps[index]),
        "actual_SI": float(values[index]),
        "expected_SI": float(expected[index]),
    }


def _errors(key, temps, values, expected, label):
    _require(
        values.shape == expected.shape and np.isfinite(values).all(),
        f"{label}: malformed or nonfinite result",
    )
    absolute = np.abs(values - expected)
    magnitude = np.abs(expected)
    strain = key == "eps_th"
    limit = STRAIN_ATOL if strain else RTOL * magnitude
    if np.any(absolute > limit):
        i = int(np.argmax(absolute / limit))
        raise GateError(
            f"{label} at {temps[i]!r} K: got {values[i]!r}, expected {expected[i]!r} {UNITS[key]}"
        )
    if not strain:
        _require(
            np.all(magnitude > 0), f"{label}: nonpositive magnitude in relative check"
        )
    meaningful = magnitude >= STRAIN_FLOOR if strain else magnitude > 0
    relative = absolute[meaningful] / magnitude[meaningful]
    return {
        "absolute": _peak(absolute, temps, values, expected),
        "relative": _peak(
            relative, temps[meaningful], values[meaningful], expected[meaningful]
        )
        if relative.size
        else None,
        "near_zero_count": int((~meaningful).sum()),
        "max_abs_near_zero": float(np.max(absolute[~meaningful], initial=0.0)),
    }


def _expect_rejection(call, label):
    try:
        call()
    except ValueError:
        return
    raise GateError(f"{label}: outside-domain input accepted")


def _evaluate(identifier, key, fits, samples, digest, edition):
    temps, expected, valid, rejected, _ = samples
    label = f"{identifier}.{key}"
    slug = fits[0]["id"]
    sid = "nist-cryo-src:" + slug
    unit = UNITS[key]
    reference = fits[0].get("reference_K")
    material = osl.material(identifier)
    curve = material.curve(key)
    meta = osl.describe(identifier)["properties"][key]["metadata"]
    columns = [_source_column(fit) for fit in fits]
    rrr = columns[0].get("rrr")
    formula = fits[0]["formula"]
    if len(fits) > 1 or formula == "plateau_polynomial":
        formula = "piecewise"
    elif formula == "log10_polynomial":
        formula = "log_polynomial"
    source = curve.source_ref.metadata
    _require(
        meta["source_fits"] == columns
        and meta["source_material_id"] == "nist-cryo:" + slug
        and meta["source_provider"] == "nist-cryo"
        and meta["data_origin"] == "published_fit"
        and source["edition"] == edition
        and source["sha256"] == digest
        and source["temperature_unit"] == "K"
        and source["original_units"][key] == fits[0]["unit"]
        and meta.get("rrr_value") == source.get("rrr_value") == rrr
        and (formula != "piecewise" or meta["boundary_owner"] == "upper"),
        f"{label}: source columns, edition or metadata changed",
    )
    _require(
        material.id == identifier
        and curve.model_type == formula
        and curve.units == unit
        and curve.valid_T_min == curve.recommended_T_min == temps[0]
        and curve.valid_T_max == curve.recommended_T_max == temps[-1]
        and curve.extrapolation_T_min is curve.extrapolation_T_max is None
        and curve.reference_temperature == reference
        and curve.source_ref.source_id == sid
        and curve.source_ref.url_or_citation_id == fits[0]["url"],
        f"{label}: identity, domain, units, reference or attribution changed",
    )
    result = osl.evaluate(identifier, key, temps, purpose="reference")
    _require(
        result.purpose == "reference"
        and result.material_id == result.query == identifier
        and result.model_type == formula
        and result.property_key == key
        and result.units == unit
        and result.reference_temperature_K == reference
        and result.policy == "raise"
        and not np.any(result.clamped)
        and not np.any(result.extrapolated)
        and np.array_equal(result.evaluated_temperature_K, temps)
        and np.array_equal(result.temperature_K, temps)
        and [s.source_id for s in result.sources] == [sid]
        and result.sources[0].metadata["sha256"] == digest,
        f"{label}: evaluation trace mismatch",
    )
    values = np.asarray(result.value)
    method = getattr(material, key)
    trace = partial(osl.evaluate, identifier, key, purpose="reference")
    _require(np.array_equal(values, method(temps)), f"{label}: direct method mismatch")
    # Scalar and vectorized log10 can round differently across NumPy builds.
    # Test both against the same independent values with identical tolerances.
    scalars = [method(t) for t in valid]
    _require(
        np.array_equal(scalars, [trace(t).value for t in valid]),
        f"{label}: scalar trace mismatch",
    )
    all_values = np.concatenate((values, scalars))
    report = _errors(
        key,
        np.concatenate((temps, valid)),
        all_values,
        np.concatenate((expected, expected[np.searchsorted(temps, valid)])),
        label,
    )
    for t in rejected:
        for policy in (None, "extrapolate"):
            options = {} if policy is None else {"policy": policy}
            for evaluate in (method, trace):
                _expect_rejection(
                    partial(evaluate, t, **options), f"{label} at {t} K ({policy})"
                )
                _expect_rejection(
                    partial(evaluate, [temps[0], t], **options),
                    f"{label} mixed vector at {t} K ({policy})",
                )
    return all_values, report


def _check():
    columns, checkpoints, hashes, edition = _controls()
    identities = set(CANONICAL.values()) | {"nist-cryo:" + slug for slug in CANONICAL}
    coverage = {
        row.id: set(row.property_coverage)
        for row in osl.search(include_provider_records=True)
        if row.id.startswith("nist-cryo:") or row.id in identities
    }
    _require(coverage.keys() == identities, "Unexpected NIST catalog identities")
    for slug, name in CANONICAL.items():
        keys = {key for material, key in columns if material == slug}
        _require(
            coverage["nist-cryo:" + slug] == coverage[name] == keys,
            f"{name}: catalog property coverage differs from the checked source",
        )
    details = []
    rejected = []
    for (slug, key), fits in columns.items():
        samples = _samples(fits, checkpoints[slug, key])
        temps, _, landmarks, bad, branches = samples
        provider = "nist-cryo:" + slug
        canonical = CANONICAL[slug]
        digest = hashes[fits[0]["url"]]
        values, report = _evaluate(provider, key, fits, samples, digest, edition)
        other, _ = _evaluate(canonical, key, fits, samples, digest, edition)
        _require(
            np.array_equal(values, other),
            f"{provider} and {canonical} differ for {key}",
        )
        rejected.extend(
            [r["material_id"], key, float(r["T_K"])]
            for r in checkpoints[slug, key]
            if float(r["T_K"]) in bad
        )
        details.append(
            {
                "provider": provider,
                "canonical": canonical,
                "property": key,
                "unit": UNITS[key],
                "columns": len(fits),
                "branches": branches,
                "samples": len(temps),
                "scalar_checks": len(landmarks),
                "rejected_inputs": len(bad),
                **report,
            }
        )
    count = sum(map(len, checkpoints.values()))
    _require(count == 287 and len(rejected) == 9, "Checkpoint scope changed")
    return {
        "status": "passed",
        "opensolids": osl.__version__,
        "module": str(osl.__file__),
        "edition": edition,
        "controls": str(CHECKS if CHECKS.exists() else FIXTURES),
        "digits": PRECISION,
        "grid_size": POINTS,
        "relative_tolerance": RTOL,
        "strain_absolute_tolerance": STRAIN_ATOL,
        "strain_relative_floor": STRAIN_FLOOR,
        "lookups": 2 * len(CANONICAL),
        "curves": len(details),
        "columns": sum(d["columns"] for d in details),
        "branches": sum(d["branches"] for d in details),
        "samples_per_lookup_path": sum(d["samples"] for d in details),
        "scalar_checks_per_lookup_path": sum(d["scalar_checks"] for d in details),
        "rejected_temperatures_per_lookup_path": sum(
            d["rejected_inputs"] for d in details
        ),
        "checkpoints": count,
        "checkpoints_accepted": count - len(rejected),
        "checkpoints_rejected": rejected,
        "results": details,
    }


def check():
    """Independent SI checks. An exception always denotes a failed gate."""
    with localcontext(Context(prec=PRECISION)):
        return _check()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json", action="store_true", help="Emit a machine-readable per-curve report"
    )
    args = parser.parse_args(argv)
    try:
        report = check()
    except (ValueError, KeyError, ArithmeticError, OSError) as error:
        print(f"NIST gate failed: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, allow_nan=False, indent=2))
    else:
        print(f"PASS OpenSolids {report['opensolids']} at {report['module']}")
        print(
            f"{report['columns']} source columns, {report['branches']} branches, "
            f"{report['samples_per_lookup_path']:,} grid and landmark values, "
            f"{report['scalar_checks_per_lookup_path']} scalar rechecks, "
            f"{report['rejected_temperatures_per_lookup_path']} excluded inputs per path (provider and canonical)"
        )
        print(
            f"Historical checkpoints: {report['checkpoints_accepted']} accepted, "
            f"{len(report['checkpoints_rejected'])} correctly rejected"
        )
        print(
            f"Limits: relative {RTOL:g}, strain absolute {STRAIN_ATOL:g}. "
            f"Strain relative errors omitted below {STRAIN_FLOOR:g} in magnitude."
        )
        print(
            "Canonical ID and property    max abs SI at K                 max relative at K"
        )
        for d in report["results"]:
            a, r = d["absolute"], d["relative"]
            print(
                f"{d['canonical'] + '.' + d['property']:<29}"
                f"{a['error']:.3g} {d['unit']} at {a['T_K']:.8g}".ljust(62)
                + f"{r['error']:.3g} at {r['T_K']:.8g}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
