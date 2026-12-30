"""Offline checks against silently changing the identity or scale of a TRC fit."""

import json
from decimal import Inexact, localcontext
from pathlib import Path

import pytest
import requests

from opensolids.providers.nist_cryo.mapper import (
    PAGES,
    material_record_from_parsed,
    pack_files,
    records_from_parsed,
)
from opensolids.providers.nist_cryo.parser import parse_material_page
from opensolids.providers.nist_cryo.sync import sync_nist_cryo

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
H304 = f"<h1>Material Properties: {PAGES[0].title}</h1>"
H316 = "<h1>Material Properties: 316 Stainless</h1>"
STEEL = (FIXTURES / "nist_304_live.html").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "heading",
    ["", H304 + H316, f"<!-- {H304} -->{H316}"],
    ids=["missing", "two-grades", "old-grade-in-comment"],
)
def test_staging_requires_one_unambiguous_material(tmp_path, heading):
    body = STEEL.replace(H304, heading)
    assert body != STEEL
    (tmp_path / "nist_304.html").write_text(body, encoding="utf-8")
    output = tmp_path / "out"
    with pytest.raises(ValueError):
        sync_nist_cryo(output, html_dir=tmp_path, max_materials=1)
    assert not output.exists()


def test_hidden_html_never_supplies_an_identity_or_revision():
    hidden = f"{H316}<p>Revised 02/03/2010</p>"
    body = STEEL.replace(
        H304,
        f'<!-- {hidden} --><script>const oldPage = "{hidden}";</script>{H304}',
    )
    assert body != STEEL
    data = parse_material_page(body, PAGES[0].url)
    assert data["name"] == PAGES[0].title and data["revision"] is None
    assert records_from_parsed(data) == records_from_parsed(
        parse_material_page(STEEL, PAGES[0].url)
    )


def test_visible_revisions_cannot_be_disambiguated_by_order():
    body = STEEL.replace(
        H304, f"{H304}<p>Revised 02/03/2010</p><p>Revised 04/05/2025</p>"
    )
    with pytest.raises(ValueError, match="revision"):
        parse_material_page(body, PAGES[0].url)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            "<table class='properties'>",
            "<table class='properties' class='equation'>",
            "table role",
        ),
        (
            '<td style5 style4">1.3982</td>',
            "<td hidden>1.3982</td>",
            "Hidden NIST source field",
        ),
        ('<td style5 style4">1.3982</td>', "", "Incomplete NIST table"),
        (">b</span>", ">a</span>", "Duplicate NIST row"),
        (">b</span>", ">z</span>", "Missing NIST row"),
        (">2</td>", "></td>", "Unexpected NIST table structure"),
        (">4-300</td>", ">-4-300</td>", "Negative Kelvin"),
        (">23</td>", ">4</td>", "plateau boundary"),
        (">.</font></span>", ">23</font></span>", "modulus plateau"),
        ("J/(kg-K)", "J/(g-K)", "cp unit"),
        ("units: GPa", "units: Pa", "Ambiguous NIST branches"),
    ],
)
def test_columns_cannot_shift_or_change_scale(old, new, message):
    body = STEEL.replace(old, new, 1)
    assert body != STEEL
    with pytest.raises(ValueError, match=message):
        parse_material_page(body, PAGES[0].url)


@pytest.mark.parametrize("value", ["3.9999999999999999999", "4.0000000000000000001"])
def test_changed_domain_does_not_round_onto_reviewed_kelvin(value):
    assert float(value) == 4.0
    body = STEEL.replace(">4-300</td>", f">{value}-300</td>", 1)
    assert body != STEEL
    with pytest.raises(ValueError):
        records_from_parsed(parse_material_page(body, PAGES[0].url))


def test_expansion_coefficient_requires_explicitly_unused_high_orders_and_ppm():
    # Exercise the seven-term TRC expansion layout using synthetic coefficients.
    body = (
        STEEL.replace("Thermal Conductivity", "Expansion Coefficient")
        .replace("W/(m-K)", "10<sup>-6</sup>/K")
        .replace("0.1650", "---")
        .replace("-0.0199", "---")
    )
    curve = parse_material_page(body, PAGES[0].url)["properties"]["alpha"]
    assert curve["units"] == "1/K"
    assert curve["model"]["coefficients"] == [
        -7.4087,
        1.3982,
        0.2543,
        -0.626,
        0.2334,
        0.4256,
        -0.4658,
    ]
    for bad in (
        body.replace("---", "0.1650", 1),
        body.replace("-6</sup>/K", "-5</sup>/K"),
    ):
        with pytest.raises(ValueError):
            parse_material_page(bad, PAGES[0].url)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Specific Heat", "Thermal Conductivity"),
        ("a1 = 0.090", "a2 = 0.090"),
        ("a2*(log10(T))^2", "a2*(log10(T))^3"),
        ("Data range:", "Test dates:"),
        ("Units: Pa", "Units: GPa"),
    ],
)
def test_numbered_sections_require_exact_equation_columns_and_si(old, new):
    page = (FIXTURES / "nist_6061_fixture.html").read_text(encoding="utf-8")
    assert old in page
    with pytest.raises(ValueError):
        parse_material_page(page.replace(old, new, 1), PAGES[2].url)


def _reviewed_page(slug):
    page = next(p for p in PAGES if p.slug == slug)
    reference = json.loads((FIXTURES / "verification/nist_reference.json").read_bytes())
    fits = []
    for row in reference["fits"]:
        if row.pop("url") == page.url:
            _, _, rrr = row.pop("id").partition("-rrr")
            row.pop("segment")
            if rrr:
                row["rrr"] = int(rrr)
            fits.append(row)
    return {
        "name": page.title,
        "url": page.url,
        "revision": page.revision,
        "fits": fits,
    }


def test_mapper_keeps_the_source_heading_separate_from_the_corrected_in718_alias():
    parsed = _reviewed_page("inconel-718")
    material, source = material_record_from_parsed(parsed)
    assert (
        "N107718" in source["title"] and "N07718" in source["metadata"]["identity_note"]
    )
    assert (
        "UNS N07718" in material["aliases"] and "UNS N107718" not in material["aliases"]
    )
    # A corrected upstream heading is a new edition requiring explicit review.
    parsed["name"] = parsed["name"].replace("N107718", "N07718")
    with pytest.raises(ValueError, match="heading"):
        records_from_parsed(parsed)


def test_mapper_retains_every_rrr_and_refuses_reordered_columns():
    parsed = _reviewed_page("oxygen-free-copper")
    records = records_from_parsed(parsed)
    assert "k" not in records[0][0]["properties"]
    assert {s["metadata"]["rrr_value"] for _, s in records[1:]} == {
        50,
        100,
        150,
        300,
        500,
    }
    with pytest.raises(ValueError, match="multiple RRR"):
        material_record_from_parsed(parsed)
    with pytest.raises(ValueError, match="Duplicate NIST source"):
        pack_files([*records, records[1]])
    fits = parsed["fits"]
    fits[0], fits[1] = fits[1], fits[0]
    with pytest.raises(ValueError, match="column values or layout"):
        records_from_parsed(parsed)


def test_invalid_offline_inputs_never_fall_back_to_network(monkeypatch, tmp_path):
    def forbidden():
        pytest.fail("invalid staging input opened a network session")

    monkeypatch.setattr(requests, "Session", forbidden)
    output = tmp_path / "stage"
    for limit in (True, 0, -1, 1.5):
        with pytest.raises(ValueError, match="positive integer"):
            sync_nist_cryo(output, max_materials=limit)
    with pytest.raises(ValueError, match="directory"):
        sync_nist_cryo(output, html_dir=FIXTURES / "nist_304_live.html")
    assert not output.exists()


def test_low_precision_decimal_context_cannot_change_nist_si_coefficients():
    page = next(p for p in PAGES if p.filename == "nist_6061")
    body = (FIXTURES / "nist_6061_live.html").read_text(encoding="utf-8")
    expected = parse_material_page(body, page.url)
    with localcontext() as context:
        context.prec = 3
        context.traps[Inexact] = True
        assert parse_material_page(body, page.url) == expected
