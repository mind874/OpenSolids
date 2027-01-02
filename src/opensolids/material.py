from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, fields
from types import MappingProxyType
from typing import Any

import numpy as np

from ._immutable import freeze, thaw
from ._numeric import SnapshotArrays, number, readonly
from ._numeric_derived import derived_curves
from ._version import __version__
from .curve import PropertyCurve, curve_from_record
from .models import DiscreteModel
from .policies import validate_policy
from .types import SourceRef
from .units import CANONICAL_UNITS, conversion_factor, restore_scalar_if_needed
from .validation import _IDENTITY_FIELDS, is_active, source_dependencies


@dataclass(frozen=True, slots=True, eq=False)
class EvaluationResult(SnapshotArrays):
    """A snapshot of one successful reference calculation, including all inputs."""

    purpose: str
    query: str
    material_id: str
    property_key: str
    model_type: str
    value: float | np.ndarray
    units: str
    temperature_K: float | np.ndarray
    evaluated_temperature_K: float | np.ndarray
    reference_temperature_K: float | None
    policy: str
    clamped: bool | np.ndarray
    extrapolated: bool | np.ndarray
    dependencies: tuple[str, ...]
    sources: tuple[SourceRef, ...]
    provenance: Mapping[str, Any]
    evidence: tuple[Mapping[str, Any], ...]
    uncertainty: tuple[Mapping[str, Any] | None, ...] | None
    data_revision: str
    code_version: str = __version__

    @property
    def row_ids(self) -> tuple[str, ...]:
        return tuple(row["row_id"] for row in self.evidence)

    def as_dict(self) -> dict[str, Any]:
        """Return a detached JSON-ready result with arrays in original shape."""
        result = {}
        for f in fields(self):
            value = getattr(self, f.name)
            if f.name == "sources":
                result[f.name] = [s.as_dict() for s in value]
            elif isinstance(value, np.ndarray):
                result[f.name] = value.tolist()
            else:
                result[f.name] = thaw(value)
        result["row_ids"] = list(self.row_ids)
        return result


def _evidence(curve, temperatures, units):
    rows = curve.metadata.get("evidence")
    if not rows or not isinstance(curve.model, DiscreteModel):
        return (), None
    evidence = tuple(rows[i] for i in curve.model.indices(temperatures).ravel())
    scale = conversion_factor(CANONICAL_UNITS[curve.property_key], units)
    uncertainties = []
    for row in evidence:
        val = row.get("uncertainty_SI")
        if val is None:
            uncertainties.append(None)
        else:
            converted = float(val) * scale
            if not np.isfinite(converted) or (val and converted == 0):
                raise ValueError(f"Cannot represent uncertainty for {row['row_id']}")
            uncertainties.append(
                freeze(
                    {
                        "row_id": row["row_id"],
                        "value": converted,
                        "units": units,
                        "kind": row.get("uncertainty_kind"),
                        "reported": row.get("uncertainty"),
                    }
                )
            )
    return evidence, tuple(uncertainties) if any(uncertainties) else None


def _snapshot_digest(record, refs):
    payload = {"record": thaw(record), "sources": [ref.as_dict() for ref in refs]}
    data = json.dumps(payload, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(data.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True, eq=False)
class Material:
    id: str
    name: str
    aliases: tuple[str, ...]
    composition: str | None
    condition: str | None
    notes: str | None
    density_ref: float | None
    sources: tuple[SourceRef, ...]
    _properties: Mapping[str, Any] = field(repr=False)
    _source_lookup: Mapping[str, SourceRef] = field(repr=False)
    _curve_cache: Mapping[str, PropertyCurve] = field(repr=False)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    data_revision: str | None = None
    query: str | None = None
    _guard: Callable[[], None] | None = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        if not is_active({"metadata": self.metadata}):
            raise ValueError("Material is held or inactive")
        if "evidence" in self.metadata:
            raise ValueError("Place point evidence in discrete curve metadata")
        if self.density_ref is not None:
            density = number(self.density_ref, "density_ref")
            if density <= 0:
                raise ValueError("density_ref requires positive kg/m^3")
            object.__setattr__(self, "density_ref", density)
        if self.query is not None and not isinstance(self.query, str):
            raise ValueError("query requires a string")
        object.__setattr__(self, "aliases", tuple(self.aliases))
        object.__setattr__(self, "sources", tuple(self.sources))
        object.__setattr__(self, "metadata", freeze(self.metadata))
        object.__setattr__(self, "_properties", freeze(self._properties))
        object.__setattr__(
            self, "_source_lookup", MappingProxyType(dict(self._source_lookup))
        )
        curves = {
            key: curve_from_record(
                key,
                spec,
                self._source_lookup,
                guard=self._guard,
                _material_metadata=self.metadata,
            )
            for key, spec in self._properties.items()
        }
        for curve in derived_curves(curves, self.density_ref, self.metadata):
            if curve is not None:
                curves[curve.property_key] = curve
        object.__setattr__(self, "_curve_cache", MappingProxyType(curves))
        if self.data_revision is None:
            record = {
                k: getattr(self, k)
                for k in (
                    "id",
                    "name",
                    "aliases",
                    "composition",
                    "condition",
                    "notes",
                    "density_ref",
                    "metadata",
                    "_properties",
                )
            }
            ids = {source.source_id for source in self.sources}
            for curve in curves.values():
                if curve.source_ref is not None:
                    ids.add(curve.source_ref.source_id)
                ids.update(curve.metadata.get("upstream_source_ids", ()))
            refs = [self._source_lookup[sid] for sid in sorted(ids)]
            object.__setattr__(self, "data_revision", _snapshot_digest(record, refs))
        elif not isinstance(self.data_revision, str) or not self.data_revision.strip():
            raise ValueError("Invalid data revision")

    @classmethod
    def from_record(
        cls,
        record: Mapping,
        source_lookup: Mapping[str, SourceRef],
        *,
        data_revision: str | None = None,
        query: str | None = None,
        guard: Callable[[], None] | None = None,
    ) -> Material:
        if not isinstance(record, Mapping) or not is_active(record):
            raise ValueError("Material is held, inactive or malformed")
        metadata = record.get("metadata", {})
        if "evidence" in record:
            raise ValueError("Place point evidence in discrete curve metadata")
        if source_dependencies(record):
            raise ValueError("Place material dependencies in metadata")
        for group in _IDENTITY_FIELDS:
            for label in group:
                if label in record and record[label] != metadata.get(label):
                    raise ValueError(f"Place material {label} in metadata")
        source_ids = record.get("sources", ())
        aliases = record.get("aliases", ())
        if (
            not isinstance(source_ids, (list, tuple))
            or not isinstance(aliases, (list, tuple))
            or any(not isinstance(a, str) or not a.strip() for a in aliases)
        ):
            raise ValueError("Material aliases and sources must be sequences of names")
        properties = record.get("properties", {})
        if not isinstance(properties, Mapping) or any(
            not isinstance(spec, Mapping) for spec in properties.values()
        ):
            raise ValueError("Material properties must contain curve records")
        if source_ids and any(
            spec.get("source_id") not in source_ids for spec in properties.values()
        ):
            raise ValueError("Each attributed curve needs a declared source")
        if any(
            not isinstance(sid, str)
            or sid not in source_lookup
            or not isinstance(source_lookup[sid], SourceRef)
            or sid != source_lookup[sid].source_id
            or not is_active({"metadata": source_lookup[sid].metadata})
            for sid in source_ids
        ):
            raise ValueError("Material refers to unavailable sources")
        return cls(
            id=record["id"],
            name=record["name"],
            aliases=tuple(aliases),
            composition=record.get("composition"),
            condition=record.get("condition"),
            notes=record.get("notes"),
            density_ref=record.get("density_ref"),
            sources=tuple(source_lookup[sid] for sid in source_ids),
            metadata=record.get("metadata", {}),
            data_revision=data_revision,
            query=query,
            _properties=properties,
            _source_lookup=source_lookup,
            _curve_cache={},
            _guard=guard,
        )

    def _with_query(self, query: str) -> Material:
        """Retain an alias in the query trace without recompiling immutable curves."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query requires a string")
        result = copy.copy(self)
        object.__setattr__(result, "query", query)
        return result

    def available_properties(self) -> list[str]:
        if self._guard is not None:
            self._guard()
        return sorted(self._curve_cache)

    def check_coverage(
        self,
        temperature_range,
        properties=None,
        *,
        require_continuous=True,
        allow_proxies=False,
        models=(),
    ):
        """Inspect the exact bundled reference. A discrete table supports only its reported points."""
        from ._conditions import get
        from .registry import bundled_registry

        if self._guard is not None:
            self._guard()
        registry = bundled_registry()
        if self.id not in registry.list_canonical_material_ids():
            raise ValueError(
                "Coverage for this provider requires a reviewed condition binding"
            )
        original = registry.material(self.id)
        if (
            self.data_revision != original.data_revision
            or self._properties != original._properties
        ):
            raise ValueError("Unrecognized reference revision")
        return get("ref:" + self.id, interpolation="point").check_coverage(
            temperature_range,
            properties,
            require_continuous=require_continuous,
            allow_proxies=allow_proxies,
            models=models,
        )

    def _can_compute_diffusivity(self) -> bool:
        return "diffusivity" in self._curve_cache

    def curve(self, property_key: str) -> PropertyCurve:
        if self._guard is not None:
            self._guard()
        if property_key not in self._curve_cache:
            raise KeyError(f"Property not available for {self.id}: {property_key}")
        return self._curve_cache[property_key]

    def evaluate(
        self,
        property_key: str,
        T,
        *,
        purpose: str,
        units: str | None = None,
        policy: str | None = None,
        T_ref=None,
    ) -> EvaluationResult:
        if not isinstance(purpose, str) or purpose != "reference":
            raise ValueError(
                "Only purpose='reference' is supported. No design allowables."
            )
        curve = self.curve(property_key)
        policy = validate_policy(policy)
        target = curve.units if units is None else units
        value, original, adjusted, scalar, reference = curve._evaluate(
            T, policy, T_ref, target
        )
        clamped = original != adjusted
        extrapolated = (adjusted < curve.valid_T_min) | (adjusted > curve.valid_T_max)
        evidence, uncertainty = _evidence(curve, adjusted, target)
        sources = {}
        operands = {}
        for key in curve.dependencies or (property_key,):
            if key == "density_ref":
                operands[key] = {
                    "value": self.density_ref,
                    "units": "kg/m^3",
                    "basis": "constant",
                }
                continue
            operand = self._curve_cache[key]
            if operand.source_ref is not None:
                sources[operand.source_ref.source_id] = operand.source_ref
            for sid in operand.metadata.get("upstream_source_ids", ()):
                sources[sid] = self._source_lookup[sid]
            operands[key] = {
                "source_id": operand.source_ref.source_id
                if operand.source_ref
                else None,
                "model_type": operand.model_type,
                "interpolation": getattr(operand.model, "interpolation", None),
                "units": operand.units,
                "scale_to_SI": operand._scale,
                "reference_temperature_K": operand.reference_temperature,
                "valid_T_min": operand.valid_T_min,
                "valid_T_max": operand.valid_T_max,
                "recommended_T_min": operand.recommended_T_min,
                "recommended_T_max": operand.recommended_T_max,
                "extrapolation_T_min": operand.extrapolation_T_min,
                "extrapolation_T_max": operand.extrapolation_T_max,
                "metadata": {
                    k: v for k, v in operand.metadata.items() if k != "evidence"
                },
            }
        provenance = freeze(
            {
                "name": self.name,
                "condition": self.condition,
                "composition": self.composition,
                "notes": self.notes,
                "metadata": self.metadata,
                "valid_T_min": curve.valid_T_min,
                "valid_T_max": curve.valid_T_max,
                "native_reference_K": curve.reference_temperature,
                "rebased": reference != curve.reference_temperature,
                "formula": curve.metadata.get("formula"),
                "operands": operands,
                "native_units": curve.units,
                "scale_to_output": conversion_factor(curve.units, target),
                "temperature_input_unit": str(getattr(T, "units", "K")),
                "temperature_input_magnitude": (
                    np.asarray(T.magnitude, dtype=float).tolist()
                    if hasattr(T, "magnitude")
                    else None
                ),
                "reference_input_magnitude": (
                    np.asarray(T_ref.magnitude, dtype=float).tolist()
                    if hasattr(T_ref, "magnitude")
                    else None
                ),
                "reference_input_unit": None
                if T_ref is None
                else str(getattr(T_ref, "units", "K")),
            }
        )
        return EvaluationResult(
            purpose=purpose,
            query=self.query if self.query is not None else self.id,
            material_id=self.id,
            property_key=property_key,
            model_type=curve.model_type,
            value=value,
            units=target,
            policy=policy,
            reference_temperature_K=reference,
            temperature_K=restore_scalar_if_needed(original, scalar),
            evaluated_temperature_K=restore_scalar_if_needed(adjusted, scalar),
            clamped=bool(clamped.item()) if scalar else readonly(clamped),
            extrapolated=bool(extrapolated.item())
            if scalar
            else readonly(extrapolated),
            dependencies=curve.dependencies,
            sources=tuple(sources.values()),
            provenance=provenance,
            evidence=evidence,
            uncertainty=uncertainty,
            data_revision=self.data_revision,
        )

    def _eval(
        self,
        property_key: str,
        T,
        *,
        units: str | None = None,
        policy: str | None = None,
    ):
        return self.curve(property_key)(T, units=units, policy=policy)

    def k(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("k", T, units=units, policy=policy)

    def cp(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("cp", T, units=units, policy=policy)

    def rho(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("rho", T, units=units, policy=policy)

    def E(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("E", T, units=units, policy=policy)

    def nu(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("nu", T, units=units, policy=policy)

    def alpha(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("alpha", T, units=units, policy=policy)

    def sigma_y(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("sigma_y", T, units=units, policy=policy)

    def sigma_uts(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("sigma_uts", T, units=units, policy=policy)

    def diffusivity(self, T, *, units: str | None = None, policy: str | None = None):
        return self._eval("diffusivity", T, units=units, policy=policy)

    def eps_th(
        self, T, *, T_ref=None, units: str | None = None, policy: str | None = None
    ):
        return self.curve("eps_th")(T, T_ref=T_ref, units=units, policy=policy)
