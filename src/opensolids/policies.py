from __future__ import annotations

from typing import Literal, cast

import numpy as np

from ._numeric import affected, check_temperatures, number, real_array

Policy = Literal["clamp", "raise", "extrapolate"]
DEFAULT_POLICY: Policy = "raise"


def validate_policy(policy: str | None) -> Policy:
    if policy is None:
        return DEFAULT_POLICY
    if not isinstance(policy, str) or policy not in ("clamp", "raise", "extrapolate"):
        raise ValueError(f"Unknown out-of-range policy: {policy}")
    return cast(Policy, policy)


def _preflight(
    T: np.ndarray,
    policy: Policy,
    domains: tuple[tuple[str, float, float, bool], ...],
    extrapolation: tuple[float, float] | None = None,
) -> np.ndarray:
    """Resolve the entire request once against the common dependency domain."""
    lo = max(domain[1] for domain in domains)
    hi = min(domain[2] for domain in domains)
    if hi < lo:
        raise ValueError("Disjoint property domains")
    errors = []
    for name, lower, upper, positive in domains:
        if positive and np.any(T <= 0):
            errors.append(f"{name} requires T > 0 at {affected(T, T <= 0)}")
        if policy == "clamp" and lo < hi:
            continue
        if policy == "extrapolate" and extrapolation is not None:
            lower, upper = extrapolation
        bad = (T < lower) | (T > upper)
        if bad.any():
            errors.append(f"{name} outside [{lower}, {upper}] K at {affected(T, bad)}")
    if errors:
        raise ValueError("Temperature out of range: " + " | ".join(errors))
    return np.clip(T, lo, hi) if policy == "clamp" else T


def apply_temperature_policy(
    T: np.ndarray,
    valid_T_min: float,
    valid_T_max: float,
    policy: Policy = DEFAULT_POLICY,
) -> np.ndarray:
    """Apply bounds with no declared extrapolation interval."""
    arr = real_array(T, "Temperature")
    check_temperatures(arr)
    lo = number(valid_T_min, "valid_T_min", minimum=0)
    hi = number(valid_T_max, "valid_T_max", minimum=lo)
    return _preflight(arr, validate_policy(policy), (("temperature", lo, hi, False),))
