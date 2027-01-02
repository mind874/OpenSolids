"""Per-temperature traces must agree with the scalar selection policy."""

from __future__ import annotations

import json
import math
from dataclasses import replace

import numpy as np
import pytest

import opensolids as osl
from opensolids import _profiles as historical
from opensolids.units import UREG


def test_historical_copper_gap_never_joins_two_studies():
    copper = historical.get("GRCop-42 AM")
    temperatures = [298.15, 250, 200, 250, 200, 298.15]
    with pytest.raises(osl.NoEstimateError, match="250"):
        copper.sweep("k", temperatures)
    results = copper.sweep("k", temperatures, missing="none")
    assert results[1] is results[3] is None
    assert results[2] == results[4] == copper.estimate("k", 200)
    assert results[0] == results[5] == copper.estimate("k", 298.15)
    assert len(results[2].records()) == 1
    assert len(results[0].records()) == 7
    assert results[0].source != results[2].source
    assert copper.sweep(
        "k", temperatures, source=results[2].source.identifier, missing="none"
    ) == (None, None, results[2], None, results[4], None)
    json.dumps([x.as_dict() if x else None for x in results], allow_nan=False)


def test_historical_trace_arrays_preserve_room_proxy_and_different_fit_methods():
    temperatures = UREG.Quantity([20, 25, 50, 55, 1050], "degC")
    metal = historical.get("IN718 AM")
    traces = metal.sweep("k", temperatures, units="W/(cm*K)")
    assert [v.method for v in traces] == [
        "ambient",
        "point",
        "point",
        "linear",
        "handbook",
    ]
    assert [bool(v.proxy) for v in traces] == [False] * 4 + [True]
    for t, trace in zip(temperatures, traces, strict=True):
        assert trace == metal.estimate("k", t, units="W/(cm*K)")
    assert traces[1].value == pytest.approx(0.103)
    assert traces[2].value == pytest.approx(traces[3].input_values[0] / 100)


def test_sweep_rejects_an_adjacent_off_grid_strength_even_if_kelvin_rounds_equal():
    metal = osl.get("ref:alsi10mg-lpbf-sr-0deg")
    grid = UREG.Quantity(
        [math.nextafter(125, 0), 125, math.nextafter(125, 126)], "degC"
    )
    lo, t, hi = metal.sweep("sigma_y", grid, missing="none", units="MPa")
    assert t == metal.estimate("sigma_y", 398.15, units="MPa")
    assert t.method == "point" and lo is hi is None
    with pytest.raises(osl.NoEstimateError):
        metal.sweep("sigma_y", grid)


@pytest.mark.parametrize(
    "bad", [[], 100, [[100]], [-1], [math.nan], [np.inf], [True], ["100"]]
)
def test_invalid_input_is_not_a_gap(bad):
    with pytest.raises((TypeError, ValueError)):
        osl.get("ref:grcop-42-lpbf-ht-k").sweep("k", bad, missing="none")


def test_explicit_missing_policy_does_not_hide_other_errors():
    copper = osl.get("ref:grcop-42-lpbf-ht-k")
    assert copper.sweep("k", [0, 250], missing="none") == (None, None)
    with pytest.raises(ValueError, match="conversion"):
        copper.sweep("k", [250], units="Pa", missing="none")
    with pytest.raises(osl.NoEstimateError, match="bogus"):
        copper.sweep("k", [250], source="bogus", missing="none")
    assert osl.get("ref:in718-lpbf-as-deposited").sweep(
        "diffusivity", [250], missing="none"
    ) == (None,)
    with pytest.raises(osl.NoEstimateError, match="no diffusivity"):
        osl.get("obs:lt-cucrzr-lpbf-da").sweep("diffusivity", [250], missing="none")
    with pytest.raises(ValueError, match="Unknown property"):
        copper.sweep("bogus", [250], missing="none")
    with pytest.raises(ValueError, match="missing"):
        copper.sweep("k", [250], missing="interpolate")


@pytest.mark.parametrize("name", osl.profiles())
def test_every_recipe_sweep_matches_its_scalar_traces(name):
    profile = osl.get(name)
    for key in profile.available_properties():
        temperatures = {5.0, 77.0, 293.15, 298.15, 303.15, 500.0, 2000.0}
        for s in profile.describe()["series"]:
            if s["key"] == key:
                temperatures.update(s["temperatures"])
                temperatures.update(s["breakpoints_K"])
        requested = np.asarray(sorted(temperatures))[::-1]
        batch = profile.sweep(key, requested, missing="none")
        assert isinstance(batch, tuple)
        for t, row in zip(requested, batch, strict=True):
            try:
                expected = profile.estimate(key, t)
            except osl.NoEstimateError:
                assert row is None
            else:
                assert row is not None
                assert row.value == pytest.approx(expected.value, rel=5e-14, abs=0)
                assert replace(row, value=expected.value) == expected
