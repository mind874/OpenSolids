"""Constant-load tensile creep observations on LPBF and EB-PBF IN718."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._creep_pin import CREEP_SHA256


def creep() -> Catalog:
    """Open twelve IN718 load cases with reported outcomes and review holds."""
    return _catalog(_pack("_creep/creep.json", CREEP_SHA256), CREEP_SHA256, "creep")


__all__ = ["creep"]
