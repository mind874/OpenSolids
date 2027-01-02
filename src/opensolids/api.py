from __future__ import annotations

from collections.abc import Iterable

from .material import EvaluationResult, Material
from .providers.base import Provider
from .registry import ProviderRegistry, default_registry
from .types import MaterialSummary
from .units import CANONICAL_UNITS, as_array_with_scalar_flag


def material(material_id: str, *, registry: ProviderRegistry | None = None) -> Material:
    """Select exactly one available condition. No search, fallback or proxy."""
    reg = registry if registry is not None else default_registry()
    return reg.material(material_id)


def evaluate(
    material_id: str,
    property_key: str,
    T,
    *,
    purpose: str,
    units: str | None = None,
    policy: str | None = None,
    T_ref=None,
    registry: ProviderRegistry | None = None,
) -> EvaluationResult:
    """Run a traceable reference calculation. Design allowables are unsupported."""
    return material(material_id, registry=registry).evaluate(
        property_key,
        T,
        purpose=purpose,
        units=units,
        policy=policy,
        T_ref=T_ref,
    )


def point(
    row_id: str,
    *,
    purpose: str,
    units: str | None = None,
    registry: ProviderRegistry | None = None,
) -> EvaluationResult:
    """Resolve an exact discrete reference row. Observation-only rows are never promoted."""
    reg = registry if registry is not None else default_registry()
    return reg.point(row_id, purpose=purpose, units=units)


def search(
    query: str = "",
    *,
    required_properties: Iterable[str] | None = None,
    temperature=None,
    include_provider_records: bool = False,
    include_unavailable: bool = False,
    family: str | None = None,
    grade: str | None = None,
    route: str | None = None,
    state: str | None = None,
    orientation: str | None = None,
    form: str | None = None,
    surface: str | None = None,
    condition_id: str | None = None,
    registry: ProviderRegistry | None = None,
) -> list[MaterialSummary]:
    """Find candidates by text and exact condition fields. Unavailable identities are opt-in."""
    reg = registry if registry is not None else default_registry()
    if isinstance(required_properties, str):
        required_properties = [required_properties]
    requested = tuple(required_properties) if required_properties is not None else ()
    if any(not isinstance(key, str) or not key for key in requested):
        raise TypeError("Property names must be nonempty strings")
    required = set(requested)
    unknown = required.difference(CANONICAL_UNITS)
    if unknown:
        raise ValueError(f"Unknown properties {sorted(unknown)}")
    hits = reg.search(
        query,
        include_provider_records=include_provider_records,
        include_unavailable=include_unavailable,
        family=family,
        grade=grade,
        route=route,
        state=state,
        orientation=orientation,
        form=form,
        surface=surface,
        condition_id=condition_id,
    )
    candidates = [hit for hit in hits if required.issubset(hit.property_coverage)]
    if temperature is None:
        return candidates
    if not required:
        raise ValueError("A temperature filter requires at least one property")
    temperatures, _ = as_array_with_scalar_flag(temperature)
    if not temperatures.size:
        raise ValueError("Supply at least one temperature")
    return [
        hit
        for hit in candidates
        if all(
            reg.material(hit.id).curve(key).supports(temperature) for key in required
        )
    ]


def list_providers(*, registry: ProviderRegistry | None = None) -> list[str]:
    reg = registry if registry is not None else default_registry()
    return reg.list_providers()


def list_material_ids(
    *,
    include_provider_records: bool = False,
    registry: ProviderRegistry | None = None,
) -> list[str]:
    """List resolvable identifiers only."""
    return sorted(
        hit.id
        for hit in search(
            include_provider_records=include_provider_records, registry=registry
        )
    )


def register_provider(
    provider: Provider, *, registry: ProviderRegistry | None = None
) -> None:
    reg = registry if registry is not None else default_registry()
    reg.register(provider)


def describe(material_id: str, *, registry: ProviderRegistry | None = None) -> dict:
    """Return a detached, JSON-compatible applicability and provenance summary."""
    from ._immutable import thaw

    mat = material(material_id, registry=registry)
    properties = {}
    for prop in mat.available_properties():
        curve = mat.curve(prop)
        properties[prop] = {
            "units": curve.units,
            "model": curve.model_type,
            "valid_T_min": curve.valid_T_min,
            "valid_T_max": curve.valid_T_max,
            "temperatures_K": thaw(curve.temperatures),
            "row_ids": [row["row_id"] for row in curve.metadata.get("evidence", ())],
            "reference_temperature_K": curve.reference_temperature,
            "source_id": curve.source_ref.source_id if curve.source_ref else None,
            "dependencies": list(curve.dependencies),
            "metadata": thaw(
                {
                    key: value
                    for key, value in curve.metadata.items()
                    if key != "evidence"
                }
            ),
        }
    return {
        "query": mat.query,
        "id": mat.id,
        "name": mat.name,
        "aliases": list(mat.aliases),
        "condition": mat.condition,
        "composition": mat.composition,
        "notes": mat.notes,
        "data_revision": mat.data_revision,
        "metadata": thaw(mat.metadata),
        "properties": properties,
        "sources": [item.as_dict() for item in mat.sources],
    }


def verify_installation() -> dict:
    """Verify packaged artifacts in a fresh isolated registry. No network calls."""
    from ._explorer import verified_explorer

    data = _verify_contents()
    return {**data, "explorer_sha256": verified_explorer()[1]}


def _verify_contents() -> dict:
    """Verify the data embedded in the explorer, without depending on its own hash."""
    from . import observations
    from ._conditions._catalog import build, receipt
    from ._lock_digest import DATA_LOCK_SHA256
    from ._profiles import verify_profiles
    from ._version import __version__
    from .providers._pack_io import verify_pack_ownership
    from .registry import bundled_registry

    verify_pack_ownership()
    reg = bundled_registry()
    packs = {}
    for key, provider in reg.providers.items():
        ids = provider.list_material_ids()
        records = [provider.get_material_record(mid) for mid in ids]
        curves = [c for r in records for c in r["properties"].values()]
        packs[key] = {
            "version": provider.version,
            "revision": provider.revision,
            "materials": len(ids),
            "sources": len(provider.source_lookup()),
            "properties": len(curves),
            "discrete_points": sum(
                len(c.get("metadata", {}).get("evidence", [])) for c in curves
            ),
        }
    from .validation import DataIntegrityError

    # Exercise the merge too. The individual digests cannot detect an ID
    # collision between two packs or a row exported in both evidence classes.
    catalog = observations.bundled()
    by_pack = {}
    for row in catalog.find():
        if row.row_id in reg._points:
            raise DataIntegrityError(f"Evidence exported twice {row.row_id}")
        summary = by_pack.setdefault(
            row.pack_id, {"records": 0, "held": 0, "revision": row.revision}
        )
        if row.revision != summary["revision"]:
            raise DataIntegrityError(f"Multiple revisions of {row.pack_id}")
        summary["records"] += 1
        summary["held"] += int(row.held)
    historical = verify_profiles(reg)
    current = build(reg)
    return {
        "code_version": __version__,
        "data_lock_sha256": DATA_LOCK_SHA256,
        "materials": len(reg.list_canonical_material_ids()),
        "providers": packs,
        "conditions": receipt(current),
        "profiles": {
            key: item.revision
            for key, item in current.items()
            if item.identity.properties
        },
        "historical_profiles": historical,
        "observations": by_pack,
        "observation_revision": catalog.revision,
        "observation_sources": len(catalog.sources),
        "observation_conditions": len(catalog.conditions),
    }
