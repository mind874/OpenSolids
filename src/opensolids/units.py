from __future__ import annotations

from functools import lru_cache
from tokenize import TokenError
from types import MappingProxyType

import numpy as np
import pint

from ._numeric import check_temperatures, readonly, real_array
from ._temperature import absolute_kelvin, input_scale, validate_scale

UREG = pint.UnitRegistry(autoconvert_offset_to_baseunit=True)


CANONICAL_UNITS = MappingProxyType(
    {
        "k": "W/(m*K)",
        "cp": "J/(kg*K)",
        "rho": "kg/m^3",
        "E": "Pa",
        "nu": "1",
        "alpha": "1/K",
        "eps_th": "1",
        "diffusivity": "m^2/s",
        "sigma_y": "Pa",
        "sigma_uts": "Pa",
    }
)


def as_array_with_scalar_flag(value) -> tuple[np.ndarray, bool]:
    """Read numerical Kelvin or one absolute Pint quantity with arbitrary shape."""
    if isinstance(value, pint.Quantity):
        magnitude, units = value.to_tuple()
        if (
            not value.check("[temperature]")
            or len(units) != 1
            or units[0][1] != 1
            or "delta_" in units[0][0]
        ):
            raise ValueError("Expected one absolute temperature unit, not a difference")
        raw = real_array(magnitude, "Temperature")
        validate_scale(value, units[0][0])
        try:
            # Convert the float64 array to avoid rounding offsets in low precision.
            with np.errstate(all="raise"):
                scale = input_scale(value)
                arr = absolute_kelvin(raw, scale) if scale is not None else raw
        except (pint.errors.PintError, ArithmeticError, ValueError, TypeError) as exc:
            raise ValueError("Cannot convert absolute temperature to Kelvin") from exc
    else:
        arr = real_array(value, "Temperature")

    check_temperatures(arr)
    return (arr.reshape(1), True) if arr.ndim == 0 else (arr, False)


def restore_scalar_if_needed(value: np.ndarray, was_scalar: bool):
    if was_scalar:
        return float(np.asarray(value).item())
    return readonly(value)


@lru_cache(maxsize=256)
def _scale(from_units: str, to_units: str) -> float:
    # Unit, rather than a general expression, also rejects embedded scale factors.
    try:
        source = UREG.Unit(from_units)
        target = UREG.Unit(to_units)
        if source.dimensionality != target.dimensionality:
            raise ValueError("Property dimension mismatch")
        with np.errstate(all="raise"):
            # Pint treats radians as dimensionless. A degree of arc cannot
            # represent a strain or scale a stress.
            for unit in (source, target):
                _, dimensions = UREG.Quantity(1.0, unit).to_base_units().to_tuple()
                if any(key == "radian" for key, _ in dimensions):
                    raise ValueError("Angular units cannot represent a property")
            converted = (
                UREG.Quantity(np.array([0.0, 1.0, 2.0]), source).to(target).magnitude
            )
            zero, one, two = converted
            if zero != 0 or one <= 0 or two != 2 * one or not np.isfinite(two):
                raise ValueError("Expected multiplicative units")
    except (
        pint.errors.PintError,
        ArithmeticError,
        ValueError,
        TypeError,
        AttributeError,
        SyntaxError,
        TokenError,
        RecursionError,
        KeyError,
        IndexError,
        AssertionError,
    ) as exc:
        raise ValueError(
            f"Invalid conversion from {from_units!r} to {to_units!r}"
        ) from exc
    return float(one)


def conversion_factor(from_units: str, to_units: str) -> float:
    if any(
        not isinstance(unit, str) or not unit.strip() for unit in (from_units, to_units)
    ):
        raise ValueError("Units require nonempty strings, use '1' for dimensionless")
    return _scale(from_units, to_units)


def convert_values(values, from_units: str, to_units: str | None):
    factor = conversion_factor(from_units, from_units if to_units is None else to_units)
    arr = real_array(values, "Property values")
    try:
        with np.errstate(all="raise"):
            converted = arr * factor
    except FloatingPointError as exc:
        raise ValueError("Property conversion outside numeric range") from exc
    if not np.isfinite(converted).all():
        raise ValueError("Nonfinite property value")
    return restore_scalar_if_needed(converted, arr.ndim == 0)
