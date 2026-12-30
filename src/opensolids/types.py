from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, fields
from typing import Any

from ._immutable import freeze, thaw


@dataclass(frozen=True, slots=True)
class SourceRef:
    source_id: str
    title: str
    publisher: str
    organization: str | None
    url_or_citation_id: str
    license_notes: str
    retrieved_at: str
    page_or_table: str | None
    extraction_method: str
    metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.metadata, Mapping):
            raise TypeError("Source metadata must be a mapping")
        object.__setattr__(self, "metadata", freeze(self.metadata))

    def as_dict(self) -> dict[str, Any]:
        return {field.name: thaw(getattr(self, field.name)) for field in fields(self)}


@dataclass(frozen=True, slots=True)
class MaterialSummary:
    id: str
    name: str
    provider: str
    condition: str | None
    aliases: tuple[str, ...]
    canonical_id: str | None = None
    source_count: int = 0
    property_coverage: tuple[str, ...] = ()
    family: str | None = None
    grade: str | None = None
    route: str | None = None
    state: str | None = None
    orientation: str | None = None
    form: str | None = None
    surface: str | None = None
    condition_id: str | None = None
    representation: str | None = None
    unavailable_reason: str | None = None
    data_revision: str | None = None
    process_variant: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {field.name: thaw(getattr(self, field.name)) for field in fields(self)}
