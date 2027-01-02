"""NASA copper rods and HIP powder metallurgy specimens."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

NASA_RODS_SHA256 = "34922276fb3b2e9b46704da53809b40df97e0cb8c56677fca55e69aec0a4e262"


def nasa_rods() -> Catalog:
    """Return individually identified alloy and treatment groups."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_nasa_rods/nasa_rods.json", NASA_RODS_SHA256),
        NASA_RODS_SHA256,
        "nasa-rods",
    )


__all__ = ["nasa_rods"]
