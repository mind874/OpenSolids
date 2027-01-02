"""Forged 718 high-cycle tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

COLD_FATIGUE_SHA256 = "465df2087215a4a607457ccb706c8a395306f287fc5d62beac5d74116b1407a2"


def cold_fatigue() -> Catalog:
    """Return the cryogenic fatigue observations and ambient controls."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_cold_fatigue/cold_fatigue.json", COLD_FATIGUE_SHA256),
        COLD_FATIGUE_SHA256,
        "cold-fatigue",
    )


__all__ = ["cold_fatigue"]
