"""Review the Eichler 316L series before releasing four single-temperature records."""

from __future__ import annotations

import argparse
import json
import math
import re
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_SHA256 = "0291129883a91ab07bb059372122d41fe81291c54cabb77d0a1f175ab6a6b9f7"
SOURCE_ID = "curated-public-src:eichler-2024"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
UNIT = "W/(m*K)"
FORM = "Nominal Ø42 mm discs, 5, 10 and 15 mm thickness series"
RELEASED = (0, 1, 2, 4)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def data():
    raw = (ROOT / "tools/data/eichler2024.json").read_bytes()
    require(sha256(raw).hexdigest() == DATA_SHA256, "Review Eichler transcription")
    series = json.loads(raw)
    require(
        [r["series"] for r in series["series"]] == list(range(6))
        and tuple(r["series"] for r in series["series"] if "hold" not in r) == RELEASED
        and all("catalog_id" not in r for r in series["series"] if r.get("hold"))
        and series["test_temperature_degC"] == "50",
        "Review released series, exclusions and test temperature",
    )
    return series


def _record(study, row):
    cid, series = row["catalog_id"], row["series"]
    condition = {
        0: "cold rolled",
        1: "LPBF horizontal",
        2: "LPBF upright",
        4: "LPBF fresh powder",
    }[series]
    name = f"SS316L {condition} (Eichler series {series})"
    value = row["k_W_per_m_K"]
    temp = 323.15
    scope = (
        f"Series {series} at 50 °C only. The three thicknesses support a single study result. "
        "No independent replicate count, numerical uncertainty or directional tensor is assigned."
    )
    details = study["method"] + " " + study["schedule"]
    if series:
        details += (
            f" {study['lpbf']} Line scanning at {row['scan_speed_mm_per_s']} mm/s, "
            f"reported energy density {row['reported_energy_J_per_mm3']} J/mm³."
        )
        if series in (1, 2):
            details += " The standard powder combines roughly 30% fresh material with recycled powder."
    flags = ["series weighting unspecified", "no aggregate uncertainty"]
    if series == 1:
        flags.append("printed maximum deviation ambiguous")
    if series == 2:
        flags.append("average marker offset")
    if row["orientation"] == "unknown":
        flags.append("orientation unknown")
    evidence = {
        "row_id": sha256(f"{SOURCE_ID}|{cid}|k|50degC".encode()).hexdigest()[:24],
        "T_K": temp,
        "value_SI": float(value),
        "unit_SI": UNIT,
        "temperature": study["test_temperature_degC"],
        "temperature_unit": "degC",
        "value": value,
        "unit": UNIT,
        "basis": "measured",
        "statistic": row["statistic"],
        "source_id": SOURCE_ID,
        "condition_id": cid,
        "locator": row["locator"],
        "n": None,
        "uncertainty": None,
        "uncertainty_SI": None,
        "uncertainty_kind": None,
        "protocol_discs": 3,
        "notes": row["notes"],
        "flags": flags,
        "transformations": [
            "Converted °C to kelvin by adding 273.15. Retained the published series result."
        ],
    }
    return {
        "id": "curated-public:" + cid,
        "name": name,
        "aliases": [f"Eichler 316L series {series}"],
        "condition": row["state"],
        "notes": scope,
        "metadata": {
            "catalog_id": cid,
            "condition_id": cid,
            "family": "SS316L",
            "grade": "316L",
            "state": row["state"],
            "route": row["route"],
            "orientation": row["orientation"],
            "form": FORM,
            "surface": "turned, Ra 1.6 µm" if series else "unspecified",
            "representation": "discrete",
            "review_status": "reference",
            "details": details,
        },
        "sources": [SOURCE_ID],
        "properties": {
            "k": {
                "units": UNIT,
                "valid_T_min": temp,
                "valid_T_max": temp,
                "source_id": SOURCE_ID,
                "model": {
                    "type": "discrete",
                    "temperatures": [temp],
                    "values": [float(value)],
                },
                "metadata": {
                    "data_origin": "measured",
                    "evidence": [evidence],
                    "condition_id": cid,
                    "method": study["method"],
                    "scope": scope,
                    "review_status": "reference",
                },
            }
        },
    }


def records():
    study = data()
    source = {
        "source_id": SOURCE_ID,
        "title": study["title"],
        "publisher": "Journal of Manufacturing and Materials Processing 8(4), 166",
        "url_or_citation_id": "https://doi.org/" + study["doi"],
        "retrieved_at": "2026-12-29",
        "license_notes": f"© 2024 the authors. CC BY 4.0. {LICENSE}",
        "page_or_table": "Sections 2–3, Table 2 and Figures 4, 5 and 7. Series 0, 1, 2 and 4 only.",
        "extraction_method": "Transcribed the printed comparator and series means. Cross-checked with vector graphics.",
        "metadata": {
            "authors": ", ".join(study["authors"]),
            "year": "2024",
            "doi": study["doi"],
            "license_url": LICENSE,
            "license_source": study["pdf"] + "#page=1",
            "pdf": study["pdf"],
            "sha256": study["sha256"],
            "sha256_basis": "Original publisher PDF",
            "changes": "Selected four printed results, separated process histories and added SI temperatures, scope and uncertainty notes.",
            "review_status": "reference",
        },
    }
    return source, [_record(study, study["series"][i]) for i in RELEASED]


def verify_figures(pdf, study):
    # The 12–16 W/(m K) axes and mean lines are vector paths. Page 8–9
    # contain clipped layout duplicates. Use the visible axes in the pinned edition.
    for series, (page, idx, expected_bar, expected_line) in enumerate(
        [
            (7, 19, 15.3422, 15.3369),
            (8, 5, 15.3202, 15.3480),
            (8, 45, 14.6345, 14.6375),
            (9, 5, 15.1114, 15.1153),
            (10, 5, 13.2570, 13.2576),
        ],
        1,
    ):
        chart = pdf[page - 1]
        paths = chart.get_drawings()
        low, high = paths[idx + 6]["rect"].x0, paths[idx]["rect"].x1
        marker = paths[idx + 10]["rect"]

        def position(x, low=low, high=high):
            return 12 + 4 * (x - low) / (high - low)

        ticks = {
            w[4]: (w[0] + w[2]) / 2
            for w in chart.get_text("words")
            if abs(w[1] - paths[idx]["rect"].y1) < 8
        }
        require(
            abs(ticks["12.0"] - low) < 0.2 and abs(ticks["16.0"] - high) < 0.2,
            "Check plot calibration",
        )
        endpoints = [
            position(item[1].x1)
            for bars in paths[idx + 1 : idx + 3]
            for item in bars["items"]
            if item[0] == "re"
        ]
        require(
            len(endpoints) == 6 and all(12 < x < 16 for x in endpoints),
            "Check plotted thicknesses",
        )
        bars = sum(endpoints) / len(endpoints)
        line = position((marker.x0 + marker.x1) / 2)
        require(
            abs(bars - expected_bar) < 0.0002 and abs(line - expected_line) < 0.0002,
            "Changed plot controls",
        )
        row = study["series"][series]
        published = float(row["k_W_per_m_K"])
        require(
            (abs(bars - published) < 0.01) == (series != 3)
            and (endpoints[:3] == endpoints[3:]) == (series == 3),
            "Check bar discrepancy",
        )
        require(
            abs(line - published) < 0.03 and math.isfinite(line), "Check average marker"
        )
        print(
            f"Series {series} · printed {published:.2f}, bar average {bars:.4f}, dashed line {line:.4f}"
        )


def verify_pdf(path):
    import pymupdf

    study = data()
    require(
        sha256(path.read_bytes()).hexdigest() == study["sha256"],
        "Changed publisher PDF",
    )
    with pymupdf.open(path) as pdf:
        pages = [" ".join(p.get_text().replace("◦", "°").split()) for p in pdf]
        require(
            "Creative Commons Attribution" in pages[0]
            and "creativecommons.org/licenses/by/ 4.0/" in pages[0],
            "Check license",
        )
        require(
            "no post-heat treatment" in pages[3]
            and "ISO 8301" in pages[3]
            and "ASTM D5470" in pages[3],
            "Check method",
        )
        require(
            "Table 2." in pages[4]
            and pages[4].count("180 W") == 5
            and pages[4].count("800 mm/s") == 4,
            "Check process settings",
        )
        require(
            "series 5 was tested with oversized" in pages[5]
            and "in test series 3, old powder" in pages[7],
            "Revisit powder hold",
        )
        require(
            "test temperature of 50 °C" in pages[6]
            and "16 W/mK could be measured" in pages[6],
            "Check comparator",
        )
        for i, (page, figure) in enumerate(
            ((7, 4), (8, 5), (8, 6), (9, 7), (10, 9)), 1
        ):
            caption = rf"Figure {figure}\. Determined thermal conductivity from test series {i}, with an average thermal conductivity of ([0-9.]+) W/mK"
            match = re.search(caption, pages[page - 1])
            require(
                match and match[1] == study["series"][i]["k_W_per_m_K"],
                f"Check figure {figure} caption",
            )
        verify_figures(pdf, study)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    args = parser.parse_args()
    verify_pdf(args.raw / "eichler/eichler.pdf")
