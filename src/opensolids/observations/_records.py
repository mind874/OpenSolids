"""Immutable records. Keep reported numbers and author definitions beside SI values."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, fields
from typing import Any

from .._immutable import thaw
from .._version import __version__
from ._pins import MANIFEST_SHA256, PILOT_SHA256


class _Record:
    __slots__ = ()

    def as_dict(self) -> dict[str, Any]:
        """Return a detached, JSON-safe copy, including the source and any limitations."""
        result = {}
        for field in fields(self):
            value = getattr(self, field.name)
            result[field.name] = (
                value.as_dict() if isinstance(value, _Record) else thaw(value)
            )
        return result


@dataclass(frozen=True, slots=True)
class Source(_Record):
    """A file or page as cited in the ledger. A blank sha256 means unarchived."""

    source_id: str
    title: str
    year: str
    publisher: str
    doi: str
    url: str
    accessed: str
    rights: str
    rights_url: str
    sha256: str
    notes: str
    track: str
    attribution: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class Condition(_Record):
    """Exact condition labels. Material is the separated family used in discovery."""

    condition_id: str
    material: str
    reported_material: str
    grade: str
    route: str
    state: str
    orientation: str
    form: str
    details: str
    track: str


@dataclass(frozen=True, slots=True)
class _Result(_Record):
    query: Mapping[str, Any]
    pack_id: str
    revision: str
    source: Source
    condition: Condition
    software_version: str = __version__

    @property
    def research_manifest_sha256(self) -> str | None:
        """Only rows originating in the frozen research snapshot inherit its pin."""
        return (
            None
            if self.pack_id
            in {
                "elevated-aluminum",
                "surface-tests",
                "copper-fatigue",
                "nasa-rods",
                "dlr-tension",
                "cold-fatigue",
                "nasa-nickel",
                "thermomechanical",
                "low-temperature",
                "local-graham-king",
                "local-pereira",
                "local-oliveira",
            }
            or self.condition.track in {"report_extension", "supplement"}
            else MANIFEST_SHA256
        )

    @property
    def pilot_sha256(self) -> str | None:
        return PILOT_SHA256 if self.pack_id in {"bam-pilot", "local-research"} else None

    @property
    def source_id(self) -> str:
        return self.source.source_id

    @property
    def condition_id(self) -> str:
        return self.condition.condition_id

    def as_dict(self) -> dict[str, Any]:
        return {
            **_Record.as_dict(self),
            "source_id": self.source_id,
            "pilot_sha256": self.pilot_sha256,
            "research_manifest_sha256": self.research_manifest_sha256,
            "condition_id": self.condition_id,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class Candidate(_Result):
    """One source and condition, summarized over the matching rows only."""

    properties: tuple[str, ...]
    methods: tuple[str, ...]
    temperatures_K: tuple[float, ...]
    room_temperature_count: int
    unknown_temperature_count: int
    row_ids: tuple[str, ...]
    held_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Observation(_Result):
    """One observation or source result. Holds stay attached even to requested rows."""

    row_id: str
    track: str
    csv_row: int | None
    locator: str
    specimen_id: str | None
    property: str
    method: str | None
    basis: str
    statistic: str
    n: int | None
    original: Mapping[str, str]
    T_K: float | None
    temperature_kind: str
    value: float
    unit: str
    value_SI: float | None
    unit_SI: str
    uncertainty: float | None
    uncertainty_SI: float | None
    uncertainty_kind: str
    reference_K: float | None
    expansion_kind: str
    notes: str
    flags: tuple[str, ...]
    holds: Mapping[str, str]
    review_status: str
    loading: Mapping[str, str]
    life_unit: str | None
    event_observed: bool | None
    history: Mapping[str, Any]
    chemistry: Mapping[str, str | None]
    split_block: str
    dependencies: tuple[str, ...]
    support: tuple[Mapping[str, str], ...]
    transformations: tuple[str, ...]

    @property
    def held(self) -> bool:
        return bool(self.holds)

    @property
    def right_censored(self) -> bool | None:
        return None if self.event_observed is None else not self.event_observed

    def as_dict(self) -> dict[str, Any]:
        return {
            **_Result.as_dict(self),
            "held": self.held,
            "right_censored": self.right_censored,
        }
