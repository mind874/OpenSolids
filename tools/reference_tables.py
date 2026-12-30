"""Build the reviewed exact-point tables from a pinned *local* observation index.

No lookup or build downloads data. This explicit selection is separate from the
research screen. Adding a row to the research ledger cannot activate it.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from eichler import records as eichler_records

from opensolids import __version__, observations
from opensolids.providers._pack_io import PACKAGES
from opensolids.units import CANONICAL_UNITS, UREG, as_array_with_scalar_flag

ROOT = Path(__file__).resolve().parents[1]
BY = "https://creativecommons.org/licenses/by/4.0/"
NACA = "https://ntrs.nasa.gov/citations/20040035594"
CHANGES = (
    "Selected published rows, separated specimen conditions, summarized methods, "
    "converted temperatures and properties to SI and added identifiers and limitations. "
    "Original units are retained. No interpolation, independent validation or design basis."
)
CREDITS = {
    "bhandari": (
        "U. Bhandari, Y. Chen, H. Ding, C. Zeng, S. Emanet, P. R. Gradl and S. Guo",
        "Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33].",
    ),
    "gc-cortis": (
        "D. Cortis, C. Giancarli, F. Ferella, C. Di Donato, R. Elleboro, A. Razeto, S. Nisi and D. Orlandi",
        "Tables 4, 5 and 7, sections 2 and 3",
    ),
    "lc-zheng": (
        "Z. Zheng, Q. Yan, C. Zhao, D. Deng, Y. Bai and F. Peng",
        "Table 4 and section 2",
    ),
    "lc-lehmhus": (
        "D. Lehmhus, T. Rahn, A. Struss, P. Gromzig, T. Wischeropp and H. Becker",
        "Table A2 and section 2",
    ),
    "ni-625-fe": ("A. Kreitcberg and V. Brailovski", "Tables 1 and 2, section 2"),
    "ni-718-surface": (
        "S. Sarafan, P. Wanjara, R. Pelletier, S. E. Atabay, J. Gholipour, J. Soost, R. Amos and P. Patnaik",
        "Tables 3 and 7, surface conditions and 650 °C tensile tests",
    ),
    "ni-718-waam": (
        "T. Bhujangrao, F. Veiga, A. Suárez, E. Iriondo and F. Girot Mata",
        "Table 2",
    ),
    "ni-718-thermal": (
        "J. I. Arrizubieta, G. Gómez, A. Lamikiz, J. Legorburu, X. Agirre, L. Galdos and S. Sainz",
        "Table A1, sections 2.1 and 3.1",
    ),
    "cv-naca": (
        "G. W. Stickley and H. L. Anderson",
        "NACA TM 1419, Table II, p. 6, hot tests only",
    ),
}

# Counts are literal controls for the archived editions, not release thresholds.
COUNTS = {
    "kt-bhandari": 226,
    "ni-bhandari": 44,
    "gc-cortis": 46,
    "lc-zheng": 4,
    "lc-lehmhus": 24,
    "ni-625-fe": 24,
    "ni-718-surface": 18,
    "ni-718-waam": 12,
    "ni-718-thermal": 40,
    "cv-naca": 16,
}


def selection(row):
    """Return a unique public condition ID, or None for out-of-scope evidence."""
    key, cid, prop = row.source_id, row.condition_id, row.property
    if row.T_K is None or row.held or prop not in CANONICAL_UNITS:
        return None
    if key in ("kt-bhandari", "ni-bhandari"):
        if not row.locator.startswith("Table 2") or prop != "k":
            return None
        # Includes explicitly labelled wrought comparison groups, never pooled.
        name = cid.removeprefix("kt-").replace("ni-", "in").replace("in-", "in")
        name = (
            name.replace("-bhandari", "")
            .replace("c-18150", "cucrzr")
            .replace("ss-316l", "ss316l")
        )
        return name + "-bhandari"
    if key == "gc-cortis" and "-cube-" not in cid:
        state, geometry = cid.split("-")[-2:]
        suffix = {"a": "elastic", "b": "tensile", "c": "k"}[geometry]
        return f"grcop-42-lpbf-{state}-{suffix}"
    if key == "lc-zheng" and prop == "k":
        return f"cucrzr-lpbf-{cid.split('-')[2]}-zheng"
    if key == "lc-lehmhus":
        return f"alsi10mg-lpbf-sr-{cid.split('-')[-1]}deg"
    if key == "ni-625-fe":
        return cid.replace("ni-625-fe", "in625-lpbf-powder")
    if key == "ni-718-thermal":
        return "in718-lpbf-as-deposited"
    if key == "ni-718-surface":
        return cid.replace("ni-718-", "in718-lpbf-")
    if key == "ni-718-waam" and row.condition.route == "DED":
        return "in718-waam-" + row.condition.orientation
    if key == "cv-naca":
        return (
            cid.replace("cv-naca-", "al-6061-t6-rod-").rsplit("-", 1)[0]
            + "f-"
            + cid.split("-")[-1]
            + "h"
        )
    return None


def source_record(row):
    src = row.source
    naca = src.source_id == "cv-naca"
    key = "bhandari" if src.source_id.endswith("bhandari") else src.source_id
    credit, scope = CREDITS[key]
    title = src.title
    owner = (
        "National Research Council Canada" if key == "ni-718-surface" else "the authors"
    )
    notes = (
        "NTRS reports a work of the US Government with public use permitted."
        if naca
        else (f"© {src.year} {owner}. CC BY 4.0. {BY}")
    )
    metadata = {
        "authors": credit,
        "year": src.year,
        "doi": src.doi,
        "sha256": src.sha256,
        "sha256_basis": "source PDF",
        "changes": CHANGES,
        "license_url": NACA if naca else BY,
        "review_status": "reference",
        "scope": "exact published temperatures and stated experimental conditions only",
        "ledger_ids": ["kt-bhandari", "ni-bhandari"] if key == "bhandari" else [key],
    }
    if naca:
        with (ROOT / "research/checks/ntrs_snapshot.csv").open(
            encoding="utf-8"
        ) as handle:
            record = next(
                r for r in csv.DictReader(handle) if r["citation_id"] == "20040035594"
            )
        if (
            record["distribution"],
            record["disseminated"],
            record["determination_type"],
            record["nested_third_party"],
            record["top_third_party"],
        ) != (
            "PUBLIC",
            "DOCUMENT_AND_METADATA",
            "GOV_PUBLIC_USE_PERMITTED",
            "false",
            "",
        ):
            raise ValueError("Review NACA rights and distribution")
        metadata.update(
            citation_id="20040035594",
            ntrs_snapshot=record,
            safe_for_numeric_extraction=True,
        )
    return key, {
        "source_id": "ntrs-src:20040035594" if naca else f"curated-public-src:{key}",
        "title": title,
        "publisher": src.publisher,
        "organization": "NACA" if naca else None,
        "url_or_citation_id": NACA if naca else "https://doi.org/" + src.doi,
        "retrieved_at": src.accessed,
        "page_or_table": scope,
        "extraction_method": "published table, regrouped and normalized",
        "license_notes": notes,
        "metadata": metadata,
    }


def evidence(row):
    point = {
        **row.original,
        "T_K": row.T_K,
        "value_SI": row.value_SI,
        "unit_SI": row.unit_SI,
        "uncertainty_SI": row.uncertainty_SI,
        "row_id": row.row_id,
        "source_id": row.source_id,
        "condition_id": row.condition_id,
        "locator": row.locator,
        "basis": row.basis,
        "statistic": row.statistic,
        "notes": row.notes,
        "flags": list(row.flags),
        "transformations": list(row.transformations),
    }
    if row.source_id.endswith("bhandari"):
        point.update(n="", protocol_discs=3)
    if row.condition_id == "lc-zheng-dat-k":
        # The frozen ledger dropped the trailing zero printed in Table 4.
        if point["uncertainty"] != "0.4":
            raise ValueError("Review the Zheng DAT uncertainty transcription")
        point.update(uncertainty="0.40", ledger_uncertainty="0.4")
        point["transformations"].append(
            "Restored the trailing zero in the published ±0.40."
        )
    if (
        row.held
        or row.value_SI is None
        or not row.source.sha256
        or row.unit_SI != CANONICAL_UNITS[row.property]
    ):
        raise ValueError(f"Unresolved evidence {row.row_id}")
    if row.basis not in ("measured", "derived"):
        raise ValueError(f"Unexpected measurement basis {row.row_id}")
    # The old evidence CSV rounds SI quantities to 15 significant digits.
    # Keep the original test condition exact under the public Pint conversion.
    value = UREG.Quantity(row.value, row.unit).to(row.unit_SI).magnitude
    temp, _ = as_array_with_scalar_flag(
        UREG.Quantity(float(point["temperature"]), point["temperature_unit"])
    )
    if not math.isclose(row.value_SI, value, rel_tol=1e-12) or not math.isclose(
        row.T_K, temp[0], abs_tol=1e-11, rel_tol=0
    ):
        raise ValueError(f"SI mismatch for {row.row_id}")
    if row.T_K != float(temp[0]):
        point["ledger_T_K"] = row.T_K
        point["T_K"] = float(temp[0])
    return point


def surface(row):
    if row.source_id == "ni-718-surface":
        return {
            "pm": "post-machined",
            "hybrid": "in-envelope micro-milled",
            "ab": "as-built",
        }[row.condition_id.split("-")[2]]
    if row.source_id == "lc-lehmhus":
        return "as-built"
    if row.source_id.endswith("bhandari"):
        return "600-mesh SiC ground, graphite-coated"
    if row.source_id == "gc-cortis":
        return {
            "a": "as-built",
            "b": "as-built, Ra 15–20 µm",
            "c": "polished sides",
        }[row.condition_id[-1]]
    return "unknown"


def grade(row):
    # The ledger's grade labels may include chemistry or a sample suffix.
    # Preserve that string in the record alongside a consistent search key.
    if row.source_id == "lc-zheng":
        return "CuCrZr"
    if row.condition.material in ("AlSi10Mg", "GRCop-42", "GRCop-84"):
        return row.condition.material
    if row.condition.material == "SS316L":
        return "316L"
    if row.condition.material == "IN625":
        return "Inconel 625"
    return row.condition.grade


def material_record(provider, catalog_id, source_id, rows):
    first = rows[0]
    c = first.condition
    title = f"{c.material} {c.route} ({c.condition_id})"
    metadata = {
        "catalog_id": catalog_id,
        "family": c.material,
        "grade": grade(first),
        "reported_grade": c.grade,
        "route": c.route,
        "state": c.state,
        "orientation": c.orientation,
        "form": c.form,
        "surface": surface(first),
        "condition_id": c.condition_id,
        "details": c.details,
        "representation": "discrete",
        "review_status": "reference",
        "research_revision": first.revision,
    }
    if c.route == "DED":
        if first.source_id == "ni-718-waam" and "WAAM" in c.details:
            metadata["process_variant"] = "WAAM"
        elif first.source_id.endswith("bhandari") and all(
            "LP-DED" in row.locator for row in rows
        ):
            metadata["process_variant"] = "LP-DED"
        else:
            raise ValueError(f"Review the DED subtype for {catalog_id}")
    if first.source_id.endswith("bhandari") and c.material.startswith("GRCop-"):
        metadata["series_label"] = c.grade
    limitations = "Published points only. No interpolation or design allowable."
    if first.source_id.endswith("bhandari"):
        limitations += (
            " Conductivity is calculated. The processing schedule is general, the test orientation"
            " and per-cell counts are unknown. Retain published local peaks without smoothing."
        )
    if first.source_id == "ni-718-thermal":
        limitations += " Separate specimens per method. The 1000 °C row is withheld pending reconciliation."
    if first.source_id == "cv-naca":
        limitations += " Hot test after cumulative exposure, one specimen. Intermittent exposures use 20 h periods."
        metadata["heating"] = (
            "Air furnace, about 40 min extra to reach 300 °F (NACA TM 1419, p. 2)."
            if first.original["temperature"] == "300"
            else "Salt bath to reach 400 °F rapidly (NACA TM 1419, p. 2)."
        )
    properties = {}
    for prop in sorted({r.property for r in rows}):
        series = sorted((r for r in rows if r.property == prop), key=lambda r: r.T_K)
        if any(r.condition != c or r.source_id != first.source_id for r in series):
            raise ValueError(f"Mixed condition {catalog_id}")
        points = [evidence(row) for row in series]
        temperatures = [row["T_K"] for row in points]
        if len(set(temperatures)) != len(temperatures):
            raise ValueError(f"Duplicate temperature {catalog_id}.{prop}")
        meta = {
            "data_origin": series[0].basis,
            "condition_id": c.condition_id,
            "process": c.route,
            "heat_treatment": c.state,
            "orientation": c.orientation,
            "form": c.form,
            "surface": metadata["surface"],
            "evidence": points,
            "scope": limitations,
            "review_status": "reference",
        }
        if prop == "sigma_y":
            meta["yield_definition"] = {
                "cv-naca": "0.2% offset",
                "ni-718-waam": "0.2% yield",
            }.get(first.source_id, "reported yield, offset unspecified")
        if prop == "k" and series[0].basis == "derived":
            meta["method"] = (
                "reported product of diffusivity, mass-specific heat and density"
            )
            if first.source_id == "ni-718-thermal":
                for point in points:
                    point["inputs"] = {
                        r.property: r.row_id
                        for r in rows
                        if r.T_K == point["T_K"] and r.property != "k"
                    }
        properties[prop] = {
            "units": CANONICAL_UNITS[prop],
            "valid_T_min": temperatures[0],
            "valid_T_max": temperatures[-1],
            "model": {
                "type": "discrete",
                "temperatures": temperatures,
                "values": [row["value_SI"] for row in points],
            },
            "source_id": source_id,
            "metadata": meta,
        }
    return {
        "id": f"{provider}:20040035594:{catalog_id}"
        if provider == "ntrs"
        else f"{provider}:{catalog_id}",
        "name": title,
        "condition": c.state,
        "aliases": [c.condition_id],
        "notes": limitations,
        "metadata": metadata,
        "sources": [source_id],
        "properties": properties,
    }


def encode(value):
    return (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    )


def annealed_copper():
    """Keep the two author-reported comparator points separate from OFHC RRR fits."""
    raw = (ROOT / "tools/data/krishna2012.json").read_bytes()
    original = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    license_url = "https://creativecommons.org/licenses/by/3.0/"
    sid = "curated-public-src:krishna-2012"
    cid = "c101-annealed-krishna"
    source = {
        "source_id": sid,
        "title": original["title"],
        "publisher": "ISRN Metallurgy",
        "url_or_citation_id": original["source"],
        "retrieved_at": original["accessed"],
        "license_notes": f"CC BY 3.0, per publisher-deposited license metadata. {license_url}",
        "page_or_table": original["value_locator"],
        "extraction_method": original["data_method"],
        "metadata": {
            "authors": ", ".join(original["authors"]),
            "year": "2012",
            "doi": original["doi"],
            "license_url": license_url,
            "license_source": original["license_source"],
            "method_locator": original["method_locator"],
            "changes": CHANGES,
            "sha256": digest,
            "sha256_basis": original["digest_scope"],
            "review_status": "reference",
        },
    }
    scope = (
        "Annealed C10100 comparison only. Manufacturing route, processing history, orientation, "
        "lot and RRR unspecified. No transfer to C11000 and no interpolation."
    )
    evidence_rows = []
    for point in original["values"]:
        temp, value = point["temperature_K"], point["k_W_per_m_K"]
        row_id = hashlib.sha256(f"{sid}|{cid}|k|{temp}K".encode()).hexdigest()[:24]
        evidence_rows.append(
            {
                "T_K": temp,
                "value_SI": value,
                "unit_SI": "W/(m*K)",
                "row_id": row_id,
                "temperature": str(temp),
                "temperature_unit": "K",
                "value": str(value),
                "unit": "W/(m*K)",
                "source_id": sid,
                "condition_id": cid,
                "locator": original["value_locator"],
                "basis": "derived",
                "statistic": original["statistic"],
                "n": "3",
                "uncertainty": None,
                "uncertainty_SI": None,
                "uncertainty_kind": None,
                "notes": "Total thermal conductivity as reported. No separate electronic term inferred.",
                "flags": [
                    "unarchived publisher HTML",
                    "route and orientation unspecified",
                ],
                "transformations": ["Restated in SI notation without rescaling."],
            }
        )
    record = {
        "id": f"curated-public:{cid}",
        "name": "C10100 annealed discs (Krishna 2012)",
        "aliases": ["C101 Krishna 2012"],
        "condition": "annealed",
        "notes": scope,
        "metadata": {
            "catalog_id": cid,
            "condition_id": cid,
            "family": "C101",
            "grade": "C10100",
            "state": "annealed",
            "route": "unspecified",
            "orientation": "unknown",
            "form": "12.7 mm diameter × 3 mm disc",
            "surface": "graphite-coated",
            "representation": "discrete",
            "review_status": "reference",
            "details": original["method"],
        },
        "sources": [sid],
        "properties": {
            "k": {
                "units": "W/(m*K)",
                "valid_T_min": 300,
                "valid_T_max": 873,
                "model": {
                    "type": "discrete",
                    "temperatures": [p["T_K"] for p in evidence_rows],
                    "values": [p["value_SI"] for p in evidence_rows],
                },
                "source_id": sid,
                "metadata": {
                    "data_origin": "derived",
                    "evidence": evidence_rows,
                    "condition_id": cid,
                    "method": original["method"],
                    "scope": scope,
                    "review_status": "reference",
                },
            }
        },
    }
    return source, record


def build(db):
    groups = defaultdict(list)
    for key, expected in COUNTS.items():
        count = 0
        for row in db.find(source_id=key):
            identifier = selection(row)
            if identifier:
                groups[identifier].append(row)
                count += 1
        if count != expected:
            raise ValueError(f"Review {key}. Expected {expected}, selected {count}")
    for name in ("curated-public", "ntrs", "mil-hdbk-5"):
        sources, materials, files = {}, {}, {}
        for key, rows in sorted(groups.items()):
            naca = rows[0].source_id == "cv-naca"
            if name != ("ntrs" if naca else "curated-public"):
                continue
            src_key, src = source_record(rows[0])
            if (
                src_key in sources
                and sources[src_key]["metadata"]["sha256"] != src["metadata"]["sha256"]
            ):
                raise ValueError("Cannot combine different source editions")
            sources.setdefault(src_key, src)
            materials[key] = material_record(name, key, src["source_id"], rows)
        if name == "curated-public":
            source, record = annealed_copper()
            sources["krishna-2012"] = source
            materials[record["metadata"]["catalog_id"]] = record
            source, series = eichler_records()
            sources["eichler-2024"] = source
            for record in series:
                catalog_id = record["metadata"]["catalog_id"]
                if catalog_id in materials:
                    raise ValueError(f"Duplicate reference condition {catalog_id}")
                materials[catalog_id] = record
        credit = ["# OpenSolids data notices", "", CHANGES, ""]
        for key, source in sorted(sources.items()):
            files[f"sources/{key}.json"] = encode(source)
            credit.extend(
                [
                    f"## {source['title']}",
                    "",
                    (
                        f"{source['metadata']['authors']} ({source['metadata']['year']}). "
                        f"[Original publication]({source['url_or_citation_id']}). "
                        f"{source['page_or_table'].rstrip('.')}."
                    ),
                    "",
                    source["license_notes"].replace(
                        source["metadata"]["license_url"],
                        f"[License]({source['metadata']['license_url']})",
                    ),
                    "",
                ]
            )
        for key, material in sorted(materials.items()):
            files[f"materials/{key}.json"] = encode(material)
        if not materials:
            credit = [
                "# No MIL-HDBK-5 data released",
                "",
                (
                    "Legacy curves are withheld pending verification of form, direction, exposure, "
                    "baseline, statistical basis and redistribution status."
                ),
                "",
            ]
        files["NOTICE.md"] = "\n".join(credit)
        files["manifest.json"] = encode(
            {
                "provider": name,
                "version": __version__,
                "schema_version": 2,
                "record_counts": {"materials": len(materials), "sources": len(sources)},
                "status": "reference" if materials else "empty",
                "license_notes": ["Source-specific notices in NOTICE.md."],
            }
        )
        yield name, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for name, files in build(observations.open_research(args.database)):
        package = PACKAGES[name]
        folder = ROOT / "packages" / package / "src" / package
        unexpected = {
            x.relative_to(folder).as_posix() for x in folder.glob("*/*.json")
        } - set(files)
        if unexpected:
            raise ValueError(
                f"Review unexpected files before rebuilding {name}: {sorted(unexpected)}"
            )
        for path, data in files.items():
            dest = folder / path
            if args.write:
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(data.encode())
            elif dest.read_bytes() != data.encode():
                raise ValueError(f"Check reference table {dest}")
        print(name, json.loads(files["manifest.json"])["record_counts"])


if __name__ == "__main__":
    main()
