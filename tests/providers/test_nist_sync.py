from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from opensolids.providers.nist_cryo.mapper import (
    PAGES,
    material_record_from_parsed,
    records_from_parsed,
)
from opensolids.providers.nist_cryo.parser import parse_material_page
from opensolids.providers.nist_cryo.sync import sync_nist_cryo

FIXTURES = Path("tests/fixtures")
PACK = Path("packages/opensolids_data_nist_cryo/src/opensolids_data_nist_cryo")
PAGE = (FIXTURES / "nist_304_live.html").read_text()


def test_pinned_live_pages_match_rebuilt_records():
    for grade, page in (("304", PAGES[0]), ("6061", PAGES[2])):
        parsed = parse_material_page(
            (FIXTURES / f"nist_{grade}_live.html").read_text(), page.url
        )
        mat, src = material_record_from_parsed(parsed)
        assert mat == json.loads((PACK / f"materials/nist_{grade}.json").read_bytes())
        assert src == json.loads((PACK / f"sources/nist_{grade}.json").read_bytes())


@pytest.mark.parametrize(
    ("fragment", "corruption"),
    [
        ("-1.4087", ""),
        ("-1.4087", "1e999"),
        ("-1.4087", "-1.4087?"),
        ("-300.04", "."),
        ("GPa", "psi"),
        ("L<sub>293", "L<sub>294"),
        ("5-57", "5-56"),
        ("5-57", "5-58"),
        ("5-57", "57-5"),
        ("1-300", "1-2"),
        ("5-65", "5-56"),
        ("1-300", "1-300F"),
        ("Specific Heat", "Unknown Property"),
        ("class='equation'", "class='unknown'"),
    ],
)
def test_unparseable_columns_are_rejected(fragment, corruption):
    assert fragment in PAGE
    with pytest.raises(ValueError):
        parse_material_page(PAGE.replace(fragment, corruption), PAGES[0].url)


def test_rrr_table_keeps_every_column_separate():
    # Two conductivity columns using the TRC low/high layout. No default RRR.
    fields = [
        ("", "Thermal Conductivity<br>RRR = 50", "Thermal Conductivity<br>RRR = 100"),
        ("UNITS", "W/(m-K)", "W/(m-K)"),
        ("a", "1.8743", "2.2154"),
        ("b", "-0.41538", "-0.47461"),
        ("c", "-0.6018", "-0.88068"),
        ("d", "0.13294", "0.13871"),
        ("e", "0.26426", "0.29505"),
        ("f", "-0.0219", "-0.02043"),
        ("g", "-0.051276", "-0.04831"),
        ("h", "0.0014871", "0.001281"),
        ("i", "0.003723", "0.003207"),
        ("low range", "4K", "4K"),
        ("high range", "300K", "300K"),
        ("curve fit % error relative to data", "2", "1"),
    ]
    html = "<h1>OFHC Copper</h1><table class='properties'>"
    for row in fields:
        html += "<tr><td>" + "</td><td>".join(row) + "</td></tr>"
    html += (
        "</table><table class='equation'>Curve fit equation of the form: "
        "log10 k = (a + cT^0.5 + eT + gT^1.5 + iT^2)/(1 + bT^0.5 + dT + fT^1.5 + hT^2)"
        "</table>"
    )
    parsed = parse_material_page(html, PAGES[-1].url)
    assert parsed["properties"] == {}
    assert set(parsed["variants"]) == {50, 100}
    for rrr in (50, 100):
        path = PACK / f"materials/nist_ofhc_rrr{rrr}_k.json"
        assert (
            parsed["variants"][rrr]["k"]["model"]
            == json.loads(path.read_bytes())["properties"]["k"]["model"]
        )
    with pytest.raises(ValueError):
        records_from_parsed(parsed)
    for bad in ("+ hT^3)", "+ hT^2)+z"):
        with pytest.raises(ValueError):
            parse_material_page(html.replace("+ hT^2)", bad), PAGES[-1].url)
    with pytest.raises(ValueError):
        parse_material_page(html.replace("RRR = 100", "RRR = 50"), PAGES[-1].url)


def _serve(monkeypatch, html, status=200):
    def get(self, url, *, timeout, allow_redirects):
        assert url == PAGES[0].url and timeout == 30 and not allow_redirects
        return SimpleNamespace(text=html, content=html.encode(), status_code=status)

    monkeypatch.setattr(requests.Session, "get", get)


def test_sync_does_not_replace_existing_files(monkeypatch, tmp_path):
    _serve(monkeypatch, PAGE)
    result = sync_nist_cryo(tmp_path, max_materials=1)
    assert result["record_counts"] == {"materials": 1, "sources": 1}
    assert result["status"] == "staged"
    assert result["staging_html_sha256"] == {
        PAGES[0].url: hashlib.sha256(PAGE.encode()).hexdigest()
    }
    for directory in ("materials", "sources"):
        path = f"{directory}/nist_304.json"
        assert (tmp_path / path).read_bytes() == (PACK / path).read_bytes()
    with pytest.raises(ValueError, match="empty"):
        sync_nist_cryo(tmp_path, max_materials=1)


@pytest.mark.parametrize(
    "html,status",
    [
        (PAGE.replace("-1.4087", "-1.4088"), 200),
        (PAGE.replace("304 Stainless", "316 Stainless"), 200),
        (PAGE + "<p>revised 01/01/2099</p>", 200),
        (PAGE, 302),
        (PAGE, 403),
    ],
)
def test_sync_fails_closed_before_writing(monkeypatch, tmp_path, html, status):
    _serve(monkeypatch, html, status)
    with pytest.raises(ValueError):
        sync_nist_cryo(tmp_path, max_materials=1)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("timeout", [0, -1, True, float("inf"), float("nan"), None])
def test_nist_timeout_must_be_bounded(timeout, tmp_path):
    with pytest.raises(ValueError, match="timeout"):
        sync_nist_cryo(tmp_path, timeout=timeout)
    assert not list(tmp_path.iterdir())


def test_saved_html_stage_checks_exact_same_source_and_never_connects(
    monkeypatch, tmp_path, capsys
):
    from opensolids.cli.main import main

    def no_client():
        raise AssertionError("Saved HTML mode opened a network session")

    monkeypatch.setattr(requests, "Session", no_client)
    source = tmp_path / "pages"
    source.mkdir()
    dst = tmp_path / "out"
    command = ["sync", "nist-cryo", "--html-dir", str(source), "--output", str(dst)]
    for body in (
        None,
        b"\xff",
        PAGE.replace("0.4256", "0.4257").encode(),
        PAGE.encode(),
    ):
        # Even a valid first page cannot stage a complete set if another is absent.
        if body is not None:
            (source / "nist_304.html").write_bytes(body)
        assert main(command) == 2
        assert json.loads(capsys.readouterr().err)["message"]
        assert not dst.exists()

    assert main([*command, "--max-materials", "1"]) == 0
    manifest = json.loads(capsys.readouterr().out)
    assert manifest["staging_input"] == "saved_html" and manifest["status"] == "staged"
    assert manifest["staging_html_sha256"] == {
        PAGES[0].url: hashlib.sha256(PAGE.encode()).hexdigest()
    }
    assert json.loads((dst / "manifest.json").read_bytes()) == manifest
    assert (dst / "materials/nist_304.json").read_bytes() == (
        PACK / "materials/nist_304.json"
    ).read_bytes()


def test_online_stage_rechecks_destination_after_request(monkeypatch, tmp_path):
    def changed(*args, **kwargs):
        (tmp_path / "important").write_text("preserve")
        return SimpleNamespace(content=PAGE.encode(), status_code=200)

    monkeypatch.setattr(requests.Session, "get", changed)
    with pytest.raises(ValueError, match="empty"):
        sync_nist_cryo(tmp_path, max_materials=1)
    assert [p.name for p in tmp_path.iterdir()] == ["important"]
