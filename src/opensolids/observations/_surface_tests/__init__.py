"""Infrared calibration data and coated panel test outcomes."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._query import Catalog

SURFACE_TESTS_SHA256 = (
    "dba44eec6e19b8c60b4d9a50bbacd9a2747b2c7b27188a0310a404e03af0899f"
)


def surface_tests() -> Catalog:
    """Preserve each heating history, surface state, and test geometry."""
    from .._load import _catalog, _pack

    return _catalog(
        _pack("_surface_tests/surface_tests.json", SURFACE_TESTS_SHA256),
        SURFACE_TESTS_SHA256,
        "surface-tests",
    )


__all__ = ["surface_tests"]
