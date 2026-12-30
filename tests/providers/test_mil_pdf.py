"""Stage only synthetic, in-memory PDF content written under pytest's temporary path."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys

import pytest

from opensolids.cli.main import main
from opensolids.providers.mil_hdbk_5 import import_local as mil

HEADER = "Temperature (°F)   Strength (ksi)"
OPTIONS = {
    "revision": "test",
    "material_slug": "synthetic",
    "material_name": "Synthetic alloy",
    "condition": "synthetic condition",
    "property_key": "sigma_y",
    "units": "ksi",
    "basis": "synthetic basis",
    "product_form": "bar",
    "direction": "L",
    "page": 2,
    "header": HEADER,
    "temperature_unit": "degF",
    "row_count": 3,
}


def _pdf(*pages: list[str]) -> bytes:
    """Plain, uncompressed test pages with a standard font and byte-offset xref."""
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(len(pages)))
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(pages)} /Kids [{kids}] >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    for page in pages:
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            "/Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {len(objects) + 2} 0 R >>"
        )
        stream = ""
        for index, line in enumerate(page):
            # Tab-separated cells become independently positioned PDF text.
            for column, cell in enumerate(line.split("\t")):
                escaped = (
                    cell.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
                )
                x, y = 60 + 240 * column, 740 - 14 * index
                stream += f"BT /F1 12 Tf {x} {y} Td ({escaped}) Tj ET\n"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}endstream")
    raw = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    xref = ["0000000000 65535 f \n"]
    for i, obj in enumerate(objects, 1):
        xref.append(f"{len(raw):010d} 00000 n \n")
        raw.extend(f"{i} 0 obj\n{obj}\nendobj\n".encode("cp1252"))
    start = len(raw)
    raw.extend(f"xref\n0 {len(xref)}\n{''.join(xref)}".encode())
    raw.extend(
        f"trailer\n<< /Size {len(xref)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    )
    return bytes(raw)


@pytest.fixture
def document(tmp_path):
    pypdf = pytest.importorskip("pypdf", minversion="5")
    pdf = tmp_path / "synthetic.pdf"
    pdf.write_bytes(
        _pdf(
            [
                "Other material",
                "Temperature (K)   Strength (MPa)",
                "100  850",
                "175  810",
                "250  720",
            ],
            [
                "Synthetic example",
                "Temperature (°F)\tStrength (ksi)",
                "32\t40",
                "212\t3.5E1",
                "392\t22.5",
                "Notes",
            ],
        )
    )
    assert len(pypdf.PdfReader(pdf, strict=True).pages) == 2
    return pdf


def _cli(pdf, stage, **changes):
    argv = ["import", "mil-hdbk-5", "--pdf", str(pdf), "--output", str(stage)]
    for field, value in (OPTIONS | changes).items():
        argv.extend(["--" + field.replace("_", "-"), str(value)])
    return main(argv)


def test_real_pdf_cli_stages_exactly_the_selected_page(document, tmp_path, capsys):
    stage = tmp_path / "staged"
    raw = document.read_bytes()
    assert _cli(document, stage) == 0
    manifest = json.loads(capsys.readouterr().out)
    assert manifest == json.loads((stage / "manifest.json").read_text())
    assert manifest["status"] == "staged"
    assert manifest["record_counts"] == {"materials": 1, "sources": 1}
    source = json.loads((stage / "sources/synthetic.json").read_text())
    assert source["page_or_table"] == f"PDF page 2, {HEADER}"
    metadata = source["metadata"]
    assert metadata["sha256"] == hashlib.sha256(raw).hexdigest()
    assert metadata["original_temperature_unit"] == "degF"
    assert metadata["original_temperatures"] == [32, 212, 392]
    assert metadata["original_units"] == "ksi"
    assert metadata["original_values"] == [40, 35, 22.5]
    assert metadata["reported_basis"] == "synthetic basis"
    assert (metadata["product_form"], metadata["direction"]) == ("bar", "L")
    material = json.loads((stage / "materials/synthetic.json").read_text())
    curve = material["properties"]["sigma_y"]
    assert curve["source_id"] == source["source_id"]
    assert material["active"] is False and curve["active"] is False
    assert curve["units"] == "Pa" and curve["model"]["type"] == "discrete"
    assert curve["model"]["temperatures"] == pytest.approx(
        [273.15, 373.15, 473.15], rel=1e-12
    )
    assert curve["model"]["values"] == pytest.approx(
        [v * 6_894_757.29316836 for v in (40, 35, 22.5)], rel=1e-12
    )
    assert document.read_bytes() == raw


def test_nested_units_and_negative_celsius_are_preserved(tmp_path):
    pytest.importorskip("pypdf", minversion="5")
    document = tmp_path / "conductivity.pdf"
    header = "Temperature [°C]\tConductivity [W/(m*K)]"
    document.write_bytes(_pdf([header, "-50\t12.4", "0\t14.25"]))
    stage = tmp_path / "staged"
    options = dict(
        OPTIONS,
        page=1,
        row_count=2,
        header=header,
        property_key="k",
        temperature_unit="degC",
        units="W/(m*K)",
    )
    mil.import_mil_hdbk_5_pdf(document, stage, **options)
    material = json.loads((stage / "materials/synthetic.json").read_text())
    curve = material["properties"]["k"]
    assert curve["model"]["temperatures"] == pytest.approx([223.15, 273.15])
    assert curve["model"]["values"] == [12.4, 14.25]


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"page": 1}, "unique header"),
        ({"page": 3}, "outside PDF"),
        ({"row_count": 2}, "number of table rows"),
        ({"row_count": 4}, "two-column table"),
        ({"temperature_unit": "K"}, "temperature unit"),
        ({"units": "psi"}, "property unit"),
    ],
)
def test_real_pdf_never_switches_pages_units_or_row_counts(
    document, tmp_path, changes, message
):
    stage = tmp_path / "failed"
    with pytest.raises(ValueError, match=message):
        mil.import_mil_hdbk_5_pdf(document, stage, **(OPTIONS | changes))
    assert not stage.exists()


@pytest.mark.parametrize(
    "lines, message",
    [
        (
            [HEADER, "32 1", "212 2", "392 3", HEADER, "32 4", "212 5", "392 6"],
            "unique header",
        ),
        (
            ["Temperature (°F)  Strength (10^3 ksi)", "32 1", "212 2", "392 3"],
            "property unit",
        ),
        (
            ["Temperature (°F)  Strength 1000 ksi", "32 1", "212 2", "392 3"],
            "property unit",
        ),
        ([HEADER, "32 1", "212 2", "392 3", "480 4*"], "number of table rows"),
        ([HEADER, "32 1", "212 2", "392 3 4"], "two-column table"),
    ],
)
def test_ambiguous_or_scaled_single_page_never_staged(
    document, tmp_path, lines, message
):
    document.write_bytes(_pdf(lines))
    stage = tmp_path / "failed"
    with pytest.raises(ValueError, match=message):
        mil.import_mil_hdbk_5_pdf(
            document, stage, **(OPTIONS | {"page": 1, "header": lines[0]})
        )
    assert not stage.exists()


@pytest.mark.parametrize(
    "raw",
    [b"", b"not a PDF", b"%PDF-1.4\nmissing objects and cross references\n%%EOF\n"],
)
def test_broken_pdf_is_a_structured_cli_error(tmp_path, capsys, raw):
    if raw.startswith(b"%PDF-"):
        pytest.importorskip("pypdf", minversion="5")
    document = tmp_path / "invalid.pdf"
    document.write_bytes(raw)
    stage = tmp_path / "failed"
    assert _cli(document, stage, page=1) == 2
    output = capsys.readouterr()
    assert output.out == ""
    error = json.loads(output.err)
    assert error["error"] == "ValueError" and "PDF" in error["message"]
    assert not stage.exists()


def test_no_pdf_tools_gives_actionable_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "pypdf", None)
    monkeypatch.setattr(mil.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match=r"opensolids\[pdf\]"):
        mil._extract_text_from_pdf(_pdf(["Synthetic example"]), 1)


@pytest.mark.parametrize(
    "failure, expected",
    [
        (subprocess.CalledProcessError(1, "pdftotext"), ValueError),
        (subprocess.TimeoutExpired("pdftotext", 60), RuntimeError),
    ],
)
def test_pdftotext_failure_is_structured(monkeypatch, failure, expected):
    raw = _pdf(["Synthetic first page"], ["Synthetic second page"])
    monkeypatch.setitem(sys.modules, "pypdf", None)
    monkeypatch.setattr(mil.shutil, "which", lambda name: "pdftotext")

    def fail(command, **kwargs):
        assert (
            command[command.index("-f") + 1] == command[command.index("-l") + 1] == "2"
        )
        assert kwargs["input"] == raw and kwargs["check"]
        raise failure

    monkeypatch.setattr(mil.subprocess, "run", fail)
    with pytest.raises(expected, match="PDF"):
        mil._extract_text_from_pdf(raw, 2)
