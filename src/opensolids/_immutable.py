"""Immutable snapshots of JSON-like records used at public boundaries."""

from __future__ import annotations

import math
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any


def freeze(value: Any) -> Any:
    """Copy recursively. A read-only view of a caller-owned dict is insufficient."""
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise TypeError("Record keys must be strings")
        return MappingProxyType({key: freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze(item) for item in value)
    if type(value) is float and not math.isfinite(value):
        raise ValueError("Record values must be finite")
    if value is None or type(value) in (str, bool, int, float):
        return value
    raise TypeError(f"Unsupported record value {type(value).__name__}")


def thaw(value: Any) -> Any:
    """Return an independent, JSON-serializable copy of a frozen record."""
    if isinstance(value, Mapping):
        return {key: thaw(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [thaw(item) for item in value]
    return value
