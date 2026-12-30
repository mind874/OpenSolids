"""Derived reference quantities on a common, continuous input domain."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache

import numpy as np
from scipy.integrate import quad

from .curve import PropertyCurve
from .models import DiscreteModel, PiecewiseModel, PolynomialModel, TabularModel
from .models._base import NumericModel
from .policies import _preflight
from .units import CANONICAL_UNITS
from .validation import _IDENTITY_FIELDS


@dataclass(frozen=True, slots=True, eq=False)
class _Diffusivity(NumericModel):
    curves: tuple[PropertyCurve, ...]
    density: float | None

    @property
    def domains(self):
        return tuple(c._domain() for c in self.curves)

    def _boundaries(self):
        return (
            super(_Diffusivity, self)
            ._boundaries()
            .union(*(c.model._boundaries() for c in self.curves))
        )

    def _eval(self, T):
        si = [c._values(T) * c._scale for c in self.curves]
        rho = self.density if len(si) == 2 else si[2]
        return si[0] / (rho * si[1])


def _knots(model):
    if isinstance(model, TabularModel):
        yield from model.T
    if isinstance(model, PiecewiseModel):
        for branch in model.branches:
            for point in (branch.condition.lower, branch.condition.upper):
                if point is not None:
                    yield point
            yield from _knots(branch.model)


@lru_cache(maxsize=32)
def _nodes(order):
    return np.polynomial.legendre.leggauss(order)


def _interior_model(model, lower, upper):
    """Select the owner of an open quadrature interval split at every join."""
    if not isinstance(model, PiecewiseModel):
        return model
    # Even the midpoint of adjacent float64s rounds to an endpoint. Pick the
    # branch once using an exact midpoint so no integration node can drift onto
    # the other side of a discontinuity.
    mid = (Fraction(float(lower)) + Fraction(float(upper))) / 2
    while isinstance(model, PiecewiseModel):
        branch = model._owners(np.array([mid], dtype=object)).item()
        model = model.branches[branch].model
    return model


def _integrate(curve, T, R):
    """Integrate each elementary interval once, accumulating outwards from R."""
    lo, hi = min(T.min(initial=R), R), max(T.max(initial=R), R)
    knots = [v for v in _knots(curve.model) if lo < v < hi]
    grid = np.unique(np.concatenate((T.ravel(), [R], knots)))
    widths = np.diff(grid)
    anchor = np.searchsorted(grid, R)
    if isinstance(curve.model, (PolynomialModel, TabularModel)):
        # An n-point Gauss rule is exact through degree 2n-1. Every table
        # segment is at most cubic and every knot is an integration boundary.
        order = (
            (len(curve.model.coefficients) + 1) // 2
            if isinstance(curve.model, PolynomialModel)
            else 2
        )
        nodes, weights = _nodes(order)
        areas = np.zeros_like(widths)
        for x, weight in zip(nodes, weights):
            samples = grid[:-1] + widths * ((1 + x) / 2)
            areas += weight * curve._values(samples) * curve._scale
        areas *= widths / 2
    else:

        def integrand(x, model):
            return model._checked_values(np.array([x])).item() * curve._scale

        areas = np.empty_like(widths)
        for i, (a, b) in enumerate(itertools.pairwise(grid)):
            model = _interior_model(curve.model, a, b)
            result = quad(
                integrand,
                a,
                b,
                args=(model,),
                epsabs=1e-15,
                epsrel=1e-11,
                full_output=1,
            )
            if len(result) != 3:
                raise ValueError("Thermal strain integration failed to converge")
            areas[i] = result[0]
    cumulative = np.zeros_like(grid)
    cumulative[:anchor] = -np.cumsum(areas[:anchor][::-1])[::-1]
    cumulative[anchor + 1 :] = np.cumsum(areas[anchor:])
    return cumulative[np.searchsorted(grid, T)]


@dataclass(frozen=True, slots=True, eq=False)
class _IntegratedStrain(NumericModel):
    alpha: PropertyCurve
    reference: float

    @property
    def domains(self):
        return (self.alpha._domain(),)

    def _boundaries(self):
        return self.alpha.model._boundaries().union({self.reference})

    def _strain(self, T, R):
        # A different reference must itself be in range under all policies.
        _preflight(np.array([R]), "raise", self.domains)
        result = _integrate(self.alpha, T, R)
        if self.alpha.reference_temperature is not None and R != self.reference:
            # alpha is normalized by length at the declared source reference.
            ratio = 1 + _integrate(self.alpha, np.array([R]), self.reference).item()
            if not np.isfinite(ratio) or ratio <= 0:
                raise ValueError("Invalid length ratio for thermal strain rebasing")
            result /= ratio
        if np.any(result <= -1):
            raise ValueError("Nonpositive length ratio in thermal strain")
        return result

    def _eval(self, T):
        return self._strain(T, self.reference)


def _common_interval(curves, prefix):
    mins = [getattr(c, f"{prefix}_T_min") for c in curves]
    maxs = [getattr(c, f"{prefix}_T_max") for c in curves]
    if None in mins or max(mins) > min(maxs):
        return None, None
    return max(mins), min(maxs)


def _derived(key, model, curves, material_metadata, extra=(), reference=None):
    if any(isinstance(c.model, DiscreteModel) for c in curves):
        return None
    shared = {"condition_id": None}
    for aliases in _IDENTITY_FIELDS:
        inherited = next(
            (
                material_metadata[k]
                for k in aliases
                if material_metadata.get(k) is not None
            ),
            None,
        )
        labels = {
            next(
                (c.metadata[k] for k in aliases if c.metadata.get(k) is not None),
                inherited,
            )
            for c in curves
        }
        # A specific route or state on only one operand does not establish
        # that its unspecified counterparts were tested in the same condition.
        if len(labels) > 1:
            return None
        value = labels.pop()
        if value is not None:
            shared[aliases[0]] = value
    lo, hi = _common_interval(curves, "valid")
    if lo is None:
        return None
    rlo, rhi = _common_interval(curves, "recommended")
    return PropertyCurve(
        property_key=key,
        units=CANONICAL_UNITS[key],
        model=model,
        model_type="derived",
        valid_T_min=lo,
        valid_T_max=hi,
        recommended_T_min=rlo,
        recommended_T_max=rhi,
        reference_temperature=reference,
        source_ref=None,
        _guard=curves[0]._guard,
        dependencies=tuple(c.property_key for c in curves) + extra,
        metadata={
            **shared,
            "formula": "k / (rho * cp)"
            if key == "diffusivity"
            else "integral(alpha dT)",
        },
    )


def derived_curves(curves, density_ref, material_metadata):
    if "diffusivity" not in curves and {"k", "cp"} <= curves.keys():
        inputs = (curves["k"], curves["cp"])
        if "rho" in curves:
            inputs += (curves["rho"],)
            yield _derived(
                "diffusivity", _Diffusivity(inputs, None), inputs, material_metadata
            )
        elif density_ref is not None:
            yield _derived(
                "diffusivity",
                _Diffusivity(inputs, density_ref),
                inputs,
                material_metadata,
                ("density_ref",),
            )

    if "eps_th" not in curves and "alpha" in curves:
        alpha = curves["alpha"]
        definition = alpha.metadata.get("alpha_definition")
        ref = alpha.reference_temperature
        if alpha.source_ref is None and definition is None:
            definition = "engineering_derivative"  # synthetic input convention
        if (
            definition != "engineering_derivative"
            or alpha.valid_T_min == alpha.valid_T_max
        ):
            return
        if ref is None and alpha.source_ref is not None:
            return
        if ref is not None and not alpha.valid_T_min <= ref <= alpha.valid_T_max:
            return
        reference = 293.15 if ref is None else ref
        yield _derived(
            "eps_th",
            _IntegratedStrain(alpha, reference),
            (alpha,),
            material_metadata,
            reference=reference,
        )
