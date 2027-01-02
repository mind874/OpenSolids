"""Export the exact provider and catalog inventories. Use --check to detect drift."""

from __future__ import annotations

import argparse
import csv
import io
import json
import runpy
from collections import defaultdict
from pathlib import Path

import opensolids as osl
from opensolids._conditions._identity import alloy_name
from opensolids._explorer import slug
from opensolids.providers._pack_io import data_lock

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "materials"


def to_csv(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def identity(hit):
    return {
        "material_id": hit.id,
        "name": hit.name,
        "condition": hit.condition,
        "properties": ",".join(hit.property_coverage),
        "aliases": "|".join(hit.aliases),
        "family": hit.family,
        "grade": hit.grade,
        "route": hit.route,
        "process_variant": hit.process_variant,
        "orientation": hit.orientation,
        "form": hit.form,
        "surface": hit.surface,
        "condition_id": hit.condition_id,
        "representation": hit.representation,
        "revision": hit.data_revision,
    }


def profile_sources():
    """One row per condition and source segment, including unlocated statements."""
    for c in osl.conditions():
        name = c.id
        data = osl.get(name).describe()
        for index, series in enumerate(data["series"], start=1):
            src = series["source"]
            method = series["method"]
            grid = series["temperatures"]
            interval = method not in ("point", "nominal")
            yield {
                "profile": name,
                "process": data["process"],
                "property": series["key"],
                "series_number": index,
                "source": src["identifier"],
                "source_material": src["material"],
                "source_route": src["route"],
                "condition": src["condition"],
                "test_method": src["test_method"],
                "origin": series["origin"],
                "proxy_reason": series["proxy"],
                "method": method,
                "unit": series["output_unit"],
                "native_unit": series["unit"],
                "support": series["support"],
                "lower_K": grid[0] if interval else None,
                "upper_K": grid[-1] if interval else None,
                "table_temperatures_K": "|".join(map(str, grid))
                if method in ("point", "linear", "secant")
                else "",
                "basis": "|".join(dict.fromkeys(series["input_basis"])),
                "numerical_hash": series["numerical_hash"],
                "dataset_hash": series["dataset_hash"],
                "doi": series["doi"],
                "citation": series["citation"],
                "source_sha256": series["source_sha256"],
                "source_hash_basis": series["source_hash_basis"],
                "license_notes": series["rights"],
                "terms_url": series["rights_url"],
                "reference_K": series["reference_K"],
                "breakpoints_K": "|".join(map(str, series["breakpoints_K"])),
                "source_url": src["url"],
                "locator": src["locator"],
                "source_notes": src["notes"],
                "material_ids": "|".join(series["material_ids"]),
                "row_ids_by_temperature": json.dumps(
                    series["row_ids"], separators=(",", ":")
                )
                if series["row_ids"]
                else "",
                "profile_revision": data["revision"],
                "series_revision": series["revision"],
                "code_version": data["code_version"],
            }


def priority_coverage():
    """Keep the 12 requested scopes distinct from unqualified family searches."""
    for group, families in (
        (
            "AM",
            ("IN718", "IN625", "CuCrZr", "AlSi10Mg", "SS316L", "GRCop-42", "GRCop-84"),
        ),
        ("wrought", ("C101", "C110", "SS316", "Al6061-T6", "Al6061-T6511")),
    ):
        for family in families:
            report = osl.coverage(family, route=group)["properties"]
            for prop in (
                "k",
                "cp",
                "rho",
                "diffusivity",
                "alpha",
                "eps_th",
                "E",
                "nu",
                "sigma_y",
                "sigma_uts",
            ):
                entry = report[prop]
                raw = entry["observations"]
                grid = entry["reference_grid"]
                yield {
                    "family": family,
                    "route": group,
                    "property": prop,
                    "status": entry["status"],
                    "reference_conditions": len(entry["support"]),
                    "exact_points": sum(
                        len(item["temperatures_K"] or ()) for item in entry["support"]
                    ),
                    "continuous_fits": grid["continuous_fits"],
                    "observations": raw["total"],
                    "held": raw["held_total"],
                    "room_temperature": raw["room_temperature"],
                    "unknown_temperature": raw["unknown_temperature"],
                    "model_ids": "|".join(entry["reference_ids"]),
                    "observation_conditions": "|".join(raw["condition_ids"]),
                    "reference_kind": grid["kind"],
                    "unheld_room_temperature": raw["unheld_room_temperature"],
                    "unheld_unknown_temperature": raw["unheld_unknown_temperature"],
                    "distinct_reference_temperatures": len(grid["temperatures_K"]),
                    "distinct_unheld_temperatures": len(raw["unheld_temperatures_K"]),
                    "distinct_held_only_temperatures": len(
                        raw["held_only_temperatures_K"]
                    ),
                    "reference_temperatures_K": "|".join(
                        map(str, grid["temperatures_K"])
                    ),
                    "unheld_temperatures_K": "|".join(
                        map(str, raw["unheld_temperatures_K"])
                    ),
                    "held_only_temperatures_K": "|".join(
                        map(str, raw["held_only_temperatures_K"])
                    ),
                }


def inventory():
    canonical, providers, coverage, points = [], [], [], []
    entries = defaultdict(list)
    unique_sources = {}
    for hit in osl.search(include_provider_records=True):
        if hit.provider != "canonical":
            providers.append({"provider": hit.provider, **identity(hit)})
            continue
        canonical.append(identity(hit))
        material = osl.material(hit.id)
        for key in hit.property_coverage:
            curve = material.curve(key)
            source = curve.source_ref
            unique_sources[source.source_id] = source
            series = curve.metadata.get("evidence", ())
            temperatures = curve.temperatures
            if temperatures is None:
                support = f"[{curve.valid_T_min:g}, {curve.valid_T_max:g}]"
                origin = "fit"
            else:
                support = ", ".join(str(t) for t in temperatures)
                origin = curve.metadata["data_origin"]
            proof = curve.metadata.get("yield_definition", "")
            shared = {
                "material_id": hit.id,
                "condition_id": hit.condition_id,
                "property": key,
                "unit": curve.units,
                "origin": origin,
                "source_id": source.source_id,
                "provider_id": curve.metadata["source_material_id"],
                "url": source.url_or_citation_id,
                "revision": hit.data_revision,
            }
            coverage.append(
                {
                    **shared,
                    "support": "exact" if temperatures else "closed interval",
                    "support_K": support,
                    "model": curve.model_type,
                    "reference_K": curve.reference_temperature,
                    "yield_definition": proof,
                    "source_locator": source.page_or_table,
                }
            )
            entries[hit.family].append(
                (hit.id, key, curve.units, support, origin, proof, source)
            )
            for point in series:
                points.append(
                    {
                        **shared,
                        "row_id": point["row_id"],
                        "T_K": point["T_K"],
                        "value": point["value_SI"],
                        "original_temperature": point["temperature"],
                        "temperature_unit": point["temperature_unit"],
                        "original_value": point["value"],
                        "original_unit": point["unit"],
                        "reported_uncertainty": point["uncertainty"],
                        "uncertainty_kind": point["uncertainty_kind"],
                        "uncertainty_SI": point["uncertainty_SI"],
                        "n": point["n"],
                        "statistic": point["statistic"],
                        "yield_definition": proof,
                        "locator": point["locator"],
                        "notes": point["notes"],
                        "flags": " | ".join(point["flags"]),
                        "scope": curve.metadata["scope"],
                    }
                )

    text = [
        "[OpenSolids](../README.md) / [All materials](profiles/README.md) · [By property](profiles/properties.md) · [Observation guide](../docs/observations.md)",
        "",
        "# Reference properties by material",
        "",
        (
            f"OpenSolids {osl.__version__} · {len(canonical)} conditions or fits · {len(coverage)} property records "
            f"· {len(points)} exact points · {len(unique_sources)} source records"
        ),
        "",
        (
            "**All temperatures are in kelvin.** Brackets denote closed intervals. Other values are "
            "individual setpoints. The [point file](reference_points.csv) retains the original units, "
            "locators and uncertainty types. Check the [catalog](canonical_materials.csv) for the "
            "processing history and geometry. These are reference data without a design basis."
        ),
        "",
        (
            "Measured and calculated values are kept separate. An empty uncertainty field means "
            "the source provides no assigned numerical uncertainty for that point. For individual test results, see the "
            "[standalone observation packs](../docs/observations.md)."
        ),
        "",
    ]
    text.extend(
        [
            " · ".join(
                f"[{name}](#{name.lower().replace(',', '').replace(' ', '-')})"
                for name in sorted(entries)
            ),
            "",
        ]
    )
    for family, rows in sorted(entries.items()):
        grade = alloy_name(family)
        profiles = (
            [f"[{grade}](profiles/{slug(grade)}.md)"] if osl.conditions(grade) else []
        )
        nav = ["[↑ All families](#reference-properties-by-material)"]
        if profiles:
            nav.append("Material conditions · " + " · ".join(profiles))
        text.extend(
            [
                f"## {family}",
                "",
                " · ".join(nav),
                "",
                "| Property and unit | Condition, origin, source and temperatures (K) |",
                "| --- | --- |",
            ]
        )
        previous = None
        for mid, key, unit, support, origin, proof, source in sorted(rows):
            target = f'<a name="record-{mid}"></a>' if mid != previous else ""
            previous = mid
            detail = f"{origin} ({proof})" if proof else origin
            # Keep full precision on narrow screens. Single setpoints use
            # the same compact monospace styling as the condition ID.
            temperatures = f"`{support}`" if "," not in support else support
            text.append(
                f"| {target}**{key}**<br>{unit} | `{mid}` · {detail} · "
                f"[{source.source_id}]({source.url_or_citation_id})<br>{temperatures} |"
            )
        text.append("")
    text.extend(["## Credits", ""])
    for sid, source in sorted(unique_sources.items()):
        authors = source.metadata.get("authors", source.publisher)
        terms = source.license_notes
        for url in (
            "https://creativecommons.org/licenses/by/4.0/",
            "https://creativecommons.org/licenses/by/3.0/",
            "https://www.nist.gov/open/license",
        ):
            terms = terms.replace(url, f"[License]({url})")
        text.append(
            f"- [{sid}]({source.url_or_citation_id}) · {authors}. {source.title}. {terms}"
        )
    text += [
        "",
        (
            "OpenSolids selected and regrouped published values, converted units and made scope "
            "and temperature restrictions explicit. See [source notices](../NOTICE.md)."
        ),
        "",
    ]
    retired = [
        {"provider_id": key, "reason": reason}
        for pack in data_lock()["packs"].values()
        for key, reason in pack["retired"].items()
    ]
    cold = runpy.run_path(str(ROOT / "examples/20_export_low_temperature.py"))
    return {
        "low_temperature.csv": to_csv(list(cold["rows"]())),
        "profile_sources.csv": to_csv(list(profile_sources())),
        "priority_coverage.csv": to_csv(list(priority_coverage())),
        "material_catalog.csv": to_csv(providers),
        "canonical_materials.csv": to_csv(canonical),
        "property_coverage.csv": to_csv(coverage),
        "reference_points.csv": to_csv(points),
        "retired.csv": to_csv(retired),
        "material_sources.md": "\n".join(text),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for filename, data in inventory().items():
        path = OUTPUT / filename
        if args.check:
            if path.read_bytes() != data.encode():
                raise ValueError(f"Stale catalog file {path}")
        else:
            path.write_bytes(data.encode())
        if filename.endswith(".csv"):
            print(filename, sum(1 for _ in csv.DictReader(io.StringIO(data))), "rows")
        else:
            print(filename, len(data.splitlines()), "lines")


if __name__ == "__main__":
    main()
