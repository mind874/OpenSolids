"""OpenSolids. Offline material profiles, exact references and specimen-level observations."""

from . import mechanics, observations
from ._conditions import (
    Condition,
    Dataset,
    Evidence,
    Profile,
    Reading,
    Step,
    conditions,
    get,
    profiles,
)
from ._conditions._coverage import check_coverage
from ._conditions._custom import composite, custom, table
from ._conditions._derived import Derived
from ._conditions._identity import Limit, Transition
from ._conditions._interface import interface
from ._conditions._snapshots import migration, restore
from ._conditions._solver import Property
from ._coverage import coverage
from ._explorer import explore
from ._profiles import (
    Estimate,
    EstimateWarning,
    NoEstimateError,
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
    "Condition",
    "DataIntegrityError",
    "Dataset",
    "Derived",
    "Estimate",
    "EstimateWarning",
    "EvaluationResult",
    "Evidence",
    "Limit",
    "Material",
    "MaterialSummary",
    "MaterialUnavailableError",
    "NoEstimateError",
    "Profile",
    "Property",
    "ProviderRegistry",
    "Reading",
    "SourceRef",
    "Step",
    "Transition",
    "WithdrawnError",
    "__version__",
    "check_coverage",
    "composite",
    "conditions",
    "coverage",
    "custom",
    "default_registry",
    "describe",
    "evaluate",
    "explore",
    "get",
    "interface",
    "list_material_ids",
    "list_providers",
    "material",
    "mechanics",
    "migration",
    "observations",
    "point",
    "profiles",
    "register_provider",
    "restore",
    "search",
    "table",
    "verify_installation",
]
