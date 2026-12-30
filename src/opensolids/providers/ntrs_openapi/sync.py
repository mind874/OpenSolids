"""Stage NTRS metadata for human review without modifying installed provider files."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from ..._version import __version__
from .client import NTRSOpenAPIClient, _check_citation, _check_feed, _check_since
from .compliance import (
    citation_key,
    is_safe_for_numeric_extraction,
    license_fields,
)

if TYPE_CHECKING:
    from ...registry import ProviderRegistry


def _check_output(output_dir: Path) -> None:
    if output_dir.is_symlink() or (
        output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir()))
    ):
        raise ValueError("Choose an empty NTRS staging directory")


def sync_ntrs(
    output_dir: Path,
    *,
    since: str,
    curated_citation_ids: list[str] | None = None,
    client: NTRSOpenAPIClient | None = None,
    registry: ProviderRegistry | None = None,
) -> dict:
    _check_output(output_dir)
    _check_since(since)
    if curated_citation_ids is not None and not isinstance(
        curated_citation_ids, (list, tuple)
    ):
        raise ValueError("Supply NTRS citation IDs as a list")
    ids = [citation_key(x) for x in curated_citation_ids or ()]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate citation ID")
    ntrs = client if client is not None else NTRSOpenAPIClient()
    redistributions = ntrs.get_redistributions(since)
    # Apply the same checks to injected clients as to the built-in transport.
    checked, restricted_ids = _check_feed(redistributions)
    restricted = set(restricted_ids)
    if registry is not None:
        registry.apply_redistributions(redistributions)
    files = {}
    for cid in ids:
        citation = ntrs.get_citation(cid)
        _check_citation(citation, cid)
        safe = is_safe_for_numeric_extraction(citation)
        if not safe:
            restricted.add(cid)
            if registry is not None:
                registry.apply_redistributions(
                    {"results": [{"id": cid, "disseminated": "NONE"}]}
                )
        files[f"sources/ntrs-src__{cid}.json"] = {
            "source_id": f"ntrs-src:{cid}",
            "title": citation.get("title") or f"NASA NTRS Citation {cid}",
            "publisher": "NASA STI",
            "organization": "NASA",
            "url_or_citation_id": f"https://ntrs.nasa.gov/citations/{cid}",
            "license_notes": "Metadata only. Check rights and original edition before extracting numbers.",
            "retrieved_at": datetime.now(UTC).isoformat(),
            "extraction_method": "NTRS API",
            "metadata": {
                "citation_id": cid,
                "review_status": "staged",
                "safe_for_numeric_extraction": safe and cid not in restricted,
                "license": license_fields(citation),
            },
        }
    manifest = {
        "provider": "ntrs",
        "version": __version__,
        "status": "staged",
        "record_counts": {"materials": 0, "sources": len(ids)},
        "synced_since": since,
        "redistributions_checked": checked,
        "restricted_citation_ids": sorted(restricted),
    }
    files["withdrawals.json"] = {
        "results": [{"id": cid, "disseminated": "NONE"} for cid in sorted(restricted)]
    }
    files["manifest.json"] = manifest
    # Check every serialized record and the destination again after network I/O.
    # Keep confirmed restrictions in the supplied registry even if staging fails.
    payloads = {
        name: json.dumps(record, indent=2, allow_nan=False)
        for name, record in files.items()
    }
    _check_output(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "sources").mkdir()
    for name, payload in payloads.items():
        with (output_dir / name).open("x", encoding="utf-8") as fp:
            fp.write(payload)
    return manifest
