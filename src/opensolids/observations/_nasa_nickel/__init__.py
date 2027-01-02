"""IN718 high-temperature stress rupture and in-phase thermal fatigue."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

NASA_NICKEL_SHA256 = "4eab58f3d02258ca92715894ddb9f91bd0f0a2cc244c118b2b36e6729da9ce6c"


def nasa_nickel() -> Catalog:
    """Return the two distinct conditions from NASA CR-198426."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_nasa_nickel/nasa_nickel.json", NASA_NICKEL_SHA256),
        NASA_NICKEL_SHA256,
        "nasa-nickel",
    )


__all__ = ["nasa_nickel"]
