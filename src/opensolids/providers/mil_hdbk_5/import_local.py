"""Explicit single-page staging. No automatic inference of basis, units or permissions."""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

from ..._numeric import decimal_float
from ..._version import __version__
from ...units import UREG, as_array_with_scalar_flag
from .mapper import make_material_record

_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[Ee][-+]?\d+)?"
_PAIR = re.compile(rf"\s*({_NUMBER})\s+({_NUMBER})\s*")
_HEADERS = {
    "K": ("K", "kelvin"),
    "degC": ("degC", "°C", "C", "Celsius"),
    "degF": ("degF", "°F", "F", "Fahrenheit"),
}


def _extract_text_from_pdf(raw: bytes, page: int) -> str:
    if b"%PDF-" not in raw[:1024]:
        raise ValueError("Missing PDF header")
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        executable = shutil.which("pdftotext")
        if not executable:
            raise RuntimeError(
                "Install opensolids[pdf] or pdftotext to stage a PDF"
            ) from None
        try:
            return subprocess.run(
                [executable, "-layout", "-f", str(page), "-l", str(page), "-", "-"],
                input=raw,
                capture_output=True,
                check=True,
                timeout=60,
            ).stdout.decode()
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"Cannot extract PDF page {page} with pdftotext") from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"Timed out extracting PDF page {page}") from exc
    try:
        reader = PdfReader(io.BytesIO(raw))
        if page > len(reader.pages):
            raise ValueError("Page outside PDF")
        return reader.pages[page - 1].extract_text(extraction_mode="layout")
    except (PyPdfError, IndexError) as exc:
        raise ValueError(f"Cannot read PDF page {page}") from exc


def parse_two_column_table(text: str) -> tuple[list[float], list[float]]:
    """Only a contiguous numeric block is accepted. Headers must be selected separately."""
    temperatures, values = [], []
    for line in text.strip().splitlines():
        match = _PAIR.fullmatch(line)
        if not match:
            raise ValueError("Select one contiguous two-column table")
        temperature = decimal_float(match[1], "table temperature")
        value = decimal_float(match[2], "table value")
        if temperatures and temperature <= temperatures[-1]:
            raise ValueError("Table temperatures must increase strictly")
        temperatures.append(temperature)
        values.append(value)
    if len(temperatures) < 2:
        raise ValueError("At least two table rows are required")
    return temperatures, values


def _table(text: str, header: str, temperature_unit: str, units: str, row_count: int):
    if temperature_unit not in _HEADERS:
        raise ValueError("Specify the printed temperature unit (K, degC, degF)")
    if not header or not header.strip() or not units or not units.strip():
        raise ValueError("A table header and units are required")
    lines = text.splitlines()
    normalized = " ".join(header.split())
    positions = [
        i for i, line in enumerate(lines) if " ".join(line.split()) == normalized
    ]
    if len(positions) != 1:
        raise ValueError("Select one unique header line on the specified page")

    # The printed property unit belongs at the end of column two. Remove it
    # before examining column one, since cp and k units also contain K.
    # Match the whole printed unit, including its optional delimiters. A
    # suffix-only match would silently drop e.g. the factor in "(10^3 psi)".
    unit = re.escape(units)
    property_suffix = re.search(
        rf"(?:\(\s*{unit}\s*\)|\[\s*{unit}\s*\]|(?<=[\s:]){unit})$", normalized
    )
    if not property_suffix:
        raise ValueError("Expected the declared property unit in the second column")
    prefix = normalized[: property_suffix.start()]
    # Superscript digits and exponent signs can survive layout extraction.
    plain = unicodedata.normalize("NFKC", prefix).replace("−", "-")
    if re.search(r"(?:^|[\s×*])\d+(?:\.\d+)?(?:(?:[eE^][+-]?|[+-])\d+)?\s*$", plain):
        raise ValueError("Scaled property units require manual review")
    found = {
        key
        for key, labels in _HEADERS.items()
        if any(
            re.search(rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])", prefix)
            for token in labels
        )
    }
    if found != {temperature_unit}:
        raise ValueError(
            "Expected one matching temperature unit before the property unit"
        )
    start = positions[0] + 1
    while start < len(lines) and not lines[start].strip():
        start += 1
    end = start + row_count
    # An extra numeric row with a footnote or third column is still an
    # ambiguous continuation. Never stage only the unmarked prefix.
    if len(lines) < end or end < len(lines) and _PAIR.match(lines[end]):
        raise ValueError("Unexpected number of table rows")
    return parse_two_column_table("\n".join(lines[start:end]))


def _check_output(output_dir: Path) -> None:
    if output_dir.is_symlink() or (
        output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir()))
    ):
        raise ValueError("Choose an empty MIL-HDBK-5 staging directory")


def import_mil_hdbk_5_pdf(
    pdf_path: Path,
    output_dir: Path,
    *,
    revision: str,
    material_slug: str,
    material_name: str,
    condition: str,
    property_key: str,
    units: str,
    basis: str,
    product_form: str | None,
    direction: str | None,
    page: int,
    header: str,
    temperature_unit: str,
    row_count: int,
) -> dict:
    _check_output(output_dir)
    if (
        type(page) is not int
        or page <= 0
        or type(row_count) is not int
        or row_count < 2
    ):
        raise ValueError(
            "A 1-based page and exact row count (at least two) are required"
        )
    raw = pdf_path.read_bytes()
    text = _extract_text_from_pdf(raw, page)
    temperatures, values = _table(text, header, temperature_unit, units, row_count)
    kelvin, _ = as_array_with_scalar_flag(UREG.Quantity(temperatures, temperature_unit))
    material, source = make_material_record(
        revision=revision,
        material_slug=material_slug,
        material_name=material_name,
        condition=condition,
        property_key=property_key,
        temperatures=kelvin.tolist(),
        values=values,
        units=units,
        basis=basis,
        product_form=product_form,
        direction=direction,
    )
    source["page_or_table"] = f"PDF page {page}, {header}"
    source["metadata"].update(
        sha256=hashlib.sha256(raw).hexdigest(),
        sha256_basis="user-provided PDF",
        original_temperatures=temperatures,
        original_temperature_unit=temperature_unit,
    )
    manifest = {
        "provider": "mil-hdbk-5",
        "version": __version__,
        "status": "staged",
        "record_counts": {"materials": 1, "sources": 1},
        "license_notes": [
            "Local review only. Verify distribution, revision and reported basis."
        ],
    }
    _check_output(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "materials").mkdir()
    (output_dir / "sources").mkdir()
    files = {
        f"materials/{material_slug}.json": material,
        f"sources/{material_slug}.json": source,
        "manifest.json": manifest,
    }
    for name, payload in files.items():
        with (output_dir / name).open("x", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, allow_nan=False)
    return manifest
