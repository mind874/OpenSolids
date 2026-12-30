"""Exact AM tensile records at their published temperatures and conditions."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._tensile_pin import TENSILE_SHA256


def tensile() -> Catalog:
    """Open the four-study AM tensile pack, including the disputed CuCrZr UTS rows."""
    return _catalog(
        _pack("_tensile/tensile.json", TENSILE_SHA256),
        TENSILE_SHA256,
        "tensile",
    )


__all__ = ["tensile"]
