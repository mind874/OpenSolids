"""Exercise the optional local UEPG reader without bundling the original table."""

from __future__ import annotations

import json
import os
import sys
from hashlib import sha256
from types import SimpleNamespace

import pytest

from opensolids import observations as obs
from opensolids.cli.main import main
from opensolids.observations import _pereira as reader


def test_check_pdf_before_parser_or_network(tmp_path, monkeypatch, capsys):
    pdf = tmp_path / "source.pdf"
    for candidate in (tmp_path, pdf):
        with pytest.raises(obs.IntegrityError, match="5943"):
            obs.pereira(candidate)
    pdf.write_bytes(b"%PDF-incorrect")
    monkeypatch.setitem(sys.modules, "pypdf", None)
    with pytest.raises(obs.IntegrityError, match="digest"):
        obs.pereira(pdf)
    assert main(["observations", "--pereira", str(pdf)]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "IntegrityError"
    with pytest.raises(SystemExit):
        main(["observations", "--pereira", str(pdf), "--low-temperature"])
    monkeypatch.setattr(reader, "_PDF", sha256(pdf.read_bytes()).hexdigest())
    with pytest.raises(obs.ObservationError, match=r"opensolids\[pdf\]"):
        obs.pereira(pdf)
    assert not obs.bundled().find(pack_id="local-pereira")


def _invented_table():
    groups = ("Forjada envelhecida", "MA as built", "MA envelhecida")
    temps = (("ambiente", "RT"), ("− 75 °C", "-75"), ("-180°C", "-180"))
    expected = []
    page = "Tabela 6 - Limite de escoamento (MPa) Limite de resistência (MPa)"
    for i, group in enumerate(groups):
        for j, (label, temperature) in enumerate(temps):
            # Small invented consecutive values keep order and substitutions visible.
            x = 10 + 3 * i + j
            expected.append((group, temperature, str(x), str(x + 20)))
            page += f" {group} ({label}) {x} {x + 20}"
    return page, expected


def test_table_reader_rejects_changed_groups_or_control_bytes(monkeypatch):
    text, expected = _invented_table()
    with pytest.raises(obs.IntegrityError):
        reader._rows(text)
    monkeypatch.setattr(
        reader, "_TABLE", sha256(reader.canonical(expected)).hexdigest()
    )
    assert reader._rows(text) == expected
    assert reader._rows(text.replace("(− 75 °C)", "( − 75 °C )")) == expected
    for malformed in (
        text.replace("Tabela 6", "Tabela 7"),
        text.replace("(MPa)", "(GPa)"),
        text.replace("10 30", "10 31"),
        text.replace("10 30", "30 10"),
        text.replace("MA as built", "MA envelhecida"),
        text.replace("− 75 °C", "-180°C", 1),
        text + " MA as built (ambiente) 12 33",
    ):
        with pytest.raises(obs.IntegrityError):
            reader._rows(malformed)


def _check(catalog):
    assert len(catalog) == 18 and catalog.pack_id == "local-pereira"
    assert len(catalog.find(held=True)) == len(catalog.find(held=False)) == 9
    assert set(catalog.conditions) == {
        "pereira-lpbf-aged",
        "pereira-lpbf-as-built",
        "pereira-forged-aged",
    }
    for key in ("sigma_y", "sigma_uts"):
        for t in (93.15, 198.15, "RT"):
            rows = catalog.find(property=key, temperature=t)
            assert (
                len(rows) == 3 and sum(r.condition.route == "LPBF" for r in rows) == 2
            )
            for r in rows:
                assert r.held == (key == "sigma_uts")
                assert r.n is None and r.history["specimens_per_condition"] == 3
                assert r.unit_SI == "Pa" and r.value_SI == r.value * 1e6
                assert r.research_manifest_sha256 is None and r.pilot_sha256 is None
                assert "BY-NC-ND" in r.source.rights and r.source.sha256 == reader._PDF
                if t == "RT":
                    assert r.T_K is None
    assert not catalog.find(temperature=298.15)
    assert not obs.bundled().find(source_id=reader._SID)


def test_method_checks_filtering_and_cli_on_invented_pdf(monkeypatch, tmp_path, capsys):
    text, expected = _invented_table()
    pages = {
        53: "EOS M280",
        57: "980°C 720°C 620°C",
        59: "3 corpos ASTM E8 0,5 mm/min -180°C -75°C",
        101: text,
    }

    class Document:
        def __enter__(self):
            self.pages = [
                SimpleNamespace(extract_text=lambda i=i: pages[i])
                for i in range(1, 116)
            ]
            return self

        def __exit__(self, *args):
            return False

    pdf = tmp_path / "input.pdf"
    pdf.write_bytes(b"local fixture")
    monkeypatch.setitem(
        sys.modules, "pypdf", SimpleNamespace(PdfReader=lambda *a, **kw: Document())
    )
    monkeypatch.setattr(reader, "_PDF", sha256(pdf.read_bytes()).hexdigest())
    monkeypatch.setattr(
        reader, "_TABLE", sha256(reader.canonical(expected)).hexdigest()
    )
    _check(obs.pereira(pdf))
    assert (
        main(
            [
                "observations",
                "--pereira",
                str(pdf),
                "--unheld",
                "--route",
                "LPBF",
                "--temperature",
                "-180",
                "--temperature-unit",
                "degC",
            ]
        )
        == 0
    )
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 2 and {r["property"] for r in rows} == {"sigma_y"}
    assert {r["T_K"] for r in rows} == {93.15}
    assert list(tmp_path.iterdir()) == [pdf]
    pages[53] = "unidentified machine"
    with pytest.raises(obs.IntegrityError, match="procedure"):
        obs.pereira(pdf)


@pytest.mark.skipif(
    not os.getenv("OPENSOLIDS_PEREIRA_PDF"), reason="Original UEPG thesis unavailable"
)
def test_original_pereira_pdf():
    pytest.importorskip("pypdf")
    _check(obs.pereira(os.environ["OPENSOLIDS_PEREIRA_PDF"]))
