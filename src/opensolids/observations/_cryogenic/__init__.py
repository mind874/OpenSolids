"""Printed AlSi10Mg and A6061-RAM2 at cryogenic temperatures. Process unknown."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._cryogenic_pin import CRYOGENIC_SHA256


def cryogenic() -> Catalog:
    """Open paired 20 K tensile results, 77 K axial strains and held conductivity fits."""
    return _catalog(
        _pack("_cryogenic/cryogenic.json", CRYOGENIC_SHA256),
        CRYOGENIC_SHA256,
        "cryogenic",
    )


__all__ = ["cryogenic"]
