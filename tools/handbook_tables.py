"""Compare the selected engineering fits with their printed NASA tables, offline.

Supply the original SNP-HDBK-0008 Rev. 3.1 PDF. This check needs the pdf extra.
It never downloads or exports the document or its tables.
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
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    print(json.dumps(check(parser.parse_args().pdf), indent=2))
