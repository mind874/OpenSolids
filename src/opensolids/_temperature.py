"""Printed temperature coordinates for exact comparisons across absolute scales."""

from __future__ import annotations

import math
from decimal import Context, Decimal, localcontext
from fractions import Fraction
from functools import lru_cache

import numpy as np
import pint

from ._numeric import affected

# Kelvin = (reading + offset) * numerator / denominator. Do arithmetic on
# decimal coordinates before the single float64 rounding. In particular,
# 77 °F and 25 °C denote the very same 298.15 K, and 300 °F repeats in K.
_SCALES = {
    "degree_Celsius": (Decimal("273.15"), 1, 1),
    "degree_Fahrenheit": (Decimal("459.67"), 5, 9),
    "degree_Rankine": (Decimal(0), 5, 9),
    "degree_Reaumur": (Decimal("218.52"), 5, 4),
}
# Use integer ratios for SI prefixes too. Multiplying by a float approximation
# of (say) 1e-9 can otherwise admit the adjacent nanokelvin reading.
for _exponent, _small, _large in (
    (1, "deci", "deca"),
    (2, "centi", "hecto"),
    (3, "milli", "kilo"),
    (6, "micro", "mega"),
    (9, "nano", "giga"),
    (12, "pico", "tera"),
    (15, "femto", "peta"),
    (18, "atto", "exa"),
    (21, "zepto", "zetta"),
    (24, "yocto", "yotta"),
    (27, "ronto", "ronna"),
    (30, "quecto", "quetta"),
):
    _SCALES[_small + "kelvin"] = (Decimal(0), 1, 10**_exponent)
    _SCALES[_large + "kelvin"] = (Decimal(0), 10**_exponent, 1)
_K = Decimal(0), 1, 1
_AFFINE = {
    name: (num / den, float(Fraction(offset) * num / den))
    for name, (offset, num, den) in {"kelvin": _K, **_SCALES}.items()
}
_ALIASES = {
    "degC": "degree_Celsius",
    "degF": "degree_Fahrenheit",
    "degR": "degree_Rankine",
}


class MissingTemperature(ValueError):
    """No single recorded coordinate equals an otherwise valid temperature."""


def input_scale(value):
    """Return the canonical offset or prefixed scale after input validation."""
    if isinstance(value, pint.Quantity):
        name = value.to_tuple()[1][0][0]
        if name in _SCALES:
            return name
    return None


def validate_scale(value, name):
    """Require a standard absolute scale, including in user-supplied registries.

    Aliases resolve to their canonical Pint names. Names alone cannot establish
    a scale: registries can redefine Celsius, a prefix or even the Kelvin root.
    Inspect the live definitions rather than a cached conversion of a probe,
    which can survive redefinition or round away a small scale discrepancy.
    """
    if name not in _AFFINE:
        raise ValueError(f"Unsupported absolute temperature unit {name!r}")
    try:
        # Pint exposes no public accessor for the unrounded converter. Keep
        # registry-specific access here and fail closed on unknown definitions.
        from pint.facets.nonmultiplicative.definitions import OffsetConverter
        from pint.facets.plain.definitions import ScaleConverter

        definitions = value._REGISTRY._units
        for key in ("kelvin", name):
            definition = definitions[key]
            base = "[temperature]" if key == "kelvin" else "kelvin"
            converter = definition.converter
            if (
                definition.name != key
                or tuple(definition.reference.items()) != ((base, 1),)
                or type(converter) not in (ScaleConverter, OffsetConverter)
                or (float(converter.scale), float(getattr(converter, "offset", 0)))
                != _AFFINE[key]
            ):
                raise ValueError(f"Nonstandard {key!r} temperature definition")
    except (AttributeError, ImportError, KeyError, TypeError, ArithmeticError) as exc:
        raise ValueError("Unverifiable absolute temperature definition") from exc


def absolute_kelvin(raw, scale):
    """Convert validated numeric input, retaining arbitrary array shape."""
    offset, num, den = _SCALES[scale]
    with localcontext(Context(prec=50)):

        def convert(v):
            k = (Decimal(str(float(v))) + offset) * num / den
            result = float(k)
            if result == 0 and k:
                raise ValueError("Temperature underflows float64 Kelvin")
            return result

        return np.fromiter(map(convert, raw.flat), dtype=float, count=raw.size).reshape(
            raw.shape
        )


@lru_cache(maxsize=4096)
def coordinate(kelvin, scale, printed=None, unit=None):
    """Represent a source setpoint in the input scale, with no tolerance."""
    unit = _ALIASES.get(unit, unit)
    with localcontext(Context(prec=50)):
        if printed is not None and unit in _SCALES:
            if unit == scale:
                return float(printed)
            offset, num, den = _SCALES[unit]
            k = (Decimal(str(printed)) + offset) * num / den
        else:
            # For Kelvin-only models the declared Kelvin knots are authoritative.
            k = Decimal(str(float(kelvin)))
        offset, num, den = _SCALES.get(scale, _K)
        return float(k * den / num - offset)


def discrete_input(value, kelvin, grid, originals):
    """Match the requested magnitudes before offset rounding can merge neighbors."""
    scale = input_scale(value)
    if scale is None:
        return kelvin
    raw = np.asarray(value.magnitude, dtype=float).reshape(kelvin.shape)
    knots = np.array(
        [
            coordinate(k, scale, *originals[i]) if originals else coordinate(k, scale)
            for i, k in enumerate(grid)
        ]
    )
    # Two distinct Kelvin knots can collapse to the same offset magnitude.
    # Such a request is ambiguous. A Kelvin input can still select either one.
    left = np.searchsorted(knots, raw, side="left")
    right = np.searchsorted(knots, raw, side="right")
    missing = right - left != 1
    if missing.any():
        raise MissingTemperature(
            f"No unique exact measurement at {affected(raw, missing)} {scale}"
        )
    return grid[left]


def preserve_sides(value, kelvin, anchors, *, originals=None):
    """When Kelvin rounding erases a side of a boundary, keep its direction."""
    scale = input_scale(value)
    if scale is None:
        return kelvin
    raw = np.asarray(value.magnitude, dtype=float).reshape(kelvin.shape)
    result = kelvin.copy()
    for k in anchors:
        at = kelvin == k
        # Fractional Fahrenheit knots can repeat in kelvin. Retain the original
        # reading rather than reconstructing it from the rounded Kelvin anchor.
        if originals and k in originals:
            x = coordinate(k, scale, *originals[k])
            result[raw == x] = k
        elif at.any():
            x = coordinate(k, scale)
        else:
            continue
        result[at & (raw < x)] = math.nextafter(k, -math.inf)
        result[at & (raw > x)] = math.nextafter(k, math.inf)
    return result
