"""Tensile observations with unreported test temperatures."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

SUPPLEMENT_SHA256 = "30f772b0afac1c4c8662c3636f32098184e137e8cac5c8a29db196dc0a21b196"


def supplement() -> Catalog:
    """Open the bare 6061-T6511 and wire-fed copper results, including a direction hold."""
    from .._load import _catalog, _pack

    pack = _pack("_supplement/supplement.json", SUPPLEMENT_SHA256)
    return _catalog(pack, SUPPLEMENT_SHA256, "supplement")


__all__ = ["supplement"]
