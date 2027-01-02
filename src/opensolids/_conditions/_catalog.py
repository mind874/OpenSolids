"""Assemble condition-bound profiles. Never call the historical selector here."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache
from types import MappingProxyType

from .. import observations
from .._profiles import ENTRIES, _checked
from .._profiles._series import _VERIFY_REGISTRY
from ..registry import bundled_registry
from ..validation import DataIntegrityError
from . import (
    _6061,
    _alsi,
    _alsi_exposure,
    _bonds,
    _contacts,
    _copper_heat,
    _cucrzr,
    _ellis,
    _ellis_products,
    _eos,
    _grcop,
    _in718_heat,
    _joints,
    _nasa_copper,
    _nickel,
    _observations,
    _printed_copper,
    _process_tables,
    _references,
    _srm,
    _steel,
    _suppliers,
    _surface,
    _survey,
    _tables,
    _tensile,
    _transport,
    _waam,
    _zeng,
)
from ._dataset import Dataset
from ._identity import Condition, alloy_name, digest, enrich

CONTACT_KEYS = frozenset(("contact_conductance", "contact_resistance"))
BOND_KEYS = frozenset(
    (
        "joint_k",
        "joint_uts",
        "joint_yield_02",
        "joint_elongation",
        "joint_reduction_of_area",
        "joint_shear",
        "joint_E_compression",
        "joint_compressive_yield",
    )
)


@dataclass(frozen=True, slots=True)
class Entry:
    identity: Condition
    datasets: tuple[Dataset, ...]
    revision: str


def entry(info, datasets):
    """Validate compatibility without using string similarity, proximity or search."""
    if not all((info.id, info.alloy, info.route, info.state, info.compatibility)):
        raise DataIntegrityError(f"Incomplete condition {info.id}")
    if not info.sources:
        raise DataIntegrityError(f"No provenance {info.id}")
    for t in info.transitions:
        if not (
            t.event
            and t.locator
            and t.source in info.sources
            and 0 < t.minimum_K <= t.maximum_K < math.inf
        ):
            raise DataIntegrityError(f"Invalid phase event {info.id}")
    if info.kind in ("interface", "bonded_pair"):
        pair = dict(info.parameters)
        if info.kind == "interface" and len({s.key for s in datasets}) != 1:
            raise DataIntegrityError(
                f"One primary contact property required for {info.id}"
            )
        if not (pair.get("first") and pair.get("second")):
            raise DataIntegrityError(f"Incomplete interface pairing {info.id}")
    for s in datasets:
        if (s.key in BOND_KEYS) != (info.kind == "bonded_pair") or (
            s.key in CONTACT_KEYS
        ) != (info.kind == "interface"):
            raise DataIntegrityError(
                f"Incompatible bulk, contact or joint data {info.id}/{s.key}"
            )
        if s.owner != info.id or s.source.identifier not in info.sources or s.proxy:
            raise DataIntegrityError(f"Unbound source {info.id}")
        if info.kind not in ("composite", "interface") and (
            alloy_name(s.source.material) != info.alloy or s.source.route != info.route
        ):
            raise DataIntegrityError(f"Material mismatch {info.id}: {s.source}")
        # Reference IDs and observation IDs carry the original condition
        # descriptions even if a curated state spells them out differently.
        if (
            info.kind != "composite"
            and not (s.material_ids or s.row_ids)
            and s.source.condition != info.state
        ):
            raise DataIntegrityError(f"Condition mismatch {info.id}/{s.key}")
        if (
            s.temperatures
            and s.method != "point"
            and any(
                s.temperatures[0] < t.maximum_K and s.temperatures[-1] > t.minimum_K
                for t in info.transitions
            )
        ):
            raise DataIntegrityError(
                f"Continuous dataset crosses a reported phase event {info.id}/{s.key}"
            )
        if info.kind != "composite" and set(s.material_ids) - set(info.references):
            raise DataIntegrityError(f"Unreviewed reference {info.id}")
    # A gap needs separate segments. Multiple segments of a property must
    # remain disjoint, have one source and use a common reference length.
    for i, s in enumerate(datasets):
        for other in datasets[:i]:
            if s.key != other.key:
                continue
            if s.method == "nominal" or other.method == "nominal":
                if s.method == other.method:
                    raise DataIntegrityError(f"Duplicate nominal {info.id}/{s.key}")
                continue
            if (
                s.source != other.source
                or s.reference_K != other.reference_K
                or max(s.temperatures[0], other.temperatures[0])
                <= min(s.temperatures[-1], other.temperatures[-1])
            ):
                raise DataIntegrityError(f"Ambiguous dataset {info.id}/{s.key}")
    info = replace(
        info,
        properties=tuple(
            dict.fromkeys(
                k for s in datasets if s.temperatures for k in s.selection_keys
            )
        ),
        nominal_properties=tuple(
            dict.fromkeys(
                k for s in datasets if not s.temperatures for k in s.selection_keys
            )
        ),
    )
    hashes = [s.dataset_hash for s in datasets]
    if info.id in _ellis_products.RATE_FITS:
        hashes.append(_ellis_products.rate_revision(info.id))
    return Entry(
        info,
        tuple(datasets),
        digest([info.as_dict(), hashes]),
    )


def _inputs(db):
    # Extract reviewed tables, never the recipe's fallback order or its
    # ambient extensions. Multi-condition panel averages are not eligible.
    refs = {}
    obs = {}
    standalone = {}
    for spec in ENTRIES:
        for s in _checked(spec)._series:
            if s.material_ids:
                if len(s.material_ids) == 1:
                    refs.setdefault((s.material_ids[0], s.key), s)
            elif s.row_ids:
                ids = {db.get(uid).condition_id for group in s.row_ids for uid in group}
                if len(ids) == 1:
                    obs.setdefault((ids.pop(), s.key), s)
            else:
                pair = s.source.identifier, s.key
                prev = standalone.setdefault(pair, s)
                if (
                    prev.temperatures,
                    prev.values,
                    prev.coefficients,
                    prev.source,
                    prev.unit,
                    prev.reference_K,
                ) != (
                    s.temperatures,
                    s.values,
                    s.coefficients,
                    s.source,
                    s.unit,
                    s.reference_K,
                ):
                    raise DataIntegrityError(f"Split reused table {pair}")
    return refs, obs, standalone


def observation_digest(rows):
    """Bind every reviewed or held observation, including tests with no scalar table."""
    return digest(
        sorted((r.condition_id, r.row_id, r.pack_id, r.revision, r.held) for r in rows)
    )


def build(registry):
    catalog = {}
    db = observations.bundled()
    token = _VERIFY_REGISTRY.set(registry)

    def add(info, datasets):
        if info.id in catalog:
            raise DataIntegrityError(f"Duplicate material identity {info.id}")
        if info.observations:
            links = tuple(
                row for cid in info.observations for row in db.find(condition_id=cid)
            )
            if sum(r.held for r in links) != info.held:
                raise DataIntegrityError(f"Hold count mismatch for {info.id}")
            info = replace(info, observation_sha256=observation_digest(links))
        catalog[info.id] = entry(enrich(info), datasets)

    try:
        refs, obs, standalone = _inputs(db)
        observed = {i.id: (i, d) for i, d in _observations.entries(db, obs)}
        for info, datasets in _references.entries(registry, observed, refs):
            add(info, datasets)
        for info, datasets in observed.values():
            add(*_cucrzr.wire_supplement(info, datasets))
        for info, datasets in _tables.entries(standalone):
            add(info, datasets)
        for study in (
            _grcop,
            _nasa_copper,
            _alsi,
            _alsi_exposure,
            _cucrzr,
            _ellis,
            _ellis_products,
            _eos,
            _printed_copper,
            _process_tables,
            _copper_heat,
            _bonds,
            _contacts,
            _tensile,
            _steel,
            _surface,
            _suppliers,
            _survey,
            _in718_heat,
            _waam,
            _joints,
            _srm,
            _nickel,
            _6061,
            _transport,
            _zeng,
        ):
            for info, datasets in study.entries():
                add(info, datasets)
    finally:
        _VERIFY_REGISTRY.reset(token)
    for name, expected in (
        ("observations", db.conditions),
        ("references", registry.list_canonical_material_ids()),
    ):
        owned = [k for e in catalog.values() for k in getattr(e.identity, name)]
        if len(owned) != len(set(owned)) or set(owned) != set(expected):
            raise DataIntegrityError(f"Condition index does not partition {name}")
    owners = {}
    for key, e in catalog.items():
        if key.startswith("table:"):
            for d in e.datasets:
                old = (d.source.identifier, d.key)
                if owners.setdefault(old, key) != key:
                    raise DataIntegrityError(
                        f"Ambiguous historical property owner {old}"
                    )
    ordered = sorted(
        catalog.items(),
        key=lambda row: (row[1].identity.alloy, row[1].identity.route, row[0]),
    )
    return MappingProxyType(dict(ordered))


@lru_cache(maxsize=1)
def catalog():
    records = build(bundled_registry())
    receipt(records)
    return records


def receipt(index):
    """Fingerprint every identity, hold and bound dataset, including numerical methods."""
    from ._pin import CATALOG_SHA256

    sha256 = revision(index)
    if sha256 != CATALOG_SHA256:
        raise DataIntegrityError(
            "The installed condition inventory or numerical inputs changed since review"
        )
    return {
        "sha256": sha256,
        "identities": len(index),
        "numerical": sum(bool(e.identity.properties) for e in index.values()),
        "datasets": sum(len(e.datasets) for e in index.values()),
        "nominal": sum(
            d.method == "nominal" for e in index.values() for d in e.datasets
        ),
        "revisions": {key: value.revision for key, value in index.items()},
    }


def revision(index):
    return digest({k: v.revision for k, v in index.items()})
