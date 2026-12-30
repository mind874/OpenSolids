"""Regression against the independent, high-precision TRC checks."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from opensolids.curve import curve_from_record
from opensolids.validation import source_from_record, validate_material_record

PACK = Path("packages/opensolids_data_nist_cryo/src/opensolids_data_nist_cryo")
GOLDEN = Path("research/checks/results")
if not GOLDEN.parent.exists():
    GOLDEN = Path("tests/fixtures/verification")


@pytest.fixture(scope="module")
def curves():
    sources = {}
    for path in (PACK / "sources").glob("*.json"):
        source = source_from_record(json.loads(path.read_bytes()))
        sources[source.source_id] = source
    result = {}
    for path in (PACK / "materials").glob("*.json"):
        material = json.loads(path.read_bytes())
        validate_material_record(material, source_lookup=sources)
        for key, spec in material["properties"].items():
            result[material["id"], key] = curve_from_record(key, spec, sources)
    assert len(sources) == 10 and len(result) == 21
    return result


def test_nist_rebuild_is_reproducible():
    subprocess.run([sys.executable, "-B", "tools/nist_rebuild.py"], check=True)


def test_all_trc_checkpoints(curves):
    checked = set()
    # The research screen also contains two non-provider stitched records.
    # Only the provider IDs and independent expected values are applicable.
    with (GOLDEN / "nist_checkpoints.csv").open() as f:
        for row in csv.DictReader(f):
            key = row["material_id"], row["property"]
            if not key[0].startswith("nist-cryo:"):
                continue
            curve = curves[key]
            t = float(row["T_K"])
            expected = float(row["expected_SI"])
            checked.add(key)
            if curve.valid_T_min <= t <= curve.valid_T_max:
                assert curve(t) == pytest.approx(expected, rel=3e-10, abs=3e-17), (
                    key,
                    t,
                )
            else:
                with pytest.raises(ValueError):
                    curve(t)
    assert checked == curves.keys()


def test_adjacent_floats_and_join_ownership(curves):
    checked = set()
    with (GOLDEN / "nist_boundaries.csv").open() as f:
        for row in csv.DictReader(f):
            key = row["material_id"], row["property"]
            checked.add(key)
            t = float(row["T_K"])
            below, above = (
                float(row["below_limit_SI"]),
                float(row["upper_at_boundary_SI"]),
            )
            inputs = [np.nextafter(t, 0.0), t, np.nextafter(t, np.inf)]
            result = curves[key](inputs)
            np.testing.assert_allclose(
                result, [below, above, above], rtol=3e-10, atol=2e-17
            )
            assert np.array_equal(result, [curves[key](point) for point in inputs])
    assert len(checked) == 7
    assert checked == {k for k, c in curves.items() if c.model_type == "piecewise"}


def test_complete_transcription_and_domain_contract(curves):
    for curve in curves.values():
        fits = curve.metadata["source_fits"]
        assert curve.source_ref.metadata["edition"] == "nist-trc-cryogenics-2026-12-29"
        assert all(fit["fit_error_pct"] and fit["unit"] for fit in fits)
        intervals = []
        for fit in fits:
            lo, hi = fit["equation_K"]
            if fit["data_K"] is not None:
                lo = max(lo, fit["data_K"][0])
                hi = min(hi, fit["data_K"][1])
            intervals.append((lo, hi))
        if len(intervals) == 2:
            assert intervals[0][1] == intervals[1][0]
        lo, hi = intervals[0][0], intervals[-1][1]
        assert lo == curve.valid_T_min == curve.recommended_T_min
        assert hi == curve.valid_T_max == curve.recommended_T_max
        assert np.isfinite(curve([lo, hi])).all()
        for outside in (np.nextafter(float(lo), 0.0), np.nextafter(float(hi), np.inf)):
            for policy in (None, "extrapolate"):
                with pytest.raises(ValueError):
                    curve([lo, outside], policy=policy)
    assert sum(len(c.metadata["source_fits"]) for c in curves.values()) == 24


def test_strain_preserves_source_reference_and_residual(curves):
    for (_, key), curve in curves.items():
        if key != "eps_th":
            continue
        assert curve.reference_temperature == 293.0
        assert 1e-8 < abs(curve(293.0)) < 2e-6
        assert curve(293.0, T_ref=293.0) == curve(293.0)
        assert curve(293.15, T_ref=293.15) == 0.0


def test_ofhc_edition_and_rrr_separation(curves):
    base = "nist-cryo:oxygen-free-copper"
    assert (base, "k") not in curves
    copper = curves[base, "cp"]
    assert copper.metadata["source_fits"][0]["coefficients"][3] == "-18.996"
    assert copper(300.0) == pytest.approx(389.402, abs=5e-4)
    assert curves[base, "alpha"].units == "1/K"
    for rrr in (50, 100, 150, 300, 500):
        curve = curves[f"{base}-rrr{rrr}", "k"]
        assert curve.model_type == "sqrt_rational_log10"
        assert (
            curve.metadata["rrr_value"] == curve.source_ref.metadata["rrr_value"] == rrr
        )
        x = np.linspace(4, 300, 4097)
        a, b, c, d, e, f, g, h, i = map(
            float, curve.metadata["source_fits"][0]["coefficients"]
        )
        top = a + c * x**0.5 + e * x + g * x**1.5 + i * x**2
        bottom = 1 + b * x**0.5 + d * x + f * x**1.5 + h * x**2
        np.testing.assert_allclose(curve(x), 10 ** (top / bottom), rtol=2e-12)


def test_no_individual_copper_grade_or_316l_claim():
    for path in (PACK / "materials").glob("*.json"):
        material = json.loads(path.read_bytes())
        fields = [material["name"], material["id"], *material["aliases"]]
        for token in ("c101", "c102", "c110", "316l", "t6511", "n107718"):
            assert all(token not in field.lower() for field in fields)
