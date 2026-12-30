"""Condition-specific AlSi10Mg thermal observations from Akwaboa et al."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._thermal_pin import THERMAL_SHA256


def thermal() -> Catalog:
    """Open the pinned thermal measurements and digitized results with their holds."""
    return _catalog(
        _pack("_thermal/thermal.json", THERMAL_SHA256), THERMAL_SHA256, "thermal"
    )


__all__ = ["thermal"]
