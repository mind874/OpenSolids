"""Exact offline retrieval from bundled experiments or a trusted local research index."""

from pathlib import Path

from ._ambench import ambench
from ._bending import bending
from ._cold_fatigue import cold_fatigue
from ._compression import compression
from ._copper_fatigue import copper_fatigue
from ._creep import creep
from ._cryogenic import cryogenic
from ._cucrzr import cucrzr
from ._dlr_tension import dlr_tension
from ._elevated_aluminum import elevated_aluminum
from ._expansion import expansion
from ._graham import graham_king
from ._load import experimental, open_research, pilot
from ._low_temperature import low_temperature
from ._nasa_nickel import nasa_nickel
from ._nasa_rods import nasa_rods
from ._oliveira import oliveira
from ._pereira import pereira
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
from ._surface_tests import surface_tests
from ._tensile import tensile
from ._thermal import thermal
from ._thermomechanical import thermomechanical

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
    "cold_fatigue",
    "compression",
    "copper_fatigue",
    "creep",
    "cryogenic",
    "cucrzr",
    "dlr_tension",
    "elevated_aluminum",
    "expansion",
    "experimental",
    "graham_king",
    "low_temperature",
    "nasa_nickel",
    "nasa_rods",
    "oliveira",
    "open_research",
    "pereira",
    "pilot",
    "reports",
    "reversals",
    "reviewed_research",
    "service",
    "steel",
    "supplement",
    "surface_tests",
    "tensile",
    "thermal",
    "thermomechanical",
]


def reviewed_research(path: str | Path) -> Catalog:
    """Combine current pack reviews with the verified archive, once per stable ID."""
    from ._review import reconcile

    return reconcile(open_research(path), bundled())


def bundled() -> Catalog:
    """Search all bundled experiments. Matches keep their original pack and revision."""
    from dataclasses import replace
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
        thermomechanical(),
        low_temperature(),
        elevated_aluminum(),
        surface_tests(),
        copper_fatigue(),
        nasa_rods(),
        dlr_tension(),
        cold_fatigue(),
        nasa_nickel(),
    )
    digest = sha256("".join(p.revision for p in packs).encode()).hexdigest()

    def combine(attr):
        merged = {}
        for pack in packs:
            for key, record in getattr(pack, attr).items():
                if key in merged and (attr == "_rows" or merged[key] != record):
                    raise IntegrityError(f"Duplicate {attr} identifier {key}")
                if attr == "_rows":
                    # The same specimen can occur in several disjoint packs.
                    # Intern matching metadata without changing the row revision.
                    source = sources[record.source_id]
                    condition = conditions[record.condition_id]
                    if record.source is not source or record.condition is not condition:
                        record = replace(record, source=source, condition=condition)
                merged.setdefault(key, record)
        return MappingProxyType(dict(sorted(merged.items())))

    sources = combine("sources")
    conditions = combine("conditions")
    return Catalog(
        "bundled",
        digest,
        sources,
        conditions,
        tuple(link for pack in packs for link in pack.source_links),
        combine("_rows"),
    )
