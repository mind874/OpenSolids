from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np

from .._numeric import affected, number
from ._base import NumericModel
from .tabular import DiscreteModel


@dataclass(frozen=True, slots=True)
class BranchCondition:
    kind: str
    lower: float | None = None
    upper: float | None = None

    def __post_init__(self):
        if self.kind not in ("lt", "le", "gt", "ge", "between", "default"):
            raise ValueError(f"Unsupported piecewise condition kind: {self.kind}")
        if (self.lower is not None) != (self.kind in ("gt", "ge", "between")) or (
            self.upper is not None
        ) != (self.kind in ("lt", "le", "between")):
            raise ValueError(f"Invalid bounds for {self.kind}")
        for key in ("lower", "upper"):
            value = getattr(self, key)
            if value is not None:
                object.__setattr__(self, key, number(value, key, minimum=0))
        if self.kind == "between" and self.lower > self.upper:
            raise ValueError("Reversed piecewise interval")

    def mask(self, T: np.ndarray) -> np.ndarray:
        if self.kind == "lt":
            return T < self.upper
        if self.kind == "le":
            return T <= self.upper
        if self.kind == "gt":
            return T > self.lower
        if self.kind == "ge":
            return T >= self.lower
        if self.kind == "between":
            return (T >= self.lower) & (T <= self.upper)
        return np.ones_like(T, dtype=bool)


@dataclass(frozen=True, slots=True)
class PiecewiseBranch:
    condition: BranchCondition
    model: NumericModel

    def __post_init__(self):
        if not isinstance(self.condition, BranchCondition) or not isinstance(
            self.model, NumericModel
        ):
            raise TypeError("Malformed piecewise branch")
        if isinstance(self.model, DiscreteModel):
            raise ValueError(  # noqa: TRY004 (invalid piecewise data)
                "Discrete observations cannot be embedded in a continuous model"
            )


@dataclass(frozen=True, slots=True, eq=False)
class PiecewiseModel(NumericModel):
    branches: tuple[PiecewiseBranch, ...]

    def __post_init__(self):
        if not isinstance(self.branches, (tuple, list)) or not self.branches:
            raise ValueError("Piecewise model requires at least one branch")
        if any(not isinstance(b, PiecewiseBranch) for b in self.branches):
            raise ValueError("Malformed piecewise branch")
        if any(
            b.model._context[1] is not None and b.model._context[1] != self._context[1]
            for b in self.branches
        ):
            raise ValueError("Cannot wrap a live branch outside its withdrawal guard")
        if any(b.condition.kind == "default" for b in self.branches[:-1]):
            raise ValueError("A default branch must be last")
        object.__setattr__(self, "branches", tuple(self.branches))

    def _bound(self, intervals, guard):
        bound = super(PiecewiseModel, self)._bound(intervals, guard)
        branches = tuple(
            PiecewiseBranch(b.condition, b.model._bound(subdomain, guard))
            for b, subdomain in self.segments(intervals)
        )
        object.__setattr__(bound, "branches", branches)
        return bound

    def _owners(self, T: np.ndarray) -> np.ndarray:
        owner = np.full(T.shape, -1, dtype=np.intp)
        for i, branch in enumerate(self.branches):
            mask = branch.condition.mask(T)
            if branch.condition.kind == "default":
                mask = owner < 0
            elif np.any(mask & (owner >= 0)):
                raise ValueError("Overlapping piecewise conditions")
            owner[mask] = i
        if np.any(owner < 0):
            raise ValueError(
                f"Uncovered piecewise temperatures at {affected(T, owner < 0)}"
            )
        return owner

    def _boundaries(self):
        points = super(PiecewiseModel, self)._boundaries()
        for branch in self.branches:
            condition = branch.condition
            points.update(
                t for t in (condition.lower, condition.upper) if t is not None
            )
            if isinstance(branch.model, PiecewiseModel):
                points.update(branch.model._boundaries())
        return points

    def segments(self, intervals):
        """Partition float64 intervals, testing every join and both open sides."""
        boundaries = {
            b
            for branch in self.branches
            for b in (branch.condition.lower, branch.condition.upper)
            if b is not None
        }
        groups = [[] for _ in self.branches]
        for lo, hi in intervals:
            cuts = sorted({lo, hi} | {b for b in boundaries if lo < b < hi})
            pieces = [(b, b) for b in cuts]
            for a, b in itertools.pairwise(cuts):
                # A subnormal neighbor of a zero endpoint is intentional.
                with np.errstate(under="ignore"):
                    left = float(np.nextafter(a, b))
                    right = float(np.nextafter(b, a))
                if left <= right:
                    pieces.append((left, right))
            owners = self._owners(np.array([a for a, _ in pieces]))
            for index, piece in zip(owners, pieces):
                groups[index].append(piece)
        if not all(groups):
            raise ValueError("Unreachable piecewise branch")
        return zip(self.branches, groups)

    def _eval(self, T: np.ndarray) -> np.ndarray:
        owner = self._owners(T)
        out = np.empty_like(T, dtype=float)
        for i, branch in enumerate(self.branches):
            mask = owner == i
            if np.any(mask):
                out[mask] = branch.model._eval(T[mask])
        return out
