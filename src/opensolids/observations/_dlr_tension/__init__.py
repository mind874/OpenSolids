"""Discrete elevated-temperature DIC traces."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

DLR_TENSION_SHA256 = "b297462df0b5e17546bc782e9ca9c05e78af87a6eeec37dc0bc9a7f0727e5290"


def dlr_tension() -> Catalog:
    """Return the experimental tensile markers grouped by exposure."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_dlr_tension/dlr_tension.json", DLR_TENSION_SHA256),
        DLR_TENSION_SHA256,
        "dlr-tension",
    )


__all__ = ["dlr_tension"]
