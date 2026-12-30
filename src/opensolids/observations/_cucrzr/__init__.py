"""LPBF CuCrZr tensile, calorimetric and transport observations."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._pin import CUCRZR_SHA256


def cucrzr() -> Catalog:
    """Open the copper alloy study pack from Candela et al. and Xie et al."""
    return _catalog(
        _pack("_cucrzr/cucrzr.json", CUCRZR_SHA256), CUCRZR_SHA256, "cucrzr"
    )


__all__ = ["cucrzr"]
