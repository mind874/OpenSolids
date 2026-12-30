"""Versioned mapping from five reviewed TRC tables to stable provider IDs."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from .parser import properties_from_fits

ACCESSED = "2026-12-29"
EDITION = "nist-trc-cryogenics-" + ACCESSED
_ROOT = "https://trc.nist.gov/cryogenics/materials/"
_LICENSE = (
    "Source: National Institute of Standards and Technology (NIST), "
    "Cryogenic Material Properties. OpenSolids adapted equations to SI, bounded "
    f"their domains and assigned join ownership on {ACCESSED}. "
    "See https://www.nist.gov/open/license for the applicable terms."
)


@dataclass(frozen=True)
class Page:
    slug: str
    filename: str
    title: str
    url: str
    sha256: str
    name: str
    aliases: tuple[str, ...]
    condition: str | None = None
    revision: str | None = None


# These pins cover source columns before conversion to SI, never the page HTML.
PAGES = (
    Page(
        "stainless-steel-304",
        "nist_304",
        "304 Stainless (UNS S30400)",
        _ROOT + "304Stainless/304Stainless_rev.htm",
        "1c770aa4485faa522b6fef6070aaf7570e903a6e3f3ea27cd3fa6af5642d6ff2",
        "Stainless Steel 304",
        ("304 Stainless", "UNS S30400"),
    ),
    Page(
        "stainless-steel-316",
        "nist_316",
        "316 Stainless",
        _ROOT + "316Stainless/316Stainless_rev.htm",
        "382401031093d183450f601f285c156a4f7128ab3fcaa4df84729e658d31a659",
        "Stainless Steel 316",
        ("316 Stainless",),
    ),
    Page(
        "aluminum-6061-t6",
        "nist_6061",
        "6061-T6 Aluminum (UNS A96061)",
        _ROOT + "6061%20Aluminum/6061_T6Aluminum_rev.htm",
        "2d3839d382a796950ca9514e87f67151d9bcad77975475e89b79bf8b34381622",
        "Aluminum 6061-T6",
        ("AA6061-T6", "6061-T6"),
        "T6",
    ),
    Page(
        "inconel-718",
        "nist_in718",
        "Inconel 718 (UNS N107718)",
        _ROOT + "Iconel%20718/Inconel718_rev.htm",
        "2859372fa0e95fe552a13eaa13c91b86c244d6159fd26494497279f89ff90a42",
        "Inconel 718",
        ("IN718", "Alloy 718", "UNS N07718"),
    ),
    Page(
        "oxygen-free-copper",
        "nist_ofhc",
        "OFHC Copper (UNS C10100/C10200)",
        _ROOT + "OFHC%20Copper/OFHC_Copper_rev1.htm",
        "6c244f7379e73480ba8875c203f3abbaa5d5c377ae9435419305eb6a18565082",
        "Oxygen-Free Copper",
        ("OFHC Copper",),
        "OFHC",
        "02/03/2010",
    ),
)


def _record(page: Page, fits: list[dict], rrr: int | None) -> tuple[dict, dict]:
    slug, name, aliases, condition = (
        page.slug,
        page.name,
        list(page.aliases),
        page.condition,
    )
    if rrr is not None:
        slug += f"-rrr{rrr}"
        name += f" (RRR {rrr} conductivity)"
        aliases = [f"OFHC Copper RRR{rrr}"]
        condition = f"OFHC, RRR {rrr}"
    source_id = "nist-cryo-src:" + slug
    props = properties_from_fits(fits)
    for prop in props.values():
        prop["source_id"] = source_id

    notes = "NIST reference fits. Manufacturing route, orientation and lot unspecified."
    metadata = {
        "provider": "nist-cryo",
        "edition": EDITION,
        "revision": page.revision,
        "sha256": page.sha256,
        "sha256_basis": "Normalized source columns for the complete TRC page before SI conversion",
        "original_units": {f["property"]: f["unit"] for f in fits},
        "temperature_unit": "K",
        "disclaimer": (
            "Users are responsible for verifying accuracy, currency and suitability of "
            "NIST data and derived products. No certification or design allowable is implied."
        ),
    }
    if page.slug == "inconel-718":
        metadata["identity_note"] = (
            "The TRC heading reads N107718. The N07718 alias follows Special Metals, "
            "INCONEL alloy 718, p. 1."
        )
        metadata["identity_url"] = (
            "https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-718.pdf"
        )
    if page.slug == "oxygen-free-copper":
        notes += " Grouped OFHC source. No individual UNS assignment."
        if rrr is not None:
            metadata["rrr_value"] = rrr
        else:
            props["cp"]["metadata"]["edition_note"] = (
                "TRC coefficient d = -18.996. The 2000 paper, Table 2, has -18.99640. "
                "The intended precision is unresolved. This curve uses the TRC page."
            )
    material = {
        "id": "nist-cryo:" + slug,
        "name": name,
        "aliases": aliases,
        "composition": None,
        "condition": condition,
        "notes": notes,
        "sources": [source_id],
        "properties": props,
    }
    locator = ", ".join(
        f"{f['property']} table {f['table']} column {f['column']}" for f in fits
    )
    source = {
        "source_id": source_id,
        "title": page.title,
        "publisher": "NIST",
        "organization": "National Institute of Standards and Technology",
        "url_or_citation_id": page.url,
        "license_notes": _LICENSE,
        "retrieved_at": ACCESSED,
        "page_or_table": locator,
        "extraction_method": "reviewed equation transcription",
        "metadata": metadata,
    }
    return material, source


def records_from_parsed(parsed: dict) -> list[tuple[dict, dict]]:
    """Refuse unreviewed editions, including added, dropped or reordered columns."""
    page = next((p for p in PAGES if p.url == parsed["url"]), None)
    if (
        page is None
        or parsed["name"] != page.title
        or parsed.get("revision") != page.revision
    ):
        raise ValueError(f"Unreviewed NIST page, heading or revision: {parsed['url']}")
    fits = parsed["fits"]
    normalized = json.dumps(
        fits, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    if hashlib.sha256(normalized.encode()).hexdigest() != page.sha256:
        raise ValueError(
            f"NIST column values or layout differ from {EDITION}: {page.title}"
        )
    # Always compile the validated original columns, never a caller-supplied model.
    groups = {None: [f for f in fits if "rrr" not in f]}
    for fit in fits:
        if "rrr" in fit:
            groups[fit["rrr"]] = [fit]
    return [_record(page, cols, rrr) for rrr, cols in groups.items()]


def material_record_from_parsed(parsed: dict) -> tuple[dict, dict]:
    records = records_from_parsed(parsed)
    if len(records) != 1:
        raise ValueError("Page has multiple RRR variants. Use records_from_parsed().")
    return records[0]


def pack_files(records: list[tuple[dict, dict]]) -> dict[str, dict]:
    """Return deterministic release paths, shared by the offline and staging tools."""
    by_slug = {p.slug: p.filename for p in PAGES}
    files = {}
    for material, source in records:
        slug, _, rrr = material["id"].removeprefix("nist-cryo:").partition("-rrr")
        stem = by_slug[slug] + ("_rrr" + rrr if rrr else "")
        material_file = stem + ("_k" if rrr else "")
        if f"sources/{stem}.json" in files:
            raise ValueError("Duplicate NIST source")
        files[f"materials/{material_file}.json"] = material
        files[f"sources/{stem}.json"] = source
    files["manifest.json"] = {
        "provider": "nist-cryo",
        "version": "0.5.1",
        "schema_version": 1,
        "edition": EDITION,
        "record_counts": {"materials": len(records), "sources": len(records)},
        "license_notes": [_LICENSE],
    }
    return files


def encode_record(record: dict) -> bytes:
    return (
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode()
