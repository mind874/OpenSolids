from __future__ import annotations

from dataclasses import dataclass, field, fields

import numpy as np

from .._numeric import SnapshotArrays, affected, readonly
from .._temperature import preserve_sides
from ..units import as_array_with_scalar_flag


def _restore_model(cls, arguments, intervals):
    model = cls(*arguments)
    return model._bound(intervals, None) if intervals else model


@dataclass(frozen=True, slots=True, eq=False)
class NumericModel(SnapshotArrays):
    """Equation kernel. The owning curve enforces the approved data interval."""

    # Dataclass replacement must retain a bound model's limits and withdrawal
    # callback. Explicitly constructing a new mathematical kernel stays unbound.
    _context: tuple = field(default=((), None), kw_only=True, repr=False)

    def _bound(self, intervals, guard):
        # Keep a handle obtained through curve.model subject to the same
        # withdrawal checks and strict bounds as its owning curve.
        existing, live = self._context
        if live is not None:
            if live != guard:
                raise ValueError("Cannot replace a live model's withdrawal guard")
            if any(
                not any(a <= lo <= hi <= b for a, b in existing) for lo, hi in intervals
            ):
                raise ValueError("Cannot extend a live model's approved domain")
        bound = object.__new__(type(self))
        for member in fields(self):
            object.__setattr__(bound, member.name, getattr(self, member.name))
        object.__setattr__(bound, "_context", (tuple(intervals), guard))
        return bound

    def __reduce_ex__(self, protocol):
        intervals, guard = self._context
        if guard is not None:
            raise TypeError(
                "A live model cannot be detached from its withdrawal guard. Save EvaluationResult.as_dict()."
            )
        # Reconstruct standalone kernels through their validation boundary.
        arguments = tuple(
            getattr(self, f.name) for f in fields(self) if f.init and not f.kw_only
        )
        return _restore_model, (type(self), arguments, intervals)

    requires_positive_temperature = False

    def _eval(self, T: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def _checked_values(self, T: np.ndarray) -> np.ndarray:
        try:
            with np.errstate(all="raise"):
                data = np.asarray(self._eval(T), dtype=float)
        except ArithmeticError as exc:
            raise ValueError("Model exceeds numeric range") from exc
        if data.shape != T.shape or not np.isfinite(data).all():
            raise ValueError("Model produced nonfinite values or an inconsistent shape")
        return data

    def _boundaries(self):
        intervals, _ = self._context
        return {t for pair in intervals for t in pair}

    def _input(self, T, extra=()):
        arr, scalar = as_array_with_scalar_flag(T)
        if hasattr(T, "magnitude"):
            arr = preserve_sides(T, arr, self._boundaries().union(extra))
        return arr, scalar

    def _checked_input(self, T):
        intervals, guard = self._context
        if guard is not None:
            guard()
        arr, scalar = self._input(T)
        if intervals:
            valid = np.zeros_like(arr, dtype=bool)
            for lower, upper in intervals:
                valid |= (lower <= arr) & (arr <= upper)
            if not valid.all():
                raise ValueError(f"Outside model domain at {affected(arr, ~valid)} K")
        return arr, scalar, guard

    def evaluate(self, T) -> np.ndarray:
        arr, scalar, guard = self._checked_input(T)
        result = self._checked_values(arr)
        if guard is not None:
            guard()
        return readonly(result.reshape(()) if scalar else result)
