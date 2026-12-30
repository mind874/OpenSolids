from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .._numeric import vector
from ._base import NumericModel


@dataclass(frozen=True, slots=True, eq=False)
class PolynomialModel(NumericModel):
    coefficients: np.ndarray

    def __post_init__(self):
        object.__setattr__(
            self, "coefficients", vector(self.coefficients, "Coefficients")
        )

    def _eval(self, T: np.ndarray) -> np.ndarray:
        return np.polynomial.polynomial.polyval(T, self.coefficients)
