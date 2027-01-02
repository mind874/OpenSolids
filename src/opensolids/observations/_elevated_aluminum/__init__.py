"""Allen (2012) 5083-H116 and 6061-T651 elevated-temperature tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

ELEVATED_ALUMINUM_SHA256 = (
    "d663731686009813c3597ed803e07f2ad75b1c77bb4c9941b06b3c26187347c2"
)


def elevated_aluminum() -> Catalog:
    """Load two temper-specific tensile panels and paired reductions of constant-load creep."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_elevated_aluminum/elevated_aluminum.json", ELEVATED_ALUMINUM_SHA256),
        ELEVATED_ALUMINUM_SHA256,
        "elevated-aluminum",
    )


__all__ = ["elevated_aluminum"]
