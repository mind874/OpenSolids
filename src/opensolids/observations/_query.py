"""Exact discovery and record retrieval, deliberately separate from material evaluation."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np
import pint

from .._immutable import freeze
from .._temperature import coordinate, input_scale
from ..units import as_array_with_scalar_flag
from ._records import Candidate, Condition, Observation, Source
from ._storage import ObservationError


class ObservationNotFound(ObservationError):
    """No reported result matches every supplied field."""


class AmbiguousObservation(ObservationError):
    """The request would silently choose among multiple observations."""

    def __init__(self, row_ids: tuple[str, ...]):
        self.row_ids = row_ids
        super().__init__(
            f"Matched {len(row_ids)} observations. Use discover() or specify a row ID."
        )


class UnsupportedRequest(ObservationError):
    """A measurement cannot establish an evaluation or design allowable."""


_CONDITION_KEYS = frozenset(
    {"material", "grade", "route", "state", "orientation", "form"}
)
_ROW_KEYS = frozenset(
    {
        "row_id",
        "pack_id",
        "source_id",
        "condition_id",
        "property",
        "locator",
        "specimen_id",
        "track",
        "statistic",
        "method",
        "basis",
        "life_unit",
        "expansion_kind",
        "review_status",
    }
)
_BOOLEAN_KEYS = frozenset({"held", "event_observed", "right_censored"})


@dataclass(frozen=True, slots=True)
class _ScaledTemperature:
    """Match the recorded setpoint in the requested scale, without rounding the query."""

    magnitude: float
    unit: str

    def matches(self, row, attr):
        kelvin = getattr(row, attr)
        if kelvin is None:
            return False
        # Recover the source decimal before conversion. For example, -423 °F
        # repeats in kelvin and its grouped 12-place value cannot round-trip.
        original = row.original
        if attr == "T_K":
            return self.magnitude == coordinate(
                kelvin, self.unit, original["temperature"], original["temperature_unit"]
            )
        return self.magnitude == coordinate(kelvin, self.unit)


def _temperature(value):
    if type(value) is str:
        if value not in ("unknown", "RT"):
            raise ObservationError(
                "Use numeric kelvin, an absolute Pint temperature, 'RT' or 'unknown'"
            )
        return "temperature_kind", value, value
    try:
        array, scalar = as_array_with_scalar_flag(value)
    except (ValueError, TypeError) as exc:
        raise ObservationError(str(exc)) from exc
    if not scalar:
        raise ObservationError("Observation lookup requires a single temperature")
    kelvin = float(array[0])
    if not isinstance(value, pint.Quantity):
        return "T_K", kelvin, kelvin

    magnitude = float(np.asarray(value.magnitude).item())
    unit = str(value.units)
    scale = input_scale(value)
    expected = _ScaledTemperature(magnitude, scale) if scale is not None else kelvin
    return "T_K", expected, {"magnitude": magnitude, "unit": unit}


def _filters(purpose, filters):
    query = {"purpose": purpose}
    needed = {}
    for key, value in filters.items():
        if key in ("temperature", "reference_temperature"):
            attr, expected, query[key] = _temperature(value)
            if key == "reference_temperature":
                if attr != "T_K":
                    raise ObservationError("Reference temperature must be numeric")
                attr = "reference_K"
            needed[attr] = expected
        elif key in _BOOLEAN_KEYS:
            if type(value) is not bool:
                raise ObservationError(f"{key} requires a boolean")
            needed[key] = query[key] = value
        elif key in _ROW_KEYS or key in _CONDITION_KEYS or key in ("hold_id", "flag"):
            if type(value) is not str or not value.strip():
                raise ObservationError(f"{key} requires a nonempty string")
            needed[key] = query[key] = value
        else:
            raise ObservationError(f"Unknown observation filter {key!r}")
    return needed, freeze(query)


def _matches(row, filters):
    for key, value in filters.items():
        if key == "hold_id":
            if value not in row.holds:
                return False
        elif key == "flag":
            if value not in row.flags:
                return False
        elif isinstance(value, _ScaledTemperature):
            if not value.matches(row, key):
                return False
        elif getattr(row.condition if key in _CONDITION_KEYS else row, key) != value:
            return False
    return True


@dataclass(frozen=True, slots=True)
class Catalog:
    """Read-only, offline snapshot of observations with exact, case-sensitive filters."""

    pack_id: str
    revision: str
    sources: Mapping[str, Source] = field(repr=False)
    conditions: Mapping[str, Condition] = field(repr=False)
    source_links: tuple[Mapping[str, str], ...] = field(repr=False)
    _rows: Mapping[str, Observation] = field(repr=False)

    def __len__(self) -> int:
        return len(self._rows)

    def _select(self, purpose, filters):
        needed, query = _filters(purpose, filters)
        if "row_id" in needed:
            row = self._rows.get(needed["row_id"])
            rows = () if row is None else (row,)
        else:
            rows = self._rows.values()
        return (row for row in rows if _matches(row, needed)), query

    def discover(self, **filters: Any) -> tuple[Candidate, ...]:
        """Group exact matches by source, condition and originating pack, without values."""
        matches, query = self._select("discovery", filters)
        groups = defaultdict(list)
        for row in matches:
            groups[row.source_id, row.condition_id, row.pack_id].append(row)
        return tuple(
            Candidate(
                pack_id=rows[0].pack_id,
                revision=rows[0].revision,
                query=query,
                source=self.sources[sid],
                condition=self.conditions[cid],
                properties=tuple(sorted({r.property for r in rows})),
                methods=tuple(sorted({r.method for r in rows if r.method})),
                temperatures_K=tuple(
                    sorted({r.T_K for r in rows if r.T_K is not None})
                ),
                room_temperature_count=sum(r.temperature_kind == "RT" for r in rows),
                unknown_temperature_count=sum(
                    r.temperature_kind == "unknown" for r in rows
                ),
                row_ids=tuple(r.row_id for r in rows),
                held_count=sum(r.held for r in rows),
            )
            for (sid, cid, _), rows in sorted(groups.items())
        )

    def find(self, **filters: Any) -> tuple[Observation, ...]:
        """Return all matching observations in stable ID order, including held records."""
        matches, query = self._select("observation", filters)
        return tuple(replace(row, query=query) for row in matches)

    def get(self, row_id: str | None = None, **filters: Any) -> Observation:
        """Return exactly one recorded result. No implicit selection or interpolation."""
        if row_id is not None:
            filters["row_id"] = row_id
        matches, query = self._select("observation", filters)
        results = tuple(matches)
        if not results:
            raise ObservationNotFound("No observation matches all supplied fields")
        if len(results) != 1:
            raise AmbiguousObservation(tuple(r.row_id for r in results))
        return replace(results[0], query=query)

    def evaluate(self, **filters: Any) -> None:
        """No evaluation models have been approved for the observation catalog."""
        raise UnsupportedRequest(
            "No approved model for evaluation or uninterrupted isothermal life"
        )

    def allowable(self, **filters: Any) -> None:
        """These records establish no design allowables."""
        raise UnsupportedRequest(
            "No authorized design allowable in this observation catalog"
        )
