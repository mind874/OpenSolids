"""Exact offline retrieval from bundled experiments or a trusted local research index."""

from pathlib import Path

from ._ambench import ambench
from ._bending import bending
from ._compression import compression
from ._creep import creep
from ._cryogenic import cryogenic
from ._cucrzr import cucrzr
from ._expansion import expansion
from ._load import experimental, open_research, pilot
from ._query import (
    AmbiguousObservation,
    Catalog,
    ObservationNotFound,
    UnsupportedRequest,
)
from ._records import Candidate, Condition, Observation, Source
from ._reports import reports
from ._reversals import reversals
from ._service import service
from ._steel import steel
from ._storage import IntegrityError, ObservationError
from ._supplement import supplement
from ._tensile import tensile
from ._thermal import thermal

__all__ = [
    "AmbiguousObservation",
    "Candidate",
    "Catalog",
    "Condition",
    "IntegrityError",
    "Observation",
    "ObservationError",
    "ObservationNotFound",
    "Source",
    "UnsupportedRequest",
    "ambench",
    "bending",
    "bundled",
    "compression",
    "creep",
    "cryogenic",
    "cucrzr",
    "expansion",
    "experimental",
    "open_research",
    "pilot",
    "reports",
    "reversals",
    "reviewed_research",
    "service",
    "steel",
    "supplement",
    "tensile",
    "thermal",
]


def reviewed_research(path: str | Path) -> Catalog:
    """Combine current pack reviews with the verified archive, once per stable ID."""
    from ._review import reconcile

    return reconcile(open_research(path), bundled())


def bundled() -> Catalog:
    """Search all bundled experiments. Matches keep their original pack and revision."""
    from hashlib import sha256
    from types import MappingProxyType

    packs = (
        pilot(),
        experimental(),
        reports(),
        ambench(),
        steel(),
        thermal(),
        service(),
        supplement(),
        creep(),
        expansion(),
        cucrzr(),
        bending(),
        compression(),
        cryogenic(),
        reversals(),
        tensile(),
    )
    digest = sha256("".join(p.revision for p in packs).encode()).hexdigest()

    def combine(attr):
        merged = {}
        for pack in packs:
            for key, record in getattr(pack, attr).items():
                if key in merged and (attr == "_rows" or merged[key] != record):
                    raise IntegrityError(f"Duplicate {attr} identifier {key}")
                merged[key] = record
        return MappingProxyType(dict(sorted(merged.items())))

    return Catalog(
        "bundled",
        digest,
        combine("sources"),
        combine("conditions"),
        tuple(link for pack in packs for link in pack.source_links),
        combine("_rows"),
    )
