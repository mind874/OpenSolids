"""Compare the selected engineering fits with their printed NASA tables, offline.

The default verifies the current calculations against digests of NASA's
published numerical columns. Supply the original SNP-HDBK-0008 Rev. 3.1
PDF with the pdf extra to verify the edition and independently re-read its
tables. This tool never downloads or exports the original publication.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

import numpy as np

from opensolids._profiles import _handbook

DIGEST = "acab337e7dcf88cc01ab15a70abab0978a0d2c94c827ffcd709bcfb54c305021"
# PDF page, count within the reviewed limits, expected decimal places in the
# original SI-prefixed column. The Fahrenheit column disambiguates row starts.
PAGES = {
    ("IN718", "rho"): (79, 29, 0),
    ("IN718", "k"): (81, 26, 2),
    ("IN718", "cp"): (87, 24, 3),
    ("IN718", "E"): (91, 27, 2),
    ("IN718", "nu"): (95, 27, 3),
    ("GRCop-84", "rho"): (228, 27, 0),
    ("GRCop-84", "k"): (230, 30, 2),
    ("GRCop-84", "cp"): (236, 30, 3),
}
CELL = re.compile(r"(\d+)\s*\(\s*-?\s*\d+\.\d+\s*\)\s*(-?\d+(?:\.\d+)?)")


def compare(s, text: str):
    key = (s.source.material, s.key)
    page, count, decimals = PAGES[key]
    lo, hi = s.temperatures
    selected = {}
    for temp, value in CELL.findall(text.partition("Application Notes")[0]):
        t = int(temp)
        if lo <= t <= hi:
            if t in selected or Decimal(value).as_tuple().exponent != -decimals:
                raise ValueError(f"Unexpected entry on PDF page {page} at {t} K")
            selected[t] = Decimal(value)
    if len(selected) != count:
        raise ValueError(f"Unexpected number of entries on PDF page {page}")
    y = _handbook.evaluate(s, np.array(list(selected), dtype=float))
    for (t, printed), actual in zip(selected.items(), y, strict=True):
        if Decimal.from_float(float(actual)).quantize(printed) != printed:
            raise ValueError(f"Table disagreement on PDF page {page} at {t} K")
    return count


def current_controls(pdf=None):
    """Check in-range numerical cells against column digests from NASA's tables.

    The controls cover only T and the corresponding SI-prefixed column,
    sorted in ascending kelvin, decimal places as printed, UTF-8 and LF.
    They are independent of the private 0.8.0 equation replay.
    """
    import opensolids as osl

    path = (
        Path(__file__).resolve().parents[1]
        / "tests/fixtures/verification/handbook-tables.json"
    )
    controls = json.loads(path.read_text(encoding="utf-8"))
    results = {}
    keys = {
        f"{tag}/{key}"
        for tag in ("snp-718", "snp-84")
        for key in osl.get("table:" + tag).identity.properties
    }
    if set(controls) != keys:
        raise ValueError("Handbook properties and table controls disagree")
    for label, item in controls.items():
        grade, key = label.split("/")
        m = osl.get("table:" + grade)
        page = item["page"]
        grid = item["temperature_K"]
        if grid != sorted(set(grid)) or any(
            d.source_sha256 != DIGEST or f"page={page}" not in d.source.url
            for d in m.datasets
            if d.key == key
        ):
            raise ValueError(f"Handbook source or grid changed for {label}")
        digits = item["decimals"]
        expected = item["sha256"]
        if pdf is not None:
            table = " ".join(pdf.pages[page - 1].extract_text().split()).partition(
                "Application Notes"
            )[0]
            printed = [(int(x), v) for x, v in CELL.findall(table) if int(x) in grid]
            stream = "".join(f"{t},{v}\n" for t, v in sorted(printed)).encode("ascii")
            if hashlib.sha256(stream).hexdigest() != expected:
                raise ValueError(
                    f"Original PDF table disagrees with the saved transcription for {label}"
                )
        values = [m.estimate(key, t, units=item["units"]).value for t in grid]
        stream = "".join(
            f"{t},{v:.{digits}f}\n" for t, v in zip(grid, values, strict=True)
        ).encode("ascii")
        if hashlib.sha256(stream).hexdigest() != expected:
            raise ValueError(
                f"Handbook table check failed on PDF page {page} for {label}"
            )
        results[label] = len(grid)
    return {"checked_cells": sum(results.values()), "by_property": results}


def check(path: Path):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("Unexpected handbook PDF. Check edition and SHA-256.")
        from pypdf import PdfReader

        stream.seek(0)
        pdf = PdfReader(stream, strict=True)
        results = {}
        for grade in ("IN718", "GRCop-84"):
            for s in _handbook.series(grade):
                page, _, _ = PAGES[grade, s.key]
                text = " ".join(pdf.pages[page - 1].extract_text().split())
                results[f"{grade}/{s.key}"] = compare(s, text)
        if len(results) != len(PAGES):
            raise ValueError("Missing reviewed handbook fit")
        return {
            "status": "passed",
            "citation": "https://ntrs.nasa.gov/citations/20240004217",
            "pdf_sha256": DIGEST,
            "printed_cells": sum(results.values()),
            "by_fit": results,
            "conditions": current_controls(pdf),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "pdf",
        type=Path,
        nargs="?",
        help="Optional original file to also re-extract the published values",
    )
    args = parser.parse_args()
    print(json.dumps(check(args.pdf) if args.pdf else current_controls(), indent=2))
