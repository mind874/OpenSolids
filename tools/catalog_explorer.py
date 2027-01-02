"""Build a self-contained browser for the reviewed package. No local database or server."""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import profile_catalog

import opensolids as osl
from opensolids._immutable import thaw
from opensolids._temperature import coordinate
from opensolids.api import _verify_contents
from opensolids.canonical_catalog import (
    AM_ROUTES,
    AMBIGUOUS,
    CANONICAL_MATERIALS_BY_ID,
    FAMILY_FITS,
    build_canonical_lookup,
)

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "tools/explorer"
OUTPUT = ROOT / "materials/explorer.html"
PRIORITIES = ROOT / "materials/priority_coverage.csv"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compact(row):
    return {k: v for k, v in row.items() if v not in ("", None, [], {})}


def reference_series(sources):
    for item in osl.search():
        summary = item.as_dict()
        detail = osl.describe(item.id)
        for key, prop in detail["properties"].items():
            model = osl.material(item.id).curve(key)
            source = model.source_ref
            info = source.as_dict()
            meta = info["metadata"]
            sources[source.source_id] = compact(
                {
                    "title": source.title,
                    "url": source.url_or_citation_id,
                    "authors": meta.get("authors", source.publisher),
                    "terms": source.license_notes,
                    "location": source.page_or_table,
                    "changes": meta.get("changes"),
                    "identity_note": meta.get("identity_note"),
                    "identity_url": meta.get("identity_url"),
                    "hash": meta["sha256"],
                    "basis": meta.get("sha256_basis"),
                }
            )
            metadata = prop["metadata"]
            record = compact(
                {
                    **{
                        name: summary[name]
                        for name in (
                            "id",
                            "condition_id",
                            "family",
                            "grade",
                            "route",
                            "process_variant",
                            "state",
                            "form",
                            "surface",
                            "orientation",
                        )
                    },
                    "property": key,
                    "unit": prop["units"],
                    "source": source.source_id,
                    "revision": item.data_revision,
                    "method": metadata.get("method", prop["model"]),
                    "details": detail["metadata"].get("details"),
                    "kind": "fit" if prop["temperatures_K"] is None else "point",
                    "definition": metadata.get("yield_definition"),
                    "scope": metadata.get("scope"),
                    "reference": prop["reference_temperature_K"],
                }
            )
            if record["kind"] == "fit":
                if metadata.get("edition_note"):
                    record["edition_note"] = metadata["edition_note"]
                record["domain"] = [prop["valid_T_min"], prop["valid_T_max"]]
                record["columns"] = metadata["source_fits"]
                record["chart"] = profile_catalog.fit_preview(item.id, key)
            else:
                record["rows"] = [
                    compact(
                        {
                            k: v
                            for k, v in row.items()
                            if k not in ("source_id", "condition_id")
                        }
                    )
                    for row in thaw(model.metadata["evidence"])
                ]
            yield record


def observed_series(sources, db):
    groups = defaultdict(list)
    for row in db.find():
        groups[
            row.pack_id, row.condition_id, row.source_id, row.property, row.method
        ].append(row)
    for (pack, cid, sid, key, method), rows in sorted(
        groups.items(), key=lambda item: tuple(x or "" for x in item[0])
    ):
        exemplar = rows[0]
        condition = exemplar.condition
        source = exemplar.source
        author = source.attribution
        sources[sid] = compact(
            {
                "title": source.title,
                "url": ("https://doi.org/" + source.doi if source.doi else source.url),
                "authors": author.get("authors", source.publisher),
                "hash": source.sha256,
                "basis": author.get("sha256_basis"),
                "terms": author.get("license", source.rights),
                "location": author.get("locator"),
                "changes": author.get("changes"),
                "license_url": author.get("license_url", source.rights_url),
            }
        )
        require(
            len({r.unit_SI for r in rows}) == 1, f"Mixed SI dimensions in {cid}.{key}"
        )
        results = []
        for item in sorted(
            rows, key=lambda r: (r.T_K is None, r.T_K, r.specimen_id or "", r.row_id)
        ):
            doc = item.as_dict()
            results.append(
                compact(
                    {
                        **doc["original"],
                        **{
                            k: doc[k]
                            for k in (
                                "row_id",
                                "unit_SI",
                                "value_SI",
                                "T_K",
                                "uncertainty_SI",
                                "basis",
                                "locator",
                                "statistic",
                                "specimen_id",
                                "notes",
                                "flags",
                                "holds",
                                "event_observed",
                                "life_unit",
                                "loading",
                                "history",
                                "transformations",
                                "reference_K",
                                "expansion_kind",
                            )
                        },
                        "temperature": doc["original"]["temperature"]
                        or item.temperature_kind,
                    }
                )
            )
        yield compact(
            {
                "id": cid,
                "family": condition.material,
                "grade": condition.grade,
                "route": condition.route,
                "form": condition.form,
                "state": condition.state,
                "orientation": condition.orientation,
                "details": condition.details,
                "property": key,
                "unit": exemplar.unit_SI,
                "source": sid,
                "revision": exemplar.revision,
                "method": method,
                "kind": "observation",
                "pack": pack,
                "rows": results,
            }
        )


def matrix():
    with PRIORITIES.open(encoding="utf-8") as file:
        return [
            {
                "family": r["family"],
                "route": r["route"],
                "property": r["property"],
                "status": r["status"],
                "references": int(r["reference_conditions"]),
                "referenceTemperatures": int(r["distinct_reference_temperatures"]),
                "observationTemperatures": int(r["distinct_unheld_temperatures"]),
                "heldOnlyTemperatures": int(r["distinct_held_only_temperatures"]),
                "unheldRT": int(r["unheld_room_temperature"]),
                "unheldUnknown": int(r["unheld_unknown_temperature"]),
                "observations": int(r["observations"]),
                "held": int(r["held"]),
            }
            for r in csv.DictReader(file)
        ]


def search_scopes():
    """Mirror explicit grade aliases and named RRR or NIST fits in the browser."""
    result = {}
    for name, key in build_canonical_lookup().items():
        spec = CANONICAL_MATERIALS_BY_ID[key]
        result[name] = compact(
            {
                "family": spec.family,
                "route": spec.route,
                "id": spec.id
                if spec.provider_id and spec.id not in FAMILY_FITS
                else None,
            }
        )
    return result


def temperature_coordinates(series):
    """Export exact lookups in each query scale. JS never rounds a request onto a row."""
    scales = {"degC": "degree_Celsius", "degF": "degree_Fahrenheit"}
    for group in series:
        if group["kind"] == "fit":
            group["domains"] = {
                "K": group["domain"],
                **{
                    unit: [coordinate(k, scale) for k in group["domain"]]
                    for unit, scale in scales.items()
                },
            }
            continue
        for row in group["rows"]:
            if row.get("T_K") is None:
                continue
            row["coordinates"] = {
                "K": row["T_K"],
                **{
                    unit: coordinate(
                        row["T_K"], scale, row["temperature"], row["temperature_unit"]
                    )
                    for unit, scale in scales.items()
                },
            }
        if group["kind"] == "point":
            # Match the uniqueness test in discrete_input for each supported scale.
            for unit in ("K", *scales):
                coordinates = [row["coordinates"][unit] for row in group["rows"]]
                require(
                    len(set(coordinates)) == len(coordinates),
                    f"Ambiguous {unit} coordinate",
                )


def payload():
    db = osl.observations.bundled()
    sources = {}
    refs = list(reference_series(sources))
    obs = list(observed_series(sources, db))
    temperature_coordinates(refs + obs)
    ids = [r["row_id"] for g in refs + obs for r in g.get("rows", [])]
    require(len(ids) == len(set(ids)), "Overlapping evidence")
    require(len(refs) == 130 and len(ids) == 460 + len(db), "Incomplete series")
    for source in sources.values():
        for key in ("url", "license_url", "identity_url"):
            if key in source:
                link = urlsplit(source[key])
                require(
                    link.scheme in ("https", "http") and bool(link.netloc),
                    "Unknown source protocol",
                )
    return {
        "version": osl.__version__,
        "receipt": _verify_contents(),
        "am_routes": sorted(AM_ROUTES),
        "search_scopes": search_scopes(),
        "ambiguous": dict(AMBIGUOUS),
        "matrix": matrix(),
        "gallery": profile_catalog.interactive(),
        "series": refs + obs,
        "sources": sources,
        "notice": (ROOT / "NOTICE.md").read_text(encoding="utf-8"),
    }


def render():
    html = (TEMPLATES / "index.html").read_text(encoding="utf-8")
    script = (TEMPLATES / "catalog.js").read_text(encoding="utf-8")
    style = (TEMPLATES / "catalog.css").read_text(encoding="utf-8")
    gallery = (TEMPLATES / "gallery.js").read_text(encoding="utf-8")
    if script.count("  // Gallery module") != 1:
        raise ValueError("Missing gallery hook")
    plots = (TEMPLATES / "plots.js").read_text(encoding="utf-8")
    tests = (TEMPLATES / "tests.js").read_text(encoding="utf-8")
    nominal = (TEMPLATES / "nominal.js").read_text(encoding="utf-8")
    engine = (TEMPLATES / "conditions.js").read_text(encoding="utf-8")
    script = script.replace(
        "  // Gallery module",
        engine + "\n" + plots + "\n" + tests + "\n" + nominal + "\n" + gallery + "\n",
    )
    style += "\n" + (TEMPLATES / "gallery.css").read_text(encoding="utf-8") + "\n"
    for name in ("surfaces", "finishes"):
        atlas = (ROOT / f"docs/assets/materials/{name}.jpg").read_bytes()
        marker = f"@@{name.upper()}@@"
        require(style.count(marker) == 1, f"Missing texture marker {marker}")
        style = style.replace(marker, base64.b64encode(atlas).decode("ascii"))
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode("ascii")
    data = json.dumps(
        payload(),
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    data = data.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    for mark, source in (
        (
            "@@ICON@@",
            base64.b64encode(profile_catalog.stripe_icon().encode()).decode("ascii"),
        ),
        ("@@WORDMARK@@", profile_catalog.artwork("wordmark")),
        ("@@CSP@@", digest),
        ("@@STYLE@@", style),
        ("@@SCRIPT@@", script),
        ("@@DATA@@", data),
    ):
        require(html.count(mark) == 1, f"Missing template marker {mark}")
        html = html.replace(mark, source)
    return html.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = render()
    pin = ROOT / "src" / "opensolids" / "_explorer_pin.py"
    expected = (
        "# Generated by tools/catalog_explorer.py from the offline HTML.\n"
        f'EXPLORER_SHA256 = "{hashlib.sha256(result).hexdigest()}"\n'
    ).encode("ascii")
    if args.check:
        require(OUTPUT.read_bytes() == result, "Regenerate the materials explorer")
        require(pin.read_bytes() == expected, "Stale material explorer pin")
    else:
        OUTPUT.write_bytes(result)
        pin.write_bytes(expected)
    print(
        f"Verified {OUTPUT.name} ({len(result):,} bytes, SHA-256 {hashlib.sha256(result).hexdigest()})"
    )


if __name__ == "__main__":
    main()
