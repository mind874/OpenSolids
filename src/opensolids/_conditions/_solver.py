"""Strict scalar and array evaluators and calculus on a single condition."""

from __future__ import annotations

import math
import warnings
from bisect import bisect_left
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from numpy.polynomial import polynomial as poly

from .._numeric import affected, readonly
from .._profiles._profile import (
    CHART_BASES,
    EstimateWarning,
    NoEstimateError,
    _read,
    _support,
    _within,
)
from ..api import material
from ..models import (
    LogPolynomialModel,
    PiecewiseModel,
    PolynomialModel,
    SqrtRationalLog10Model,
)
from ..units import conversion_factor, convert_values, restore_scalar_if_needed
from ._profile import Profile, coordinates


def _series(profile, key, source):
    data = tuple(d for d in profile._for(key, source) if d.temperatures)
    if not data:
        raise NoEstimateError(
            f"{profile.id} reports {key} without a temperature. See nominal({key!r})."
        )
    return data


def _notice(profile, key, data):
    notes = []
    for d in data:
        if (
            any(b in CHART_BASES for b in d.input_basis)
            or d.source.identifier == "pintsuk10"
        ):
            notes.append("approximate chart readings")
        if d.method == "handbook" or "published_handbook_point" in d.input_basis:
            notes.append("a handbook fit at theoretical density")
        if d.source.identifier == "thiede19" and d.key == "cp":
            notes.append("a cooling fit with R² = 0.14")
        if d.origin == "survey_model":
            notes.append("a published survey model without a matched specimen")
        elif d.origin.endswith("model") or profile.identity.kind == "model":
            notes.append("published simulation inputs")
        if profile.identity.kind == "composite":
            notes.append("an experimental composite with explicit assumptions")
    if notes:
        warnings.warn(
            f"{profile.id} {key} uses {', '.join(dict.fromkeys(notes))}. "
            f"Use .estimate({key!r}, T) for the source.",
            EstimateWarning,
            stacklevel=4,
        )


def _fast_table(d, t, scale, grid):
    """Use the NumPy kernel for identical rounding on platforms with fused multiply-add."""
    xs = d.temperatures
    if not xs[0] <= t <= xs[-1]:
        return None
    if d.method == "linear":
        value = float(np.interp(t, *(grid or (xs, d.values))))
    else:
        i = bisect_left(xs, t)
        if t != xs[i]:
            return None
        value = d.values[i]
    result = value * scale
    if not math.isfinite(result) or (
        scale != 1 and abs(result) < 2.2250738585072014e-308 and value
    ):
        return None
    d.guard()
    return float(result)


def _kernel(d, target):
    # Only specialize models with a single validated branch. Cache immutable
    # coefficients, never an extrapolator or a live registry entry.
    if d.method == "polynomial":
        return ("poly", d.coefficients, (), conversion_factor(d.unit, target))
    if not d.equation:
        return ()
    curve = material(d.material_ids[0]).curve(d.key)
    model = curve.model
    if isinstance(model, PiecewiseModel):
        return ()
    coefficients = tuple(map(float, model.coefficients))
    factor = conversion_factor(curve.units, target)
    if isinstance(model, SqrtRationalLog10Model):
        return ("sqrt", coefficients[::2], (1.0, *coefficients[1::2]), factor)
    if isinstance(model, PolynomialModel):
        return ("poly", coefficients, (), factor)
    if isinstance(model, LogPolynomialModel):
        return ("log", coefficients, (), factor)
    return ()


def _horner(c, z):
    total = c[-1]
    for coefficient in c[-2::-1]:
        total = total * z + coefficient
    return total


def _fast_fit(d, t, kernel):
    if not d.temperatures[0] <= t <= d.temperatures[-1]:
        return None
    d.guard()
    form, c, q, factor = kernel
    if form == "poly":
        y = _horner(c, t)
    elif form == "log":
        y = float(np.power(10.0, _horner(c, float(np.log10(t)))))
    else:
        z = math.sqrt(t)
        y = float(np.power(10.0, _horner(c, z) / _horner(q, z)))
    result = y * factor
    if (
        not math.isfinite(result)
        or abs(result) < 2.2250738585072014e-308
        or (d.key in ("k", "cp", "rho", "E") and y <= 0)
    ):
        return None
    return result


def _evaluate(data, factors, target, T, grid=None, kernel=()):
    # Avoid NumPy allocation for ordinary scalar table lookups. Other numeric
    # types still go through the representability and absolute-scale checks.
    if (type(T) in (float, np.float64) or type(T) is int and abs(T) <= 2**53) and len(
        data
    ) == 1:
        value = None
        if data[0].values:
            value = _fast_table(data[0], float(T), factors[0], grid)
        elif kernel:
            value = _fast_fit(data[0], float(T), kernel)
        if value is not None:
            return value
    k, scalar = coordinates(T, data)
    if len(data) == 1:
        d = data[0]
        valid = _within(d, k)
        if valid.all():
            return restore_scalar_if_needed(_read(d, k, False, target), scalar)
        missing = ~valid
    else:
        out = np.empty_like(k)
        missing = np.ones_like(k, dtype=bool)
        for d in data:
            mask = _within(d, k)
            if mask.any():
                out[mask] = _read(d, k[mask], False, target)
                missing[mask] = False
        if not missing.any():
            return restore_scalar_if_needed(out, scalar)
    domain = " or ".join(_support(d) for d in data)
    raise NoEstimateError(
        f"{data[0].owner} has no {data[0].key} at {affected(k, missing)} K. Supported at {domain}."
    )


@dataclass(frozen=True, slots=True, repr=False)
class Property:
    """Prepared evaluator for a fixed key, condition, source, interpolation and unit."""

    profile: Profile
    key: str
    units: str
    source: str | None = None
    _datasets: tuple = field(init=False, repr=False)
    _factors: tuple = field(init=False, repr=False)
    _buffers: tuple = field(init=False, repr=False, compare=False)
    _kernel: tuple = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        data = _series(self.profile, self.key, self.source)
        for d in data:
            d.guard()
        object.__setattr__(self, "_datasets", data)
        object.__setattr__(
            self, "_factors", tuple(conversion_factor(d.unit, self.units) for d in data)
        )
        arrays = ()
        if len(data) == 1 and data[0].method == "linear":
            arrays = tuple(
                np.asarray(v, dtype=float).tobytes()
                for v in (data[0].temperatures, data[0].values)
            )
        object.__setattr__(self, "_buffers", arrays)
        object.__setattr__(
            self, "_kernel", _kernel(data[0], self.units) if len(data) == 1 else ()
        )
        _notice(self.profile, self.key, data)

    @property
    def condition_id(self):
        return self.profile.id

    @property
    def dataset_hashes(self):
        return tuple(d.dataset_hash for d in self._datasets)

    def __repr__(self):
        return f"<OpenSolids {self.condition_id} · {self.key} [{self.units}]>"

    def __call__(self, T):
        grid = (
            tuple(np.frombuffer(v) for v in self._buffers)
            if self._buffers and type(T) in (int, float, np.float64)
            else None
        )
        return _evaluate(
            self._datasets, self._factors, self.units, T, grid, self._kernel
        )

    def derivative(self, T, *, side=None, units=None):
        """Return df/dT. At interior knots select side='left' or 'right'."""
        if side not in (None, "left", "right"):
            raise ValueError("side must be 'left', 'right' or None")
        k, scalar = coordinates(T, self._datasets)
        result = np.empty_like(k)
        missing = np.ones_like(k, dtype=bool)
        for d, factor in zip(self._datasets, self._factors, strict=True):
            mask = _within(d, k)
            if not mask.any():
                continue
            if d.method == "point":
                raise NoEstimateError(
                    "Isolated test results do not define a derivative"
                )
            d.guard()
            t = k[mask]
            if (
                side == "left"
                and np.any(t == d.temperatures[0])
                or side == "right"
                and np.any(t == d.temperatures[-1])
            ):
                raise NoEstimateError(
                    "The requested derivative side is outside the dataset"
                )
            if np.any(np.isin(t, d.breakpoints_K)) and side != (
                "left" if d.method == "handbook" else "right"
            ):
                raise NoEstimateError(
                    "Discontinuous join. Only the one-sided derivative on the owning branch is defined"
                )
            with np.errstate(over="raise", invalid="raise", divide="raise"):
                result[mask] = _slope(d, t, side) * factor
            missing[mask] = False
        if missing.any():
            raise NoEstimateError(
                f"No derivative for {self.key} at {affected(k, missing)} K"
            )
        return _convert(result, scalar, f"({self.units})/K", units)

    def integral(self, lower, upper, *, units=None):
        """Compute the signed integral with respect to Kelvin. Endpoints broadcast."""
        a, sa = coordinates(lower, self._datasets)
        b, sb = coordinates(upper, self._datasets)
        a, b = np.broadcast_arrays(a, b)
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        result = np.empty_like(lo)
        missing = np.ones_like(lo, dtype=bool)
        for d, factor in zip(self._datasets, self._factors, strict=True):
            mask = _within(d, lo) & _within(d, hi)
            if not mask.any():
                continue
            d.guard()
            left, right = lo[mask], hi[mask]
            _path(d, left, right)
            result[mask] = _integrate(d, left, right) * factor
            missing[mask] = False
        if missing.any():
            raise NoEstimateError(
                f"No single interval supports the requested {self.key} integration"
            )
        return _convert(
            np.where(a > b, -result, result), sa and sb, f"({self.units})*K", units
        )


def _convert(result, scalar, native, target):
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite numerical result")
    if target is not None:
        result = convert_values(result, native, target)
    return restore_scalar_if_needed(result, scalar)


def _path(d, lo, hi):
    if d.method == "point" and np.any(hi != lo):
        raise NoEstimateError("No continuous path between isolated test results")
    for join in d.breakpoints_K:
        crossed = (
            (lo <= join) & (join < hi)
            if d.method == "handbook"
            else (lo < join) & (join <= hi)
        )
        if crossed.any():
            raise NoEstimateError(f"Discontinuous published branches at {join:g} K")


def _model_derivative(model, t):
    if isinstance(model, PiecewiseModel):
        owner = model._owners(t)
        values = np.empty_like(t)
        for i, branch in enumerate(model.branches):
            mask = owner == i
            if mask.any():
                values[mask] = _model_derivative(branch.model, t[mask])
        return values
    c = model.coefficients
    if isinstance(model, PolynomialModel):
        return poly.polyval(t, poly.polyder(c))
    if isinstance(model, LogPolynomialModel):
        return model._checked_values(t) * poly.polyval(np.log10(t), poly.polyder(c)) / t
    if isinstance(model, SqrtRationalLog10Model):
        root = np.sqrt(t)
        p, q = c[::2], np.r_[1.0, c[1::2]]
        den = poly.polyval(root, q)
        diff = (
            poly.polyval(root, poly.polyder(p)) * den
            - poly.polyval(root, p) * poly.polyval(root, poly.polyder(q))
        ) / den**2
        return model._checked_values(t) * (math.log(10) * diff / (2 * root))
    raise NoEstimateError("The selected model does not define a derivative")


def _handbook_slope(d, t):
    c = d.coefficients
    z = t / 1000
    if d.source.material == "GRCop-84":
        if d.key == "k":
            return poly.polyval(np.log(t), poly.polyder(c)) / t
        if d.key == "electrical_resistivity":
            return np.where(t <= 150, poly.polyval(z, poly.polyder(c[:6])), c[7]) / 1000
        if d.key == "rho":
            u = 1 + (c[1] + c[2] * t ** c[3]) / 100
            return -3 * c[0] * c[2] * c[3] * t ** (c[3] - 1) / (100 * u**4)
    elif d.key == "cp":
        den = c[4] + z * (c[5] + z)
        return (
            poly.polyval(z, poly.polyder(c[:4])) * den
            - poly.polyval(z, c[:4]) * (c[5] + 2 * z)
        ) / (1000 * den**2)
    elif d.key == "k" and len(c) == 4:
        return (c[1] + 2 * c[2] * z - 2 * c[3] / z**3) / 1000
    elif d.key == "rho":

        def rate(p):
            return (
                -3
                * c[0]
                * poly.polyval(z, poly.polyder(p))
                / (100000 * (1 + poly.polyval(z, p) / 100) ** 4)
            )

        return np.where(t <= 294, rate(c[1:5]), rate(c[5:]))
    return poly.polyval(z, poly.polyder(c)) / 1000


def _slope(d, t, side):
    if d.equation:
        curve = material(d.material_ids[0]).curve(d.key)
        return _model_derivative(curve.model, t) * conversion_factor(
            curve.units, d.unit
        )
    if d.method == "handbook":
        return _handbook_slope(d, t)
    if d.method == "ln_polynomial":
        return poly.polyval(np.log(t), poly.polyder(d.coefficients)) / t
    if d.method == "rebased_power":
        a, b, n = d.coefficients
        return b * n * t ** (n - 1) / (100 + a + b * d.reference_K**n)
    if d.coefficients:
        return poly.polyval(t, poly.polyder(d.coefficients))
    x = np.asarray(d.temperatures)
    y = np.asarray(d.values)
    if side is None and np.any(np.isin(t, x[1:-1])):
        raise NoEstimateError("Specify side='left' or 'right' at an internal knot")
    j = np.searchsorted(x, t, side=side or "right").clip(1, len(x) - 1)
    if d.method == "secant":
        y = y / (x - d.reference_K)
    slope = (y[j] - y[j - 1]) / (x[j] - x[j - 1])
    if d.method == "secant":
        return y[j - 1] + slope * (2 * t - x[j - 1] - d.reference_K)
    return slope


@lru_cache(maxsize=2)
def _quadrature(order):
    nodes, weights = np.polynomial.legendre.leggauss(order)
    return readonly(nodes), readonly(weights)


def _table_integral(d, a, b):
    """Integrate each affine piece exactly. For a secant, strain is quadratic."""
    x = np.asarray(d.temperatures, dtype=float)
    y = np.asarray(d.values, dtype=float)
    if d.method == "secant":
        y = y / (x - d.reference_K)
    slope = np.diff(y) / np.diff(x)

    def piece(i, left, right):
        mid = left + (right - left) * 0.5
        width = right - left
        ordinate = y[i] + (mid - x[i]) * slope[i]
        if d.method == "secant":
            ordinate = ordinate * (mid - d.reference_K) + slope[i] * width**2 / 12
        return ordinate * width

    i = np.searchsorted(x, a, side="right").clip(1, len(x) - 1) - 1
    j = np.searchsorted(x, b, side="right").clip(1, len(x) - 1) - 1
    val = piece(i, a, np.minimum(b, x[i + 1]))
    spans = j > i
    if spans.any():
        areas = piece(np.arange(len(x) - 1), x[:-1], x[1:])
        prefix = np.r_[0.0, np.cumsum(areas)]
        l, r = i[spans], j[spans]
        val[spans] += (prefix[r] - prefix[l + 1]) + piece(r, x[r], b[spans])
    return val


def _integrate(d, a, b):
    if d.method == "point":
        return np.zeros_like(a)
    if d.method in ("linear", "secant"):
        return _table_integral(d, a, b)
    if d.method == "polynomial":
        # Integrate after shifting the polynomial to the interval midpoint.
        # Avoid subtracting close values of an antiderivative.
        h = b - a
        mid = a + h * 0.5
        c = d.coefficients
        avg = poly.polyval(mid, c)
        for n in range(2, len(c), 2):
            avg += (
                poly.polyval(mid, poly.polyder(c, n))
                * (h / 2) ** n
                / math.factorial(n + 1)
            )
        return avg * h

    # Bounded-memory Gauss–Legendre quadrature on a geometric partition.
    # Use two orders as a consistency check on each independently covered cell.
    result = np.zeros_like(a)
    for start in range(0, len(a), 4096):
        section = slice(start, start + 4096)
        lo, hi = a[section], b[section]
        count = max(1, math.ceil(math.log2(float(np.max(hi / lo)))))
        previous = lo
        for index in range(1, count + 1):
            end = hi if index == count else lo * (hi / lo) ** (index / count)
            width = end - previous

            def rule(order, left=previous, h=width):
                nodes, w = _quadrature(order)
                sample = left[:, None] + h[:, None] * ((nodes + 1) * 0.5)
                values = _read(d, sample, False, d.unit)
                return h * 0.5 * np.sum(values * w, axis=1)

            low, high = rule(12), rule(24)
            if not np.allclose(low, high, rtol=5e-9, atol=2e-13):
                raise ArithmeticError(
                    "Quadrature orders disagree within the published domain"
                )
            result[section] += high
            previous = end
    return result


def strain(profile, T, reference_K, convention, units, source):
    if convention == "reported":
        if reference_K is None:
            return profile.value("eps_th", T, source=source, units=units)
        series = _series(profile, "eps_th", source)
        a, sa = coordinates(reference_K, series)
        b, sb = coordinates(T, series)
        a, b = np.broadcast_arrays(a, b)
        result = np.empty_like(a)
        missing = np.ones_like(a, dtype=bool)
        for d in series:
            mask = _within(d, a) & _within(d, b)
            if not mask.any():
                continue
            x, y = a[mask], b[mask]
            _path(d, np.minimum(x, y), np.maximum(x, y))
            base = _read(d, x, False, "1")
            if (base <= -1).any():
                raise ValueError("Reference length must be positive")
            result[mask] = (_read(d, y, False, "1") - base) / (1 + base)
            missing[mask] = False
        if missing.any():
            raise NoEstimateError("No common strain segment covers both temperatures")
        _notice(profile, "eps_th", series)
        return _convert(result, sa and sb, "1", units)
    if convention not in ("engineering", "logarithmic") or reference_K is None:
        raise ValueError(
            "Use 'reported' or specify reference_K and 'engineering' or 'logarithmic'"
        )
    curve = profile.curve("alpha", source=source)
    if any(
        d.reference_K is not None
        and (
            convention != "engineering"
            or np.any(coordinates(reference_K, (d,))[0] != d.reference_K)
        )
        for d in curve._datasets
    ):
        raise ValueError(
            "Use the source reference and engineering convention for fixed-length expansion coefficients"
        )
    integral = curve.integral(reference_K, T)
    result = np.asarray(integral)
    if convention == "logarithmic":
        with np.errstate(over="raise"):
            result = np.expm1(result)
    return _convert(result, result.ndim == 0, "1", units)
