"""An offset or prefix must never move a request across a source boundary."""

from __future__ import annotations

import math
from fractions import Fraction

import pytest

import opensolids as osl
from opensolids import _profiles as historical
from opensolids.units import UREG

# Magnitude = absolute Kelvin * scale + offset. Keep all three exact until
# the input float is made, independently of Pint and the runtime converter.
SCALES = {
    "K": (1, 0),
    "degC": (1, Fraction("-273.15")),
    "degF": (Fraction(9, 5), Fraction("-459.67")),
    "degR": (Fraction(9, 5), 0),
    "mK": (1000, 0),
}


def _coordinates(series):
    # Ambient boundaries were retired. Test them only where the record actually uses them.
    knots = {293.15, 303.15} if any(s["room"] for s in series) else set()
    originals = {}
    for s in series:
        knots.update(s["temperatures"])
        knots.update(s["breakpoints_K"])
        if s["original_temperatures"]:
            for k, (x, unit) in zip(
                s["temperatures"], s["original_temperatures"], strict=True
            ):
                # E.g. a 75 °F measurement has a repeating Kelvin coordinate.
                factor, offset = SCALES[unit]
                exact = (Fraction(str(x)) - offset) / factor
                assert float(exact) == k
                assert originals.setdefault(k, exact) == exact
    for k in sorted(knots):
        yield k, originals.get(k, Fraction(str(k)))


def _neighbor(x, side):
    return math.nextafter(x, side * math.inf) if side else x


def _estimate(metal, key, t, source):
    try:
        return metal.estimate(key, t, source=source)
    except osl.NoEstimateError:
        return None


def _check(metal, key, source, series):
    for k, exact in _coordinates(series):
        for side in (-1, 0, 1):
            expected = _estimate(metal, key, _neighbor(k, side), source)
            for unit, (factor, offset) in SCALES.items():
                magnitude = _neighbor(float(exact * factor + offset), side)
                t = UREG.Quantity(magnitude, unit)
                actual = _estimate(metal, key, t, source)
                context = metal.name, key, source, k, t, side
                if expected is None:
                    assert actual is None, context
                    continue
                assert actual is not None, context
                if not side:
                    # Exactly at a boundary, values and the entire trace agree.
                    assert actual == expected, context
                    continue
                # One step on another scale is not necessarily one Kelvin ULP.
                # Check the side, dataset and contributing inputs instead.
                assert (actual.temperature_K - k) * side > 0, context
                assert actual.series_number == expected.series_number, context
                assert actual.method == expected.method, context
                assert actual.row_ids == expected.row_ids, context
                if actual.input_values:
                    assert actual.basis_K == expected.basis_K, context


@pytest.mark.parametrize("name", [*osl.profiles(), *historical.profiles()])
def test_profile_coordinates_preserve_support_and_choice(name):
    metal = osl.get(name) if ":" in name else historical.get(name)
    recipe = metal.describe()
    for key in recipe["properties"]:
        series = [s for s in recipe["series"] if s["key"] == key]
        _check(metal, key, None, series)
        for s in series:
            _check(metal, key, s["source"]["identifier"], [s])
