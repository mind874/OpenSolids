"""Internal float64 boundary checks shared by models and the public API."""

from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from numbers import Integral, Rational, Real

import numpy as np

_READING = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


def decimal_float(text: str, label: str) -> float:
    """Accept a finite printed reading only if float64 preserves its decimal value."""
    try:
        if _READING.fullmatch(text):
            result = float(text)
            if math.isfinite(result) and Decimal(text) == Decimal(str(result)):
                return result
    except (InvalidOperation, OverflowError, ValueError):
        pass
    raise ValueError(
        f"Expected a finite {label} that round-trips through float64: {text!r}"
    )


class SnapshotArrays:
    """Expose fresh views of byte-backed arrays.

    NumPy's write flag protects bytes but permits assigning shape and dtype
    on the array handle. Keep such metadata changes local to the caller.
    """

    __slots__ = ()

    def __copy__(self):
        # Immutable snapshots must retain guards and bytes-backed storage.
        return self

    def __deepcopy__(self, memo):
        return self

    def __getattribute__(self, name):
        value = object.__getattribute__(self, name)
        return value.view() if isinstance(value, np.ndarray) else value


def _representable(value, result: float) -> bool:
    # Also accept the shortest printed decimal of a float64. A fraction or
    # wider float slightly to either side must not collapse onto a data point.
    if isinstance(value, Integral):
        return int(result) == int(value)
    if isinstance(value, Rational):
        return value == result or value == Fraction(str(result))
    if isinstance(value, np.floating) and value.itemsize > 8:
        return value == result or value == value.dtype.type(str(result))
    return True


def number(value, name: str, *, minimum: float | None = None) -> float:
    if isinstance(value, (bool, np.bool_, np.timedelta64)) or not isinstance(
        value, Real
    ):
        raise ValueError(f"{name} must be a real number")  # noqa: TRY004 (record validation)
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be representable as a float") from exc
    if (
        not np.isfinite(result)
        or (minimum is not None and result < minimum)
        or (result == 0 and value != 0)
        or not _representable(value, result)
    ):
        raise ValueError(f"Invalid or unrepresentable {name}: {value!r}")
    return result


def _check_elements(value, name):
    # NumPy otherwise promotes e.g. [True, 20] to an integer vector.
    if isinstance(value, (list, tuple)):
        for item in value:
            _check_elements(item, name)
    elif isinstance(value, np.ndarray):
        if (
            np.ma.isMaskedArray(value)
            or value.dtype.kind not in "iuf"
            or hasattr(value, "unit")
            or hasattr(value, "units")
        ):
            raise ValueError(f"{name} must contain unmasked real numbers")
        if value.dtype.kind == "f" and value.itemsize > 8:
            for item in value.flat:
                number(item, name)
        if value.dtype.kind in "iu" and value.itemsize >= 8:
            # Avoid silently rounding an integer to an adjacent discrete knot.
            large = value > 2**53
            if value.dtype.kind == "i":
                large |= value < -(2**53)
            if any(int(float(n)) != int(n) for n in value[large]):
                raise ValueError(f"{name} contains an inexact float64 integer")
    elif isinstance(value, (bool, np.bool_, np.timedelta64)) or not isinstance(
        value, Real
    ):
        raise ValueError(f"{name} must contain real numbers")  # noqa: TRY004 (numeric input contract)
    elif isinstance(value, Integral):
        if abs(int(value)) > 2**53:
            number(value, name)
    elif not isinstance(value, (float, np.floating)) or (
        isinstance(value, np.floating) and value.itemsize > 8
    ):
        number(value, name)


def real_array(value, name: str) -> np.ndarray:
    _check_elements(value, name)
    try:
        with np.errstate(over="raise", invalid="raise", under="raise"):
            return np.asarray(value, dtype=float)
    except (OverflowError, FloatingPointError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} requires a rectangular float64 array") from exc


def readonly(values) -> np.ndarray:
    """Copy to immutable bytes so neither a view nor setflags can change values."""
    array = np.asarray(values)
    return np.frombuffer(array.tobytes(), dtype=array.dtype).reshape(array.shape)


def vector(values, name: str, *, length: int | None = None) -> np.ndarray:
    arr = real_array(values, name)
    if arr.ndim != 1 or not arr.size or not np.isfinite(arr).all():
        raise ValueError(f"{name} requires a nonempty finite vector")
    if length is not None and len(arr) != length:
        raise ValueError(f"{name} requires {length} numbers")
    return readonly(arr)


def affected(values: np.ndarray, mask: np.ndarray) -> str:
    # A bad million-cell mesh must not allocate a million error strings.
    count = int(np.count_nonzero(mask))
    if count <= 32:
        indices = np.argwhere(mask).tolist()
    else:
        indices = []
        flat = mask.ravel()
        for start in range(0, flat.size, 2048):
            hits = np.flatnonzero(flat[start : start + 2048])
            indices.extend(
                [
                    list(map(int, np.unravel_index(start + int(i), mask.shape)))
                    for i in hits[: 32 - len(indices)]
                ]
            )
            if len(indices) >= 32:
                break
    text = ", ".join(f"{tuple(idx)}={float(values[tuple(idx)])!r}" for idx in indices)
    return text if count <= 32 else f"{text}, … ({count} total)"


def check_temperatures(values: np.ndarray) -> None:
    bad = ~np.isfinite(values) | (values < 0)
    if bad.any():
        raise ValueError(
            f"Expected finite nonnegative Kelvin at {affected(values, bad)}"
        )
