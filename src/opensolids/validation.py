"""Validation shared by pack loaders, third-party providers and import tools."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterable, Mapping
from graphlib import CycleError, TopologicalSorter
from typing import Any

from ._immutable import freeze, thaw
from ._numeric import decimal_float
from .types import SourceRef
from .units import CANONICAL_UNITS

REQUIRED_MATERIAL_FIELDS = frozenset(("id", "name", "aliases", "sources", "properties"))
REQUIRED_CURVE_FIELDS = frozenset(("units", "valid_T_min", "valid_T_max", "model"))
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*(?::[A-Za-z0-9][A-Za-z0-9._-]*)*")


class DataIntegrityError(ValueError):
    """A data pack or provider cannot be activated safely."""


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise DataIntegrityError(f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def strict_json(data: str | bytes) -> Any:
    def reject(value: str) -> None:
        raise DataIntegrityError(f"Nonfinite JSON number {value}")

    def finite(value: str) -> float:
        if not math.isfinite(float(value)):
            reject(value)
        return decimal_float(value, "JSON number")

    try:
        return json.loads(
            data,
            object_pairs_hook=_unique_fields,
            parse_constant=reject,
            parse_float=finite,
        )
    except DataIntegrityError:
        raise
    except (ValueError, RecursionError) as exc:
        raise DataIntegrityError(f"Invalid JSON: {exc}") from exc


def identifier(value: Any) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise DataIntegrityError(f"Invalid identifier {value!r}")
    return value


def _strings(values: Any, label: str) -> None:
    if not isinstance(values, (tuple, list)) or any(
        not isinstance(s, str) or not s.strip() for s in values
    ):
        raise DataIntegrityError(f"{label} must be a list of nonempty strings")
    if len(set(values)) != len(values):
        raise DataIntegrityError(f"Duplicate entry in {label}")


def _text(record: Mapping, keys: Iterable[str]) -> None:
    for key in keys:
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise DataIntegrityError(f"Missing or blank {key!r}")


def _metadata(record: Mapping) -> Mapping:
    metadata = record.get("metadata", {})
    if not isinstance(metadata, Mapping):
        raise DataIntegrityError("Metadata must be a mapping")
    return metadata


def is_active(record: Mapping) -> bool:
    """An explicit hold at any level wins over any positive flag."""
    for item in (record, _metadata(record)):
        if type(item.get("active", True)) is not bool:
            raise DataIntegrityError("active must be true or false")
        if item.get("safe_for_numeric_extraction", True) is not True:
            return False
        if any(
            item.get(key, False) is not False
            for key in ("held", "withdrawn", "inactive")
        ):
            return False
        if not item.get("active", True) or item.get("hold_ids") or item.get("holds"):
            return False
        for name in ("review_status", "status"):
            status = item.get(name)
            if status is not None and status not in (
                "active",
                "reference",
                "reviewed",
                "approved",
            ):
                return False
    return True


def source_from_record(record: Mapping) -> SourceRef:
    if not isinstance(record, Mapping):
        raise DataIntegrityError("Source must be an object")
    identifier(record.get("source_id"))
    _text(record, ("title", "publisher", "url_or_citation_id", "retrieved_at"))
    for key in ("organization", "page_or_table", "license_notes", "extraction_method"):
        if record.get(key) is not None and not isinstance(record[key], str):
            raise DataIntegrityError(f"Invalid source field {key}")
    metadata = dict(_metadata(record))
    for key, value in record.items():
        if key in ("dependencies", "source_ids", "citation_id") or key.endswith(
            ("_source_id", "_source_ids")
        ):
            if key in metadata and value != metadata[key]:
                raise DataIntegrityError(f"Inconsistent {key}")
            metadata[key] = value
    if "source_id" in metadata and metadata["source_id"] != record["source_id"]:
        raise DataIntegrityError("Conflicting source identity")
    if not is_active(record):
        metadata["active"] = False
    return SourceRef(
        source_id=record["source_id"],
        title=record["title"],
        publisher=record["publisher"],
        organization=record.get("organization"),
        url_or_citation_id=record["url_or_citation_id"],
        license_notes=record.get("license_notes") or "",
        retrieved_at=record["retrieved_at"],
        page_or_table=record.get("page_or_table"),
        extraction_method=record.get("extraction_method") or "manual",
        metadata=metadata,
    )


def source_dependencies(metadata: Mapping) -> frozenset[str]:
    """Resolve the explicit graph and legacy stitched-source keys."""
    result = set()
    for name, value in metadata.items():
        if name in ("dependencies", "source_ids") or name.endswith("_source_ids"):
            _strings(value, name)
            result.update(identifier(sid) for sid in value)
        elif name.endswith("_source_id"):
            result.add(identifier(value))
    return frozenset(result)


def source_graph(sources: Mapping[str, SourceRef]) -> dict[str, frozenset[str]]:
    """Validate all upstreams before computing the transitive dependency set."""
    edges = {}
    for source_id, source in sources.items():
        if not isinstance(source, SourceRef) or source_id != source.source_id:
            raise DataIntegrityError(f"Source key mismatch for {source_id!r}")
        # Ledger labels may identify a paper outside the provider. They cannot
        # alias another source in the same graph and bypass its withdrawal.
        labels = source.metadata.get("ledger_ids", ())
        _strings(labels, "ledger_ids")
        for label in labels:
            if label != source_id and label in sources:
                raise DataIntegrityError(
                    f"Source {source_id} has a ledger ID shadowing {label}"
                )
        parents = source_dependencies(source.metadata)
        missing = parents.difference(sources)
        if missing:
            raise DataIntegrityError(
                f"Missing sources for {source_id}: {sorted(missing)}"
            )
        edges[source_id] = parents
    closure: dict[str, frozenset[str]] = {}
    try:
        for key in TopologicalSorter(edges).static_order():
            closure[key] = edges[key].union(*(closure[parent] for parent in edges[key]))
    except CycleError as error:
        raise DataIntegrityError(f"Source cycle {error.args[-1]}") from error
    return closure


def validate_curve_record(
    curve: Mapping[str, Any], *, property_key: str | None = None
) -> None:
    from .curve import validate_curve_spec

    if not isinstance(curve, Mapping) or not REQUIRED_CURVE_FIELDS.issubset(curve):
        raise DataIntegrityError("Incomplete curve record")
    if property_key is not None and property_key not in CANONICAL_UNITS:
        raise DataIntegrityError(f"Unknown property {property_key!r}")
    _metadata(curve)
    validate_curve_spec(thaw(curve), property_key=property_key)


_IDENTITY_FIELDS = (
    ("family",),
    ("grade",),
    ("condition_id",),
    ("route", "process"),
    ("process_variant",),
    ("orientation",),
    ("form", "product_form"),
    ("surface",),
    ("state", "heat_treatment"),
)


def _validate_identity(material: Mapping, curve: Mapping, source: SourceRef | None):
    if "evidence" in curve or "evidence" in material:
        raise DataIntegrityError("Place point evidence in discrete curve metadata")
    metadata = _metadata(curve)
    evidence = metadata.get("evidence", ())
    if not isinstance(evidence, (list, tuple)):
        raise DataIntegrityError("Curve evidence must be a list")
    if evidence and curve.get("model", {}).get("type") != "discrete":
        raise DataIntegrityError("Point evidence requires a discrete representation")
    if any(not isinstance(row, Mapping) for row in evidence):
        raise DataIntegrityError("Each point must be an evidence object")
    if any(not is_active(row) for row in evidence):
        raise DataIntegrityError("Held or inactive evidence")
    if any(
        source_dependencies(row) or source_dependencies(_metadata(row))
        for row in evidence
    ):
        raise DataIntegrityError("Declare shared upstream source IDs in curve metadata")
    if source_dependencies(curve):
        raise DataIntegrityError("Place curve dependencies in metadata")
    records = (
        material,
        curve,
        metadata,
        *evidence,
        *(_metadata(row) for row in evidence),
    )
    for names in _IDENTITY_FIELDS:
        values = [r[k] for r in records for k in names if r.get(k) is not None]
        if any(not isinstance(s, str) or not s.strip() for s in values):
            raise DataIntegrityError(f"Invalid {names[0]} label")
        if len(set(values)) > 1:
            raise DataIntegrityError(f"Contradictory {names[0]} labels")
    if source is not None:
        ledger_ids = source.metadata.get("ledger_ids", ())
        _strings(ledger_ids, "ledger_ids")
        allowed = {source.source_id, *ledger_ids}
        for row in (curve, metadata, *evidence, *(_metadata(row) for row in evidence)):
            if "source_id" in row and identifier(row["source_id"]) not in allowed:
                raise DataIntegrityError(
                    f"Evidence source mismatch for {source.source_id}"
                )


def validate_material_record(
    record: Mapping[str, Any], *, source_lookup: Mapping[str, SourceRef] | None = None
) -> None:
    """Check declared references even without a registry. Unsourced synthetic records
    are permitted here. Every activated provider curve must have a source.
    """
    if not isinstance(record, Mapping) or not REQUIRED_MATERIAL_FIELDS.issubset(record):
        raise DataIntegrityError("Incomplete material record")
    if not is_active(record):
        raise DataIntegrityError("Held or inactive material")
    freeze(record)
    identifier(record["id"])
    _text(record, ("name",))
    _strings(record["aliases"], "aliases")
    _strings(record["sources"], "sources")
    metadata = _metadata(record)
    if "evidence" in record or "evidence" in metadata:
        raise DataIntegrityError("Place point evidence in discrete curve metadata")
    if source_dependencies(record):
        raise DataIntegrityError("Place material dependencies in metadata")
    for fields in _IDENTITY_FIELDS:
        for name in fields:
            if name in record and record[name] != metadata.get(name):
                raise DataIntegrityError(f"Place material {name} in metadata")
    if metadata.get("representation") is not None:
        _text(metadata, ("representation",))
    for name in ("composition", "condition", "notes"):
        if record.get(name) is not None and not isinstance(record[name], str):
            raise DataIntegrityError(f"{name} must be text")
    density = record.get("density_ref")
    if density is not None and (
        type(density) not in (int, float) or not math.isfinite(density) or density <= 0
    ):
        raise DataIntegrityError("density_ref must be a positive finite SI density")
    declared = {identifier(key) for key in record["sources"]}
    if source_lookup is not None and not declared.issubset(source_lookup):
        raise DataIntegrityError(
            f"Missing material sources {sorted(declared.difference(source_lookup))}"
        )
    properties = record["properties"]
    if not isinstance(properties, Mapping) or not properties:
        raise DataIntegrityError("A material must have at least one property")
    used = set()
    for key, curve in properties.items():
        if not isinstance(key, str) or not isinstance(curve, Mapping):
            raise DataIntegrityError("Each property must be a named curve")
        source_id = curve.get("source_id")
        if source_id is not None:
            used.add(identifier(source_id))
        elif source_lookup is not None or declared:
            raise DataIntegrityError(f"Missing source for {record['id']}.{key}")
        used.update(source_dependencies(_metadata(curve)))
        if not is_active(curve):
            raise DataIntegrityError(f"Held or inactive curve {record['id']}.{key}")
        validate_curve_record(curve, property_key=key)
        _validate_identity(
            metadata,
            curve,
            source_lookup.get(source_id) if source_lookup is not None else None,
        )
    used.update(source_dependencies(_metadata(record)))
    if not used.issubset(declared):
        raise DataIntegrityError(f"Undeclared sources {sorted(used - declared)}")
    if declared - used and source_lookup is None:
        raise DataIntegrityError(f"Unresolved sources {sorted(declared - used)}")
