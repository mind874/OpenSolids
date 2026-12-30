from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.polynomial import polynomial as poly

from .._numeric import vector
from ._base import NumericModel


@dataclass(frozen=True, slots=True, eq=False)
class LogPolynomialModel(NumericModel):
    coefficients: np.ndarray
    requires_positive_temperature = True

    def __post_init__(self):
        object.__setattr__(
            self, "coefficients", vector(self.coefficients, "Log coefficients")
        )

    def _eval(self, T: np.ndarray) -> np.ndarray:
        if np.any(T <= 0):
            raise ValueError("Log-polynomial model requires T > 0")
        with np.errstate(under="raise"):
            return np.power(10.0, poly.polyval(np.log10(T), self.coefficients))


@dataclass(frozen=True, slots=True, eq=False)
class SqrtRationalLog10Model(NumericModel):
    """NIST copper fit with alternating numerator and denominator coefficients."""

    coefficients: np.ndarray
    requires_positive_temperature = True

    def __post_init__(self):
        c = vector(self.coefficients, "Rational coefficients", length=9)
        object.__setattr__(self, "coefficients", c)

    def _denominator(self, z: np.ndarray) -> np.ndarray:
        d = np.r_[1.0, self.coefficients[1::2]]
        values = poly.polyval(z, d)
        # Guard cancellation near a pole even if rounded evaluation is nonzero.
        tolerance = 64 * np.finfo(float).eps * poly.polyval(z, np.abs(d))
        if np.any(np.abs(values) <= tolerance):
            raise ValueError("Singular or ill-conditioned rational denominator")
        return values

    def validate_interval(self, lower: float, upper: float) -> None:
        # A polynomial can only change sign or touch zero between same-sign
        # endpoints by crossing a stationary point. Check all real extrema.
        try:
            with np.errstate(over="raise", divide="raise", invalid="raise"):
                lo, hi = np.sqrt([lower, upper])
                roots = poly.polyroots(
                    poly.polyder(np.r_[1.0, self.coefficients[1::2]])
                )
                test = roots.real[(lo <= roots.real) & (roots.real <= hi)]
                values = self._denominator(np.r_[lo, test, hi])
                if not np.isfinite(values).all() or np.any(
                    np.signbit(values) != np.signbit(values[0])
                ):
                    raise ValueError("Rational denominator crosses zero")
        except (np.linalg.LinAlgError, ArithmeticError) as exc:
            raise ValueError("Could not verify rational denominator") from exc

    def _eval(self, T: np.ndarray) -> np.ndarray:
        if np.any(T <= 0):
            raise ValueError("Square-root rational model requires T > 0")
        z = np.sqrt(T)
        exponent = poly.polyval(z, self.coefficients[::2]) / self._denominator(z)
        with np.errstate(under="raise"):
            return np.power(10.0, exponent)
