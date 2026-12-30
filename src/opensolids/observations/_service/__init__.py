"""Individual tensile and creep results for two 316L conditions at 600 and 650 °C."""

from .._load import _catalog, _pack
from .._query import Catalog
from ._service_pin import SERVICE_SHA256


def service() -> Catalog:
    """Open the reviewed 316L tests from Ávila Calderón et al. with specimen histories."""
    return _catalog(
        _pack("_service/service.json", SERVICE_SHA256), SERVICE_SHA256, "service"
    )


__all__ = ["service"]
