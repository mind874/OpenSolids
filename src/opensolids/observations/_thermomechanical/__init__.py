"""Traceable heat-transfer and mechanical observations for additive alloys."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

THERMOMECHANICAL_SHA256 = (
    "f8e17d19d7825cfe246fe50c6df5092204191029703538779279e4cccec92c14"
)


def thermomechanical() -> Catalog:
    """Retrieve the source-specific rows, including held and derived records."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_thermomechanical/thermomechanical.json", THERMOMECHANICAL_SHA256),
        THERMOMECHANICAL_SHA256,
        "thermomechanical",
    )


__all__ = ["thermomechanical"]
