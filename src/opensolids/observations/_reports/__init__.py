"""Public technical report observations. No evaluation models or network access."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._report_pin import REPORTS_SHA256


def reports() -> Catalog:
    """Return the pinned ARL and NASA individual observations, including held rows."""
    pack = _pack("_reports/reports.json", REPORTS_SHA256)
    return _catalog(pack, REPORTS_SHA256, "reports")


__all__ = ["reports"]
