"""OpenSolids. Offline material profiles, exact references and specimen-level observations."""

from . import observations
from ._coverage import coverage
from ._explorer import explore
from ._profiles import (
    Estimate,
    EstimateWarning,
    NoEstimateError,
    Profile,
    get,
    profiles,
)
from ._version import __version__
from .api import (
    describe,
    evaluate,
    list_material_ids,
    list_providers,
    material,
    point,
    register_provider,
    search,
    verify_installation,
)
from .material import EvaluationResult, Material
from .providers.base import WithdrawnError
from .registry import (
    AmbiguousMaterialError,
    MaterialUnavailableError,
    ProviderRegistry,
    default_registry,
)
from .types import MaterialSummary, SourceRef
from .validation import DataIntegrityError

__all__ = [
    "AmbiguousMaterialError",
    "DataIntegrityError",
    "Estimate",
    "EstimateWarning",
    "EvaluationResult",
    "Material",
    "MaterialSummary",
    "MaterialUnavailableError",
    "NoEstimateError",
    "Profile",
    "ProviderRegistry",
    "SourceRef",
    "WithdrawnError",
    "__version__",
    "coverage",
    "default_registry",
    "describe",
    "evaluate",
    "explore",
    "get",
    "list_material_ids",
    "list_providers",
    "material",
    "observations",
    "point",
    "profiles",
    "register_provider",
    "search",
    "verify_installation",
]
