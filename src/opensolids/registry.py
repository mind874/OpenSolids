"""Pinned, immutable provider records and an exact, revocable lookup index."""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from threading import RLock
from types import MappingProxyType
from typing import Any

from .canonical_catalog import (
    AMBIGUOUS,
    CANONICAL_MATERIALS_BY_ID,
    FAMILY_FITS,
    CanonicalMaterialSpec,
    build_canonical_lookup,
    condition_spec,
    normalize_lookup_key,
    route_matches,
)
from .material import Material
from .providers._pack_io import PACKAGES
from .providers.base import (
    Provider,
    ProviderSnapshot,
    WithdrawnError,
    snapshot_provider,
    summarize,
)
from .search import matches_query
from .types import MaterialSummary
from .validation import DataIntegrityError, source_dependencies


class MaterialUnavailableError(KeyError):
    """The identity exists but has no matching released condition."""

    def __init__(self, query: str, reason: str, *, canonical_id=None, candidates=()):
        self.query = query
        self.reason = reason
        self.canonical_id = canonical_id
        self.candidates = tuple(candidates)
        super().__init__(f"{query!r}. {reason}")


class AmbiguousMaterialError(MaterialUnavailableError):
    """Resolving the supplied name would require guessing a condition."""


def _make_material(
    provider: ProviderSnapshot,
    mid: str,
    spec: CanonicalMaterialSpec | None,
) -> tuple[Material, MaterialSummary]:
    record = provider.get_material_record(mid)
    data: dict[str, Any] = dict(record)
    canonical_id = spec.id if spec else None
    if spec:
        data.update(id=spec.id, name=spec.name, aliases=spec.aliases)
    metadata = dict(record.get("metadata", {}))
    if provider.name == "nist-cryo":
        identity = next(
            (s for s in CANONICAL_MATERIALS_BY_ID.values() if s.provider_id == mid),
            None,
        )
        if identity is None:
            raise DataIntegrityError(f"Unreviewed NIST identity {mid}")
        metadata.update(
            representation="fit", route="unspecified", family=identity.family
        )
        grade = {
            "SS304": "304",
            "SS316": "316",
            "IN718": "Inconel 718",
            "Al6061-T6": "6061",
        }.get(identity.family)
        if grade:
            metadata["grade"] = grade
    if spec:
        metadata.update(family=spec.family)
    metadata.update(
        source_provider=provider.name,
        source_material_id=mid,
        provider_version=provider.version,
        data_revision=provider.revision,
    )
    data["metadata"] = metadata
    data["sources"] = provider.dependencies(mid)

    def ancestors(raw: Mapping) -> list[str]:
        local = source_dependencies(raw.get("metadata", {})).union(
            source_dependencies(metadata)
        )
        parents = provider._ancestors[raw["source_id"]].union(local)
        return sorted(parents.union(*(provider._ancestors[sid] for sid in local)))

    data["properties"] = {
        key: {
            **raw,
            "metadata": {
                **raw.get("metadata", {}),
                "source_provider": provider.name,
                "source_material_id": mid,
                "upstream_source_ids": ancestors(raw),
            },
        }
        for key, raw in record["properties"].items()
    }
    sources = {k: provider._sources[k] for k in data["sources"]}
    material = Material.from_record(
        data,
        sources,
        data_revision=provider.revision,
        query=data["id"],
        guard=partial(provider.check, mid),
    )
    summary = summarize(
        data,
        "canonical" if spec else provider.name,
        provider.revision,
        canonical_id=canonical_id,
        properties=material.available_properties(),
    )
    return material, summary


class ProviderRegistry:
    """An isolated view. Adding a provider cannot replace any current selection."""

    def __init__(self, providers: Mapping[str, Provider] | None = None):
        self._lock = RLock()
        self._providers: dict[str, ProviderSnapshot] = {}
        self._specs = dict(CANONICAL_MATERIALS_BY_ID)
        self._lookup = build_canonical_lookup()
        self._entries: dict[str, tuple[Material, MaterialSummary]] = {}
        self._retired: dict[str, str] = {}
        self._points: dict[str, tuple[str, str, float]] = {}
        self._restricted_citations: set[str] = set()
        for key, value in (providers or {}).items():
            if key != value.name:
                raise DataIntegrityError(f"Provider key mismatch for {key!r}")
            self.register(value)

    @property
    def providers(self) -> Mapping[str, ProviderSnapshot]:
        with self._lock:
            return MappingProxyType(self._providers.copy())

    @property
    def canonical_specs(self) -> Mapping[str, CanonicalMaterialSpec]:
        with self._lock:
            return MappingProxyType(self._specs)

    @property
    def canonical_lookup(self) -> Mapping[str, str]:
        with self._lock:
            return MappingProxyType(self._lookup)

    def register(self, provider: Provider) -> None:
        # Prepare a complete new view before exposing any ID, even on failure.
        pack = snapshot_provider(provider)
        with self._lock:
            if pack.name in self._providers:
                raise DataIntegrityError(f"Duplicate provider {pack.name}")
            ids = set(pack._records).union(pack._sources)
            if pack.name in ids:
                raise DataIntegrityError("A source cannot shadow the provider name")
            for existing in self._providers.values():
                conflict = ids.intersection(
                    existing._records.keys()
                    | existing._sources.keys()
                    | {existing.name}
                )
                if conflict or pack.name in existing._sources:
                    raise DataIntegrityError(
                        f"Provider identity conflict {sorted(conflict)}"
                    )
            specs = self._specs.copy()
            active_ids = pack.list_material_ids()
            if pack.name in ("curated-public", "ntrs"):
                for key in active_ids:
                    spec = condition_spec(pack.get_material_record(key))
                    if spec.id in specs:
                        raise DataIntegrityError(f"Duplicate catalog ID {spec.id}")
                    specs[spec.id] = spec
            lookup = build_canonical_lookup(specs.values())
            for registered in (*self._providers.values(), pack):
                for identifier in (registered.name, *registered._sources):
                    if (
                        ":" not in identifier
                        and normalize_lookup_key(identifier) in lookup
                    ):
                        raise DataIntegrityError(
                            f"Identifier shadows public material identity {identifier!r}"
                        )
            entries = {}
            retired = self._retired.copy()
            if pack.name in PACKAGES:
                from .providers._pack_io import data_lock

                retired.update(data_lock()["packs"][pack.name]["retired"])
            for key in active_ids:
                if key in retired:
                    raise DataIntegrityError(f"Retired ID reintroduced {key}")
                entries[key] = _make_material(pack, key, None)
            for spec in specs.values():
                if spec.provider_id in entries:
                    entries[spec.id] = _make_material(pack, spec.provider_id, spec)
            # Check both registration orders. Third-party aliases must not start
            # advertising a second identity when another provider is added.
            seen: dict[str, str] = {}
            for registered in (*self._providers.values(), pack):
                if registered.name in PACKAGES:
                    continue
                for key in registered.list_material_ids():
                    for alias in registered.get_material_record(key)["aliases"]:
                        text = normalize_lookup_key(alias)
                        if (
                            ":" in text
                            or text in lookup
                            or text in AMBIGUOUS
                            or seen.setdefault(text, key) != key
                        ):
                            raise DataIntegrityError(
                                f"Conflicting provider alias {alias!r}"
                            )
            points: dict[str, tuple[str, str, float]] = {}
            for key in active_ids:
                for prop, curve in pack.get_material_record(key)["properties"].items():
                    for point in curve.get("metadata", {}).get("evidence", ()):
                        row_id = point["row_id"]
                        if row_id in points or row_id in self._points:
                            raise DataIntegrityError(
                                f"Duplicate evidence identifier {row_id!r}"
                            )
                        mid = (
                            pack.get_material_record(key)
                            .get("metadata", {})
                            .get("catalog_id", key)
                        )
                        points[row_id] = (
                            mid if pack.name in PACKAGES else key,
                            prop,
                            point["T_K"],
                        )
            for key in self._restricted_targets(pack):
                pack._withdrawals.revoke(key, "NTRS redistribution or rights review")
            self._entries.update(entries)
            self._points.update(points)
            self._providers[pack.name] = pack
            self._lookup = lookup
            self._specs = specs
            self._retired = retired

    def list_providers(self) -> list[str]:
        return sorted(self.providers)

    def list_canonical_material_ids(self) -> list[str]:
        return sorted(hit.id for hit in self.search(""))

    def resolve(self, material_id: str) -> tuple[ProviderSnapshot, Mapping]:
        """Only literal, provider-qualified IDs can take this path."""
        with self._lock:
            provider_name, separator, _ = material_id.partition(":")
            if not separator or provider_name not in self._providers:
                raise KeyError(f"Unknown provider ID {material_id!r}")
            if material_id in self._retired:
                raise WithdrawnError(self._retired[material_id])
            pack = self._providers[provider_name]
            return pack, pack.get_material_record(material_id)

    def _candidates(self, spec: CanonicalMaterialSpec) -> tuple[str, ...]:
        return tuple(
            sorted(
                item.id
                for item in self.search("", family=spec.family)
                if spec.route != "AM" or route_matches(item.route, "AM")
            )
        )

    def _resolve_canonical_id(self, material_id: str) -> str:
        key = normalize_lookup_key(material_id)
        if key in AMBIGUOUS:
            raise AmbiguousMaterialError(material_id, AMBIGUOUS[key])
        try:
            return self._lookup[key]
        except KeyError:
            raise KeyError(f"Unknown material {material_id!r}") from None

    def material(self, material_id: str) -> Material:
        if not isinstance(material_id, str):
            raise TypeError("A material ID must be a string")
        with self._lock:
            if ":" in material_id:
                self.resolve(material_id)
                key = material_id
            else:
                key = self._resolve_canonical_id(material_id)
                spec = self._specs[key]
                if not spec.provider_id:
                    candidates = self._candidates(spec)
                    error = (
                        AmbiguousMaterialError
                        if candidates
                        else MaterialUnavailableError
                    )
                    raise error(
                        material_id,
                        spec.reason,
                        canonical_id=key,
                        candidates=candidates,
                    )
                if key not in self._entries:
                    if spec.provider_id.partition(":")[0] in self._providers:
                        self.resolve(spec.provider_id)
                    raise MaterialUnavailableError(
                        material_id,
                        f"Required data {spec.provider_id} unavailable.",
                        canonical_id=key,
                    )
            material = self._entries[key][0]
            material._guard()
            if material_id != material.query:
                return material._with_query(material_id)
            return material

    def point(self, row_id: str, *, purpose: str, units: str | None = None):
        """Resolve one reviewed point without requiring a rounded temperature round-trip."""
        with self._lock:
            if row_id not in self._points:
                raise KeyError(
                    f"No reference point for {row_id!r}. Check observation records separately."
                )
            mid, prop, temperature = self._points[row_id]
            result = (
                self.material(mid)
                ._with_query(row_id)
                .evaluate(prop, temperature, purpose=purpose, units=units)
            )
            if result.row_ids != (row_id,):
                raise DataIntegrityError(f"Incorrect resolved row for {row_id}")
            return result

    def withdraw(self, identifier: str, *, reason: str) -> tuple[str, ...]:
        """Revoke a source, provider or material in this in-memory snapshot.

        Handles and registries sharing that provider snapshot observe the same
        withdrawal. A persistent withdrawal requires a replacement data lock.
        """
        with self._lock:
            if identifier in self._specs:
                identifier = self._specs[identifier].provider_id
            for provider in self._providers.values():
                if (
                    identifier in provider._sources
                    or identifier in provider._records
                    or identifier == provider.name
                ):
                    before = {
                        hit.id for hit in self.search("", include_provider_records=True)
                    }
                    provider._withdrawals.revoke(identifier, reason)
                    after = {
                        hit.id for hit in self.search("", include_provider_records=True)
                    }
                    return tuple(sorted(before - after))
            raise KeyError(f"Unknown withdrawal target {identifier!r}")

    def _restricted_targets(self, provider: ProviderSnapshot) -> set[str]:
        targets = set()
        for sid, source in provider._sources.items():
            if str(
                source.metadata.get("citation_id")
            ) in self._restricted_citations or (
                sid.startswith("ntrs-src:")
                and sid.split(":")[1] in self._restricted_citations
            ):
                targets.add(sid)
        for mid in provider._records:
            if (
                mid.startswith("ntrs:")
                and mid.split(":")[1] in self._restricted_citations
            ):
                targets.add(mid)
        return targets

    def apply_redistributions(self, payload: Mapping) -> tuple[str, ...]:
        """Revoke matching NTRS records including source dependencies and cached handles."""
        from .providers.ntrs_openapi.compliance import restricted_citations

        restricted = restricted_citations(payload)
        targets = set()
        with self._lock:
            self._restricted_citations.update(restricted)
            for provider in self._providers.values():
                targets.update(self._restricted_targets(provider))
            affected = set()
            for key in sorted(targets):
                affected.update(
                    self.withdraw(key, reason="NTRS redistribution or rights review")
                )
            return tuple(sorted(affected))

    def search(
        self,
        query: str,
        *,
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
    ) -> list[MaterialSummary]:
        filters = {
            "family": family,
            "grade": grade,
            "route": route,
            "state": state,
            "orientation": orientation,
            "form": form,
            "surface": surface,
            "condition_id": condition_id,
        }
        out: list[MaterialSummary] = []
        if not isinstance(query, str):
            raise TypeError("Search text must be a string")
        if (
            type(include_unavailable) is not bool
            or type(include_provider_records) is not bool
        ):
            raise TypeError("Search inclusion flags must be booleans")
        for name, value in filters.items():
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"Search filter {name} needs a nonempty string")

        def consider(hit: MaterialSummary):
            for field, target in filters.items():
                if target is not None:
                    actual = getattr(hit, field)
                    if field == "route":
                        if not route_matches(actual, target, hit.process_variant):
                            return
                    elif actual is None or actual.casefold() != target.casefold():
                        return
            if identity:
                if identity.family != hit.family:
                    return
                if identity.route == "AM" and not route_matches(hit.route, "AM"):
                    return
                if (
                    identity.provider_id
                    and identity.id not in FAMILY_FITS
                    and hit.id not in (identity.id, identity.provider_id)
                ):
                    return
                out.append(hit)
            elif matches_query(
                query,
                hit.name,
                hit.id,
                hit.condition,
                *hit.aliases,
                hit.family,
                hit.grade,
                hit.condition_id,
                hit.route,
                hit.process_variant,
                hit.state,
                hit.orientation,
                hit.form,
                hit.surface,
            ):
                out.append(hit)

        with self._lock:
            hint = (
                self._lookup.get(normalize_lookup_key(query))
                if query.strip() and ":" not in query
                else None
            )
            identity = self._specs.get(hint)
            for material, summary in self._entries.values():
                if not include_provider_records and summary.provider != "canonical":
                    continue
                try:
                    material._guard()
                except WithdrawnError:
                    continue
                consider(summary)
            if include_unavailable:
                for spec in self._specs.values():
                    if spec.provider_id is None:
                        consider(
                            MaterialSummary(
                                spec.id,
                                spec.name,
                                "canonical",
                                None,
                                spec.aliases,
                                canonical_id=spec.id,
                                family=spec.family,
                                route=spec.route,
                                unavailable_reason=spec.reason,
                            )
                        )
        return sorted(
            out, key=lambda item: (item.provider != "canonical", item.name, item.id)
        )


_DEFAULT_REGISTRY: ProviderRegistry | None = None
_DEFAULT_LOCK = RLock()


def bundled_registry() -> ProviderRegistry:
    """Re-read and validate every installed pack into a separate registry."""
    from .providers import (
        CuratedPublicProvider,
        MilHdbk5Provider,
        NISTCryoProvider,
        NTRSOpenAPIProvider,
    )

    reg = ProviderRegistry()
    for provider in (
        CuratedPublicProvider(),
        NISTCryoProvider(),
        NTRSOpenAPIProvider(),
        MilHdbk5Provider(),
    ):
        reg.register(provider)
    return reg


def default_registry() -> ProviderRegistry:
    global _DEFAULT_REGISTRY
    with _DEFAULT_LOCK:
        if _DEFAULT_REGISTRY is None:
            _DEFAULT_REGISTRY = bundled_registry()
        return _DEFAULT_REGISTRY
