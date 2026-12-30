"""Map one explicitly selected table to an inactive review record."""

from __future__ import annotations

from datetime import UTC, datetime

from ...units import CANONICAL_UNITS, convert_values
from ...validation import identifier, validate_curve_record


def make_material_record(
    *,
    revision: str,
    material_slug: str,
    material_name: str,
    condition: str,
    property_key: str,
    temperatures: list[float],
    values: list[float],
    units: str,
    basis: str,
    product_form: str | None,
    direction: str | None,
) -> tuple[dict, dict]:
    if ":" in identifier(revision) or ":" in identifier(material_slug):
        raise ValueError("Use a single revision and material slug")
    if any(
        not isinstance(label, str) or not label.strip()
        for label in (material_name, condition, basis)
    ):
        raise ValueError("Name, condition and reported basis must be explicit")
    if property_key not in CANONICAL_UNITS:
        raise ValueError(f"Unsupported property {property_key}")
    material_id = f"mil-hdbk-5:{revision}:{material_slug}"
    source_id = f"mil-hdbk-5-src:{revision}:{material_slug}"
    converted = convert_values(values, units, CANONICAL_UNITS[property_key])
    curve = {
        "units": CANONICAL_UNITS[property_key],
        "valid_T_min": min(temperatures),
        "valid_T_max": max(temperatures),
        "model": {
            "type": "discrete",
            "temperatures": temperatures,
            "values": converted.tolist(),
        },
        "source_id": source_id,
    }
    validate_curve_record(curve, property_key=property_key)
    curve["active"] = False
    material = {
        "id": material_id,
        "name": material_name,
        "aliases": [],
        "active": False,
        "condition": condition,
        "notes": "Staged for source, scope and rights review.",
        "sources": [source_id],
        "properties": {property_key: curve},
    }
    source = {
        "source_id": source_id,
        "title": f"MIL-HDBK-5{revision} material table for {material_name}",
        "publisher": "User-supplied document",
        "organization": None,
        "url_or_citation_id": f"MIL-HDBK-5{revision}",
        "license_notes": "Unverified distribution and data-use status. Local review only.",
        "retrieved_at": datetime.now(UTC).isoformat(),
        "extraction_method": "single user-selected two-column table",
        "metadata": {
            "revision": revision,
            "reported_basis": basis,
            "product_form": product_form,
            "direction": direction,
            "review_status": "staged",
            "original_units": units,
            "original_values": values,
        },
    }
    return material, source
