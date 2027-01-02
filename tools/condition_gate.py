"""Pin condition identities and replay numerical support, provenance and serialization offline."""

from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import warnings
from collections import Counter
from pathlib import Path

import numpy as np

import opensolids as osl
from opensolids._conditions._catalog import build, catalog, revision
from opensolids._conditions._coverage import domain
from opensolids._conditions._identity import Condition
from opensolids._profiles._series import UNITS
from opensolids.registry import bundled_registry
from opensolids.units import conversion_factor

ROOT = Path(__file__).resolve().parents[1]
PIN = ROOT / "src/opensolids/_conditions/_pin.py"


def pin():
    data = build(bundled_registry())
    return (
        '"""Condition catalog digest. Rebuild only after source review with tools/condition_gate.py."""\n\n'
        f'CATALOG_SHA256 = "{revision(data)}"\n'
    )


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def probes(rows):
    anchors = sorted({t for d in rows for t in (*d.temperatures, *d.breakpoints_K)})
    samples = set(anchors)
    for a, b in itertools.pairwise(anchors):
        samples.add((a + b) / 2)
    for t in anchors:
        samples.update((math.nextafter(t, -math.inf), math.nextafter(t, math.inf)))
    return sorted(samples)


def _check_curve(m, key, counts):
    rows = [d for d in m.datasets if key in d.selection_keys and d.temperatures]
    support = domain(rows)
    inside = lambda x: any(lo <= x <= hi for lo, hi in support)
    ts = probes(rows)
    f = m.curve(key)
    hits = [t for t in ts if inside(t)]
    seq = m.sweep(key, ts, missing="none")
    check = m.check_coverage((ts[0], ts[-1]), [key])["properties"][key]
    require(
        not check["source_transitions"] and check["compatible"],
        (m.id, key, "incompatible"),
    )
    require(
        check["intervals_K"] == [list(x) for x in support if x[0] != x[1]]
        and check["points_K"] == [a for a, b in support if a == b],
        (m.id, key, "coverage"),
    )
    for t, r in zip(ts, seq, strict=True):
        if r is not None:
            require(
                inside(t)
                and r.condition_id == m.id
                and r.property_key == key
                and r.dataset_hash in f.dataset_hashes,
                (m.id, key, t, "ownership"),
            )
            require(
                math.isclose(f(t), r.value, rel_tol=5e-12, abs_tol=1e-18),
                (m.id, key, t, "scalar"),
            )
            counts["accepted"] += 1
        else:
            require(not inside(t), (m.id, key, t, "omitted"))
            try:
                f(t)
            except osl.NoEstimateError:
                counts["refused"] += 1
            else:
                raise ValueError((m.id, key, t, "outside support"))
    np.testing.assert_allclose(
        f(hits), [v.value for v in seq if v], rtol=5e-12, atol=1e-18
    )
    for d in rows:
        if not d.values:
            counts["fits"] += 1
            continue
        scale = conversion_factor(d.unit, UNITS[key])
        for x, y in zip(d.temperatures, d.values, strict=True):
            reading = m.estimate(key, x)
            require(
                math.isclose(reading.value, y * scale, rel_tol=4e-14),
                (m.id, key, x, "knot"),
            )
            counts["knots"] += 1
            if d.row_ids:
                records = reading.records()
                require(bool(records), (m.id, key, x, "row access"))
                for record in records:
                    if d.material_ids:
                        require(
                            record.material_id in m.identity.references,
                            (m.id, key, x, "reference"),
                        )
                    else:
                        require(
                            record.condition_id in m.identity.observations
                            and not record.held,
                            (m.id, key, x, "observation"),
                        )
                counts["sources_replayed"] += len(records)


# Review rules for the present catalog and its SI conventions. These checks
# can flag an unusual future dataset for review. They never repair the data.
_FRACTIONS = {
    "porosity",
    "relative_density",
    "reduction_of_area",
    "joint_reduction_of_area",
    "emissivity",
    "emissivity_ir",
    "sigma_y_loss",
    "sigma_uts_loss",
}
_NONNEGATIVE = {"elongation", "uniform_elongation", "joint_elongation", "roughness_Ra"}
_SIGNED = {
    "eps_th",
    "alpha",
    "alpha_mean",
    "alpha_model",
    "enthalpy",
    "C13_dynamic",
    "rockwell_b",
    "rockwell_c",
}
_NU = {"nu", "nu_dynamic", "nu_unspecified"}
_PAIRS = (
    ("sigma_y", "sigma_uts"),
    ("joint_yield_02", "joint_uts"),
    ("uniform_elongation", "elongation"),
)
_TRANSPORT = {"k", "diffusivity", "rho", "cp"}


def _screen(m, counts, transport):
    """Check SI samples within one condition. Never compare across an identity boundary."""
    samples = {}
    for d in m.datasets:
        key = d.key
        if d.method == "nominal":
            grid = [None]
            values = np.array([m.nominal(key)["value"]])
        else:
            grid = d.temperatures
            if d.method != "point":
                grid = np.union1d(grid, np.linspace(grid[0], grid[-1], 401))
            values = m.value(key, np.asarray(grid))
        ok = np.isfinite(values)
        if key in _FRACTIONS:
            ok &= (values >= 0) & (values <= 1)
        elif key in _NONNEGATIVE:
            ok &= values >= 0
        elif key in _NU:
            # A review flag for the current single-ratio reports. Not a
            # general restriction on directional anisotropic Poisson ratios.
            ok &= (values > -1) & (values < 0.5)
        elif key not in _SIGNED:
            ok &= values > 0
        if not ok.all():
            i = np.flatnonzero(~ok)[0]
            raise ValueError((m.id, key, grid[i], values[i], "review physical range"))
        counts["screened_values"] += len(values)
        for t, v in zip(grid, values, strict=True):
            samples.setdefault(t, {})[key] = float(v)

    errors = []
    for t, row in samples.items():
        for low, high in _PAIRS:
            if low in row and high in row:
                require(row[low] <= row[high], (m.id, t, low, high, "review ordering"))
                counts[f"{low}_comparisons"] += 1
        if _TRANSPORT <= row.keys():
            # A diagnostic only. Rounding, separate fits, specimen scatter
            # and interpolation all affect this identity.
            calculated = row["diffusivity"] * row["rho"] * row["cp"]
            errors.append(abs(calculated / row["k"] - 1))
    if errors:
        transport[m.id] = {
            "samples": len(errors),
            "max_abs_relative_difference": float(format(max(errors), ".7g")),
        }


def check():
    counts = Counter()
    transport = {}
    index = catalog()
    require(PIN.read_text(encoding="utf-8") == pin(), "Catalog fingerprint mismatch")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", osl.EstimateWarning)
        for key, e in index.items():
            m = osl.get(key)
            c = e.identity
            require(
                m.id == key and Condition.from_dict(c.as_dict()) == c,
                (key, "roundtrip"),
            )
            require(
                m.datasets == osl.get(key, mode="engineering").datasets,
                (key, "different modes"),
            )
            data = json.loads(json.dumps(m.snapshot(), allow_nan=False))
            require(osl.restore(data) == m, (key, "snapshot"))
            counts["snapshots"] += 1
            for model in data.get("published_models", ()):
                restored = osl.mechanics.restore_model(m, model)
                require(restored.snapshot() == model, (key, "published law"))
                counts["published_models"] += 1
            for d in m.datasets:
                require(
                    d.owner == key
                    and not d.proxy
                    and d.rights
                    and re.fullmatch("[0-9a-f]{64}", d.source_sha256)
                    and d.source_hash_basis.strip()
                    and d.source.locator
                    and d.source.url,
                    (key, d.key, "provenance"),
                )
                if d.method == "nominal":
                    nominal = m.nominal(d.key)
                    require(nominal["temperature_K"] is None, (key, "nominal"))
                    counts["nominals"] += 1
            for prop in c.properties:
                _check_curve(m, prop, counts)
            _screen(m, counts, transport)
            counts["numeric_conditions"] += int(bool(c.properties))
    return {
        "status": "passed",
        "sha256": revision(index),
        **dict(counts),
        "transport_consistency": transport,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="Repin a reviewed inventory change"
    )
    args = parser.parse_args()
    if args.write:
        PIN.write_text(pin(), encoding="utf-8")
        return
    print(json.dumps(check(), indent=2))


if __name__ == "__main__":
    main()
