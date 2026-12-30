"""Conservative metadata checks. A positive screen never activates a number."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

SAFE_DETERMINATION_TYPES = frozenset(
    {"PUBLIC_USE_PERMITTED", "GOV_PUBLIC_USE_PERMITTED"}
)


def citation_key(value: Any) -> str:
    key = str(value)
    if not re.fullmatch("[0-9]+", key):
        raise ValueError("A numeric NTRS citation ID is required")
    return key


def license_fields(citation: Mapping[str, Any]) -> dict[str, Any]:
    copyright_obj = citation.get("copyright")
    if not isinstance(copyright_obj, Mapping):
        copyright_obj = {}
    flags = [
        item["containsThirdPartyMaterial"]
        for item in (copyright_obj, citation)
        if "containsThirdPartyMaterial" in item
    ]
    # A positive flag always wins. Empty, missing, non-Boolean or conflicting
    # declarations cannot establish absence of third-party content.
    third_party = (
        True
        if any(x is True for x in flags)
        else (False if flags and all(x is False for x in flags) else None)
    )
    return {
        "determinationType": copyright_obj.get("determinationType"),
        "containsThirdPartyMaterial": third_party,
        "copyrightOwner": copyright_obj.get("owner"),
        "distribution": citation.get("distribution"),
        "disseminated": citation.get("disseminated"),
    }


def is_safe_for_numeric_extraction(citation: Mapping[str, Any]) -> bool:
    fields = license_fields(citation)
    return (
        isinstance(fields["determinationType"], str)
        and fields["determinationType"] in SAFE_DETERMINATION_TYPES
        and fields["containsThirdPartyMaterial"] is False
        and fields["distribution"] == "PUBLIC"
        and fields["disseminated"] == "DOCUMENT_AND_METADATA"
    )


def redistribution_entries(payload: Mapping) -> list[dict]:
    if not isinstance(payload, Mapping):
        raise TypeError("Invalid NTRS redistribution response")
    if (
        payload.get("error")
        or payload.get("errors")
        or payload.get("success", True) is not True
    ):
        raise ValueError("NTRS redistribution response indicates an error")
    if (
        "results" in payload
        and "citations" in payload
        and payload["results"] != payload["citations"]
    ):
        raise ValueError("Conflicting NTRS result sets")
    entries = payload.get("results", payload.get("citations"))
    if not isinstance(entries, list) or not all(
        isinstance(item, dict) for item in entries
    ):
        raise ValueError("Missing NTRS redistribution records")
    stats = payload.get("stats", {})
    if not isinstance(stats, Mapping):
        raise TypeError("Invalid NTRS redistribution statistics")
    for envelope in (payload, stats):
        total = envelope.get("total", len(entries))
        if isinstance(total, Mapping):
            if total.get("relation", "eq") != "eq":
                raise ValueError("NTRS redistribution total is only a bound")
            total = total.get("value")
        if (
            type(total) is not int
            or total != len(entries)
            or envelope.get("estimate", False) is not False
            or envelope.get("next")
            or envelope.get("hasMore")
            or envelope.get("nextPageToken")
        ):
            raise ValueError(
                "Incomplete NTRS redistribution response, review all pages"
            )
    return entries


def restricted_citations(payload: Mapping) -> frozenset[str]:
    restricted = set()
    for entry in redistribution_entries(payload):
        key = citation_key(entry.get("id", entry.get("citationId")))
        if "citationId" in entry and key != citation_key(entry["citationId"]):
            raise ValueError("Conflicting NTRS citation IDs")
        if (
            entry.get("disseminated") != "DOCUMENT_AND_METADATA"
            or entry.get("distribution") != "PUBLIC"
            or ("copyright" in entry or "containsThirdPartyMaterial" in entry)
            and not is_safe_for_numeric_extraction(entry)
        ):
            restricted.add(key)
    return frozenset(restricted)


def apply_redistributions(
    material_records: list[dict[str, Any]],
    redistribution_payload: Mapping[str, Any],
) -> list[str]:
    """Apply restrictions monotonically to detached, mutable staging records."""
    restricted = restricted_citations(redistribution_payload)
    updated_ids = []
    for record in material_records:
        mid = record.get("id", "")
        parts = mid.split(":")
        if (
            len(parts) >= 3
            and parts[0] == "ntrs"
            and parts[1] in restricted
            and record.get("active") is not False
        ):
            record["active"] = False
            record["notes"] = (
                (record.get("notes") or "") + " [Inactive due to redistribution]"
            ).strip()
            updated_ids.append(mid)
    return updated_ids
