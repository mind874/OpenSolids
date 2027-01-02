"""Explicit physical relations. No automatic substitutions or uncertainty propagation."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from .._profiles._profile import NoEstimateError
from .._profiles._series import UNITS
from ..units import conversion_factor
from ._profile import Reading


@dataclass(frozen=True, slots=True)
class Derived:
    condition_id: str
    property_key: str
    value: float
    units: str
    temperature_K: float
    relation: str
    assumptions: tuple[str, ...]
    inputs: tuple[Reading, ...]
    method: str = "derived"
    design_allowable: bool = False
    slope_support: tuple[Reading, ...] = ()

    def as_dict(self):
        return asdict(self)


def _expansion(m, key, T, convention, side):
    if key == "alpha" and convention not in ("engineering", "logarithmic"):
        raise ValueError("Specify the engineering or logarithmic length convention")
    r = m.estimate("eps_th", T)
    ref = r.reference_K
    if ref is None:
        raise NoEstimateError("The length reference is unavailable")
    if r.value <= -1:
        raise ValueError("Nonpositive length")
    if key == "alpha_mean":
        if r.temperature_K == ref:
            raise NoEstimateError(
                "A mean coefficient requires a nonzero temperature span"
            )
        x = r.value / (r.temperature_K - ref)
        return (
            r,
            x,
            "eps_th / (T - T_ref)",
            (f"Strain per original length at {ref} K.",),
            (),
        )

    slope = m.derivative("eps_th", T, side=side)
    table = next(d for d in m.datasets if d.dataset_hash == r.dataset_hash)
    knots = table.temperatures
    direction = side
    support = ()
    if table.method in ("linear", "secant") and r.temperature_K in knots:
        i = knots.index(r.temperature_K)
        if direction is None:
            direction = "left" if i else "right"
        neighbor = knots[i - 1 if direction == "left" else i + 1]
        # At an exact knot the strain record alone would omit one slope endpoint.
        support = (m.estimate("eps_th", neighbor),)
    assumptions = (
        f"Differentiate the strain representation referenced to {ref} K.",
        f"Length convention: {convention}.",
    )
    if direction:
        assumptions += ("Derivative side: " + direction + ".",)
    if convention == "engineering":
        return r, slope, "d(eps_th)/dT", assumptions, support
    return r, slope / (1 + r.value), "d(eps_th)/dT / (1 + eps_th)", assumptions, support


def derive(m, key, T, units, isotropic, convention, side):
    if not isinstance(isotropic, bool):
        raise TypeError("isotropic must be a boolean")
    if m.identity.kind == "composite":
        raise ValueError("Derived properties require a single physical condition")
    if key != "alpha" and (convention is not None or side is not None):
        raise ValueError("Length convention and slope side apply only to derived alpha")
    if isotropic and key not in ("G", "K"):
        raise ValueError("The isotropic option applies only to G or K")
    support = ()
    if key in ("alpha", "alpha_mean"):
        r, x, formula, assumptions, support = _expansion(m, key, T, convention, side)
        inputs = (r,)
    elif key in ("G", "K"):
        if not isotropic:
            raise ValueError(
                "Explicitly assume homogeneous isotropic linear elasticity with isotropic=True"
            )
        E, nu = inputs = m.estimate("E", T), m.estimate("nu", T)
        assumptions = ("Homogeneous, isotropic static linear elasticity.",)
        if key == "G":
            formula = "E / (2 * (1 + nu))"
            x = E.value / (2 * (1 + nu.value))
        else:
            formula = "E / (3 * (1 - 2 * nu))"
            x = E.value / (3 * (1 - 2 * nu.value))
    elif key == "diffusivity":
        inputs = tuple(m.estimate(k, T) for k in ("k", "rho", "cp"))
        k, rho, cp = inputs
        assumptions = (
            "Common material state and effective volume basis, sensible heat only.",
        )
        formula = "k / (rho * cp)"
        x = k.value / (rho.value * cp.value)
    elif key in ("contact_resistance", "contact_conductance"):
        if m.identity.kind != "interface":
            raise NoEstimateError("Contact properties require a material pair")
        other = (
            "contact_resistance"
            if key == "contact_conductance"
            else "contact_conductance"
        )
        inputs = (m.estimate(other, T),)
        formula = "1 / " + other
        assumptions = ("Same reference area, temperature and interface state.",)
        x = 1 / inputs[0].value
    else:
        raise ValueError(
            "Choose G, K, diffusivity, alpha, alpha_mean, contact_conductance or contact_resistance"
        )
    if len({r.temperature_K for r in inputs}) != 1:
        raise NoEstimateError("No common evaluation temperature")
    target = UNITS[key] if units is None else units
    value = x * conversion_factor(UNITS[key], target)
    if not math.isfinite(value) or (value <= 0 and key not in ("alpha", "alpha_mean")):
        raise ValueError("Nonphysical derived value")
    return Derived(
        m.id,
        key,
        value,
        target,
        inputs[0].temperature_K,
        formula,
        assumptions,
        inputs,
        slope_support=support,
    )
