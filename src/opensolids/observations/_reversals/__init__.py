"""LPBF AlSi10Mg axial fatigue observations in reversals, including runouts."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._reversals_pin import REVERSALS_SHA256


def reversals() -> Catalog:
    """Open 72 AlSi10Mg specimen counts, including 19 right-censored runouts."""
    return _catalog(
        _pack("_reversals/reversals.json", REVERSALS_SHA256),
        REVERSALS_SHA256,
        "reversals",
    )


__all__ = ["reversals"]
