"""Exact observations from two heats of wrought Type 316 stainless steel."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._steel_pin import STEEL_SHA256


def steel() -> Catalog:
    """Read the NASA CR-54151 observations, including the two held densities."""
    pack = _pack("_steel/steel.json", STEEL_SHA256)
    return _catalog(pack, STEEL_SHA256, "steel")


__all__ = ["steel"]
