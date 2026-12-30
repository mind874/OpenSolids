"""Linear expansion coefficients for thermally cycled LPBF GRCop coupons."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._expansion_pin import EXPANSION_SHA256


def expansion() -> Catalog:
    """Open the exact cycle averages. Provisional local slopes retain a hold."""
    return _catalog(
        _pack("_expansion/expansion.json", EXPANSION_SHA256),
        EXPANSION_SHA256,
        "expansion",
    )


__all__ = ["expansion"]
