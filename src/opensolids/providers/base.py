from __future__ import annotations

import hashlib
import importlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from threading import RLock
from types import MappingProxyType
from typing import Any, Protocol

from .._immutable import freeze, thaw
from .._version import __version__
from ..search import matches_query
from ..types import MaterialSummary, SourceRef
from ..validation import (
    DataIntegrityError,
    identifier,
    is_active,
    source_from_record,
    source_graph,
    validate_material_record,
)
from ._pack_io import PACKAGES, read_pack


class Provider(Protocol):
    name: str
    version: str

    def has_material(self, material_id: str) -> bool: ...
    def get_material_record(self, material_id: str) -> Mapping: ...
    def search(self, query: str) -> list[MaterialSummary]: ...
    def list_material_ids(self) -> list[str]: ...
    def source_lookup(self) -> Mapping[str, SourceRef]: ...


class WithdrawnError(KeyError):
    """An upstream source, material or pack was withdrawn after review."""


class _Withdrawals:
    """A monotonic ledger shared by every previously returned handle."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._reasons: dict[str, str] = {}

    def revoke(self, key: str, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Provide a reason for withdrawal")
        with self._lock:
            self._reasons.setdefault(key, reason)

    def check(self, ids) -> None:
        with self._lock:
            for key in ids:
                if key in self._reasons:
                    raise WithdrawnError(f"{key} withdrawn. {self._reasons[key]}")


def summarize(
    record, provider_name: str, revision: str, *, canonical_id=None, properties=None
) -> MaterialSummary:
    metadata = record.get("metadata", {})
    return MaterialSummary(
        id=record["id"],
        name=record["name"],
        provider=provider_name,
        aliases=tuple(record["aliases"]),
        condition=record.get("condition"),
        source_count=len(record["sources"]),
        canonical_id=canonical_id,
        property_coverage=tuple(
            sorted(record["properties"] if properties is None else properties)
        ),
        data_revision=revision,
        **{
            k: metadata.get(k)
            for k in (
                "family",
                "grade",
                "route",
                "process_variant",
                "state",
                "orientation",
                "form",
                "surface",
                "condition_id",
                "representation",
            )
        },
    )


@dataclass(frozen=True, slots=True)
class ProviderSnapshot:
    """Copy-on-registration keeps subsequent external provider edits out of queries."""

    name: str
    version: str
    revision: str
    _records: Mapping[str, Mapping]
    _sources: Mapping[str, SourceRef]
    _ancestors: Mapping[str, frozenset[str]]
    _withdrawals: _Withdrawals

    @classmethod
    def create(cls, name, version, materials, sources):
        if (
            ":" in identifier(name)
            or not isinstance(version, str)
            or not version.strip()
        ):
            raise DataIntegrityError("A provider needs a simple name and a version")
        if not isinstance(materials, Mapping) or not isinstance(sources, Mapping):
            raise DataIntegrityError("Provider materials and sources must be mappings")
        source_refs = {}
        for sid, source in sources.items():
            if not isinstance(source, SourceRef) or sid != source.source_id:
                raise DataIntegrityError(f"Invalid source key {sid!r}")
            source_refs[sid] = source_from_record(source.as_dict())
        ancestry = source_graph(source_refs)
        withdrawals = _Withdrawals()
        for sid, source in source_refs.items():
            if not is_active({"metadata": source.metadata}):
                withdrawals.revoke(sid, "Source is inactive or held")
        records = {}
        for key, item in materials.items():
            if (
                not isinstance(item, Mapping)
                or not identifier(key).startswith(f"{name}:")
                or key != item.get("id")
            ):
                raise DataIntegrityError(f"Provider {name!r} cannot supply {key!r}")
            if key in source_refs:
                raise DataIntegrityError(f"Source ID shadows material {key}")
            record = freeze(item)
            if not is_active(record):
                withdrawals.revoke(key, "Material is inactive or held")
            else:
                validate_material_record(record, source_lookup=source_refs)
            records[key] = record

        payload = {
            "name": name,
            "version": version,
            "materials": thaw(records),
            "sources": {k: v.as_dict() for k, v in source_refs.items()},
        }
        revision = hashlib.sha256(
            json.dumps(
                payload, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()
        ).hexdigest()
        return cls(
            name,
            version,
            revision,
            MappingProxyType(records),
            MappingProxyType(source_refs),
            MappingProxyType(ancestry),
            withdrawals,
        )

    def dependencies(self, material_id: str) -> tuple[str, ...]:
        record = self._records[material_id]
        sources = set(record.get("sources", ()))
        for sid in tuple(sources):
            sources.update(self._ancestors[sid])
        return tuple(sorted(sources))

    def check(self, material_id: str) -> None:
        self._withdrawals.check((self.name, material_id))
        self._withdrawals.check(self.dependencies(material_id))

    def has_material(self, material_id: str) -> bool:
        if material_id not in self._records:
            return False
        try:
            self.check(material_id)
        except WithdrawnError:
            return False
        return True

    def get_material_record(self, material_id: str) -> Mapping[str, Any]:
        self.check(material_id)
        return self._records[material_id]

    def list_material_ids(self) -> list[str]:
        return sorted(key for key in self._records if self.has_material(key))

    def source_lookup(self) -> Mapping[str, SourceRef]:
        out = {}
        for key, source in self._sources.items():
            try:
                self._withdrawals.check((self.name, key, *self._ancestors[key]))
            except WithdrawnError:
                continue
            out[key] = source
        return MappingProxyType(out)

    def search(self, query: str) -> list[MaterialSummary]:
        out = []
        for mid in self.list_material_ids():
            record = self.get_material_record(mid)
            if matches_query(
                query, record["name"], mid, record.get("condition"), *record["aliases"]
            ):
                out.append(summarize(record, self.name, self.revision))
        return out


class LocalDataPackProvider:
    """Read a packaged, pinned revision or an explicitly supplied local pack."""

    def __init__(
        self, *, name: str, version: str, package_name: str, fallback_path: Path
    ):
        self.name = name
        self.version = version
        self.package_name = package_name
        self.fallback_path = fallback_path
        self._lock = RLock()
        self._snapshot: ProviderSnapshot | None = None

    def _resolve_base_path(self) -> Path:
        try:
            module = importlib.import_module(self.package_name)
        except ModuleNotFoundError as error:
            if error.name != self.package_name:
                raise
            if not self.fallback_path.is_dir():
                raise DataIntegrityError(
                    f"Missing provider {self.package_name}"
                ) from error
            return self.fallback_path
        if not getattr(module, "__file__", None):
            raise DataIntegrityError(f"Cannot find data for {self.package_name}")
        if getattr(module, "__version__", self.version) != self.version:
            raise DataIntegrityError(
                f"Mismatched package version for {self.package_name}"
            )
        # Keep the package directory itself visible to the link check in read_payload.
        return Path(module.__file__).absolute().parent

    def snapshot(self) -> ProviderSnapshot:
        with self._lock:
            if self._snapshot is None:
                pinned = self.name in PACKAGES
                if pinned and (
                    self.version != __version__
                    or self.package_name != PACKAGES[self.name]
                ):
                    raise DataIntegrityError(f"Invalid built-in provider {self.name}")
                materials, sources = read_pack(
                    self._resolve_base_path(), self.name, self.version, pinned=pinned
                )
                self._snapshot = ProviderSnapshot.create(
                    self.name, self.version, materials, sources
                )
            return self._snapshot

    def has_material(self, material_id: str) -> bool:
        return self.snapshot().has_material(material_id)

    def get_material_record(self, material_id: str) -> Mapping[str, Any]:
        return self.snapshot().get_material_record(material_id)

    def list_material_ids(self) -> list[str]:
        return self.snapshot().list_material_ids()

    def source_lookup(self) -> Mapping[str, SourceRef]:
        return self.snapshot().source_lookup()

    def search(self, query: str) -> list[MaterialSummary]:
        return self.snapshot().search(query)


def snapshot_provider(provider: Provider) -> ProviderSnapshot:
    if isinstance(provider, (ProviderSnapshot, LocalDataPackProvider)):
        snapshot = (
            provider if isinstance(provider, ProviderSnapshot) else provider.snapshot()
        )
        if (
            not isinstance(snapshot, ProviderSnapshot)
            or snapshot.name != provider.name
            or snapshot.version != provider.version
            or not isinstance(snapshot._withdrawals, _Withdrawals)
        ):
            raise DataIntegrityError("Inconsistent provider snapshot")
        # Never trust a supplied digest, dependency closure, or read-only wrapper.
        # Rebuild the closure and digest from independent copies before publishing.
        checked = ProviderSnapshot.create(
            snapshot.name, snapshot.version, snapshot._records, snapshot._sources
        )
        if checked.revision != snapshot.revision:
            raise DataIntegrityError(f"Stale revision for provider {snapshot.name}")
        for key, reason in checked._withdrawals._reasons.items():
            snapshot._withdrawals.revoke(key, reason)
        result = replace(checked, _withdrawals=snapshot._withdrawals)
    else:
        keys = tuple(provider.list_material_ids())
        if len(keys) != len(set(keys)):
            raise DataIntegrityError(f"Duplicate material ID from {provider.name}")
        result = ProviderSnapshot.create(
            provider.name,
            provider.version,
            {k: provider.get_material_record(k) for k in keys},
            provider.source_lookup(),
        )
    if result.name in PACKAGES:
        from ._pack_io import data_lock

        lock = data_lock()["packs"][result.name]
        if result.revision != lock["revision"]:
            raise DataIntegrityError(
                f"Unexpected content for built-in provider {result.name}"
            )
    return result
