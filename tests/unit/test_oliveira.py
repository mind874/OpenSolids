"""Test the optional CuCrZr thesis reader with invented input tables."""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from hashlib import sha256
from types import SimpleNamespace

import pytest

from opensolids import observations as obs
from opensolids.cli.main import main
from opensolids.observations import _oliveira as reader


def _example():
    pages = {i: " ".join(words) for i, words in reader._TERMS.items()}
    pages[138] += " θ0 (MPa) Cu 25 5 ± 1 10 ± 1 0,1 2 CuCrZr"
    pages[142] += " θ0 (MPa)"
    compress = []
    tensile = []
    for i, t in enumerate(("25", "-80", "-150", "-196")):
        a, b = str(10 + i), str(60 + i)
        pages[138] += f" {t} {a} ± 2 ,1 {b} ± 3 0,1 4"
        compress.append((t, a, "2.1", b, "3"))
    for t in ("25", "-150"):
        pages[142] += f" {t}"
        for group in ("0X", "450/120", "500/90"):
            i = len(tensile)
            a, b = str(20 + i), str(70 + i)
            pages[142] += f" {group} {a} ± 2 {b} ± 4 0,1{i} 0,1 4"
            tensile.append((t, group, a, "2", b, "4", f"0.1{i}"))
    pages[138] += " A Figura 4.9"
    pages[142] += " Os dados de tração"
    return pages, (compress, tensile)


def test_oliveira_pdf_identity_precedes_optional_import(tmp_path, monkeypatch, capsys):
    pdf = tmp_path / "local.pdf"
    for p in (tmp_path, pdf):
        with pytest.raises(obs.IntegrityError, match="15656"):
            obs.oliveira(p)
    pdf.write_bytes(b"unverified")
    monkeypatch.setitem(sys.modules, "pypdf", None)
    with pytest.raises(obs.IntegrityError, match="digest"):
        obs.oliveira(pdf)
    assert main(["observations", "--oliveira", str(pdf)]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "IntegrityError"
    with pytest.raises(SystemExit):
        main(["observations", "--oliveira", str(pdf), "--low-temperature"])
    monkeypatch.setattr(reader, "_PDF", sha256(pdf.read_bytes()).hexdigest())
    with pytest.raises(obs.ObservationError, match=r"opensolids\[pdf\]"):
        obs.oliveira(pdf)


def test_oliveira_panel_labels_groups_and_dimensions():
    pages, expected = _example()
    assert reader._extract(pages) == expected
    # Simulate an extractor splitting words and comma decimals.
    assert (
        reader._extract(pages | {111: pages[111].replace("quente", "que nte")})
        == expected
    )
    for page, old, new in (
        (111, "laminadas", "fundidas"),
        (138, "MPa", "GPa"),
        (138, "CuCrZr", "Cu"),
        (138, "A Figura 4.9", ""),
        (138, "-196", "-195"),
        (138, "10 ± 2", "80 ± 2"),
        (142, "500/90", "450/120"),
        (142, "-150", "25"),
        (142, "0,15", "1,15"),
        (141, "uniforme", "total"),
    ):
        assert old in pages[page]
        with pytest.raises(obs.IntegrityError):
            reader._extract(pages | {page: pages[page].replace(old, new)})


def _check(catalog):
    assert len(catalog) == 26 and catalog.pack_id == "local-oliveira"
    assert len(catalog.conditions) == 4 and len(catalog.sources) == 1
    assert Counter(r.T_K for r in catalog.find()) == {
        77.15: 2,
        123.15: 11,
        193.15: 2,
        298.15: 11,
    }
    assert not catalog.find(temperature=77) and not catalog.find(temperature=123)
    assert not catalog.find(property="sigma_y") and not catalog.find(
        property="sigma_uts"
    )
    assert not catalog.find(route="LPBF")
    for r in catalog.find():
        assert r.condition.material == "CuCrZr" and r.condition.route == "wrought"
        assert r.source.sha256 == reader._PDF and "BY-NC-ND" in r.source.rights
        assert r.review_status == "research_only" and r.research_manifest_sha256 is None
        assert (
            r.history["stress_basis"] == "true"
            and r.history["initial_strain_rate_per_s"] == 0.001
        )
        assert r.n is None and r.original["temperature_unit"] == "degC"
        if r.property == "uniform_true_strain":
            assert r.unit == r.unit_SI == "1" and 0 < r.value == r.value_SI < 1
            assert r.uncertainty is None
        else:
            assert r.unit == "MPa" and r.unit_SI == "Pa" and r.value_SI == r.value * 1e6
            assert r.uncertainty_SI == pytest.approx(r.uncertainty * 1e6)
            assert "unspecified" in r.uncertainty_kind
        if r.method == "uniaxial_compression":
            assert "Table 4.1" in r.locator and r.condition.orientation == "unknown"
            assert r.property in ("compressive_yield", "stress_compressive_true_65")
        else:
            assert r.method == "uniaxial_tensile" and "Table 4.2" in r.locator
            assert r.condition.orientation == "rolling direction"
            assert r.property in (
                "sigma_y_true",
                "sigma_uts_true",
                "uniform_true_strain",
            )
            assert ("approximate test temperature" in r.flags) == (r.T_K == 123.15)
    assert not obs.bundled().find(source_id=reader._SID)


def test_local_tables_and_cli_on_invented_data(tmp_path, monkeypatch, capsys):
    pages, expected = _example()

    class Document:
        def __enter__(self):
            self.pages = [
                SimpleNamespace(extract_text=lambda i=i: pages[i])
                for i in range(1, 236)
            ]
            return self

        def __exit__(self, *args):
            return False

    pdf = tmp_path / "input.pdf"
    pdf.write_bytes(b"local test only")
    monkeypatch.setitem(
        sys.modules, "pypdf", SimpleNamespace(PdfReader=lambda *a, **kw: Document())
    )
    monkeypatch.setattr(reader, "_PDF", sha256(pdf.read_bytes()).hexdigest())
    with pytest.raises(obs.IntegrityError, match="verification"):
        obs.oliveira(pdf)
    monkeypatch.setattr(
        reader, "_TABLES", sha256(reader.canonical(expected)).hexdigest()
    )
    catalog = obs.oliveira(pdf)
    _check(catalog)
    assert catalog.get(property="compressive_yield", temperature=77.15).value == 13
    stress = catalog.get(
        property="sigma_uts_true",
        temperature=123.15,
        condition_id="oliveira-tension-500-90",
    )
    assert stress.value == 75 and stress.history["aging_time_min"] == 90
    assert (
        main(
            [
                "observations",
                "--oliveira",
                str(pdf),
                "--property",
                "sigma_y_true",
                "--temperature",
                "-150",
                "--temperature-unit",
                "degC",
            ]
        )
        == 0
    )
    rows = json.loads(capsys.readouterr().out)
    assert {r["value_SI"] for r in rows} == {23e6, 24e6, 25e6}
    assert list(tmp_path.iterdir()) == [pdf]
    pages[142] = pages[142].replace("75 ± 4", "76 ± 4")
    with pytest.raises(obs.IntegrityError, match="verification"):
        obs.oliveira(pdf)


@pytest.mark.skipif(
    not os.getenv("OPENSOLIDS_OLIVEIRA_PDF"),
    reason="Original UFSCar thesis unavailable",
)
def test_original_oliveira_pdf():
    pytest.importorskip("pypdf")
    _check(obs.oliveira(os.environ["OPENSOLIDS_OLIVEIRA_PDF"]))
