"""NIST AM Bench as-built IN625 cylinder tests, separate from tensile results."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._compression_pin import COMPRESSION_SHA256


def compression() -> Catalog:
    """Open the 57 published compression results for six LPBF IN625 specimens."""
    return _catalog(
        _pack("_compression/compression.json", COMPRESSION_SHA256),
        COMPRESSION_SHA256,
        "compression",
    )


__all__ = ["compression"]
