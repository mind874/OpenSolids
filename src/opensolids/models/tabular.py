from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import PchipInterpolator

from .._numeric import affected, readonly, vector
from .._temperature import absolute_kelvin, discrete_input
from ..units import as_array_with_scalar_flag
from ._base import NumericModel, _restore_model


def _grid(T, values):
    temperatures = vector(T, "Tabular temperatures")
    y = vector(values, "Tabular values", length=len(temperatures))
    if temperatures[0] < 0 or np.any(temperatures[1:] <= temperatures[:-1]):
        raise ValueError("Temperatures must be nonnegative and strictly increasing")
    return temperatures, y


def _restore_discrete(arguments, originals):
    model = _restore_model(*arguments)
    object.__setattr__(model, "_originals", originals)
    return model


@dataclass(frozen=True, slots=True, eq=False)
class DiscreteModel(NumericModel):
    temperatures: np.ndarray
    values: np.ndarray
    _originals: tuple = field(default=(), kw_only=True, repr=False)

    def __post_init__(self):
        temps, values = _grid(self.temperatures, self.values)
        if self._originals and len(self._originals) != len(temps):
            raise ValueError("Each temperature requires one original coordinate")
        if self._originals:
            for k, (raw, scale) in zip(temps, self._originals):
                if raw is None:
                    continue
                expected = (
                    raw
                    if scale is None
                    else absolute_kelvin(np.asarray(raw), scale).item()
                )
                if expected != k:
                    raise ValueError(
                        "Replacement grid contradicts the recorded coordinates"
                    )
        object.__setattr__(self, "temperatures", temps)
        object.__setattr__(self, "values", values)

    def __reduce_ex__(self, protocol):
        # Keep the same guard checks as every model. Unbound copies must also
        # retain their exact printed coordinates across serialization.
        _, arguments = super(DiscreteModel, self).__reduce_ex__(protocol)
        return _restore_discrete, (arguments, self._originals)

    def _input(self, T, extra=()):
        kelvin, scalar = as_array_with_scalar_flag(T)
        return discrete_input(T, kelvin, self.temperatures, self._originals), scalar

    def indices(self, T) -> np.ndarray:
        """Locate exact rows under the same units, limits and guard as evaluate."""
        values, scalar, guard = self._checked_input(T)
        result = self._indices(values)
        if guard is not None:
            guard()
        return result.reshape(()) if scalar else result

    def _indices(self, T: np.ndarray) -> np.ndarray:
        indices = np.minimum(
            np.searchsorted(self.temperatures, T), len(self.temperatures) - 1
        )
        bad = self.temperatures[indices] != T
        if bad.any():
            raise ValueError(f"No exact measurement at {affected(T, bad)} K")
        return indices

    def _eval(self, T: np.ndarray) -> np.ndarray:
        return self.values[self._indices(T)]


@dataclass(frozen=True, slots=True, eq=False)
class TabularModel(NumericModel):
    T: np.ndarray
    y: np.ndarray
    interpolation: str = "linear"
    _coefficients: np.ndarray = field(init=False, repr=False)

    def __post_init__(self):
        temps, y = _grid(self.T, self.y)
        if len(temps) < 2:
            raise ValueError(
                "Tabular interpolation requires at least two distinct temperatures"
            )
        if self.interpolation not in ("linear", "pchip"):
            raise ValueError(f"Unsupported interpolation: {self.interpolation}")
        try:
            with np.errstate(all="raise"):
                if self.interpolation == "linear":
                    c = np.vstack((np.diff(y) / np.diff(temps), y[:-1]))
                else:
                    c = PchipInterpolator(temps, y).c
        except ArithmeticError as exc:
            raise ValueError("Singular tabular interpolant") from exc
        if not np.isfinite(c).all():
            raise ValueError("Nonfinite tabular interpolant")
        object.__setattr__(self, "T", temps)
        object.__setattr__(self, "y", y)
        object.__setattr__(self, "_coefficients", readonly(c))
        intervals, guard = self._context
        if not intervals:
            intervals = ((temps[0], temps[-1]),)
        elif any(lo < temps[0] or hi > temps[-1] for lo, hi in intervals):
            raise ValueError("Replacement grid does not cover the bound model domain")
        object.__setattr__(self, "_context", (intervals, guard))

    def _eval(self, T: np.ndarray) -> np.ndarray:
        # Reuse one slope/cubic per segment. Keep knots bit-identical even at
        # the final endpoint, where direct Horner evaluation can round away.
        indices = np.searchsorted(self.T, T, side="right") - 1
        segment = np.clip(indices, 0, len(self.T) - 2)
        dx = T - self.T[segment]
        out = self._coefficients[0, segment]
        for row in self._coefficients[1:]:
            out = out * dx + row[segment]
        return np.where(T == self.T[-1], self.y[-1], out)
