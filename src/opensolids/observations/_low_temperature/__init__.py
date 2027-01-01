"""Cryogenic CuCrZr, IN718 and 316L data, with specimen and method distinctions."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

LOW_TEMPERATURE_SHA256 = (
    "c4d323d691c3a28da4a399c293bf098dbe84711e32b8630330138022d444ca03"
)


def low_temperature() -> Catalog:
    """Return source-specific cryogenic and companion ambient records, including holds."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_low_temperature/low_temperature.json", LOW_TEMPERATURE_SHA256),
        LOW_TEMPERATURE_SHA256,
        "low-temperature",
    )


__all__ = ["low_temperature"]
