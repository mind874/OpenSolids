"""NIST LPBF IN718 rotating bending observations with censoring and provenance."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._bending_pin import BENDING_SHA256


def bending() -> Catalog:
    """Open 54 specimens, including 16 right-censored runouts and one count on hold."""
    return _catalog(
        _pack("_bending/bending.json", BENDING_SHA256), BENDING_SHA256, "bending"
    )


__all__ = ["bending"]
