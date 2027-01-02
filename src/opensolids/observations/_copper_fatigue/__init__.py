"""CuCrZr cyclic tests and holds by heat treatment and loading mode."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

COPPER_FATIGUE_SHA256 = (
    "a9a86135ddc3a1ec2fc8a82bf570a9da78aea9468223f614480d8422a9a9361f"
)


def copper_fatigue() -> Catalog:
    """Separate zero-dose controls by load, strain, treatment and dwell."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_copper_fatigue/copper_fatigue.json", COPPER_FATIGUE_SHA256),
        COPPER_FATIGUE_SHA256,
        "copper-fatigue",
    )


__all__ = ["copper_fatigue"]
