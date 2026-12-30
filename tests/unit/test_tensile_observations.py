"""Keep group summaries, individual slopes, repeated figures and held peaks distinct."""

import math
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest

import opensolids as osl
from opensolids import observations as obs
from opensolids.units import UREG

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def db():
    return obs.tensile()


def test_am_tension_inventory(db):
    assert db.pack_id == "tensile"
    assert len(db) == len({r.row_id for r in db.find()}) == 92
    assert len(db.conditions) == 17
    assert Counter(r.source_id for r in db.find()) == {
        "as-di": 6,
        "gc-mahtabi": 60,
        "ns-718-sonntag": 20,
        "lc-biffi": 6,
    }
    assert Counter(r.temperature_kind for r in db.find()) == {"RT": 66, "numeric": 26}
    assert Counter(r.method for r in db.find()) == {
        "tensile_elastic_slope": 4,
        "uniaxial_tensile": 76,
        "hollomon_fit": 12,
    }
    for source in db.sources.values():
        assert (
            source.attribution["license_url"]
            == "https://creativecommons.org/licenses/by/4.0/"
        )
        assert source.attribution["doi"] == source.doi
        assert len(source.sha256) == 64
    for row in db.find():
        assert db.get(row.row_id).source is db.sources[row.source_id]
        assert row.condition.route in {"LPBF", "LP-DED"}
        assert row.value_SI == pytest.approx(
            UREG.Quantity(row.value, row.unit).to(row.unit_SI).magnitude
        )
        if row.uncertainty is not None:
            assert row.uncertainty_SI == pytest.approx(
                UREG.Quantity(row.uncertainty, row.unit).to(row.unit_SI).magnitude
            )
    assert not db.find(route="wrought") and not db.find(material="Al6061-T6")
    assert not db.find(temperature="unknown") and not db.find(temperature=298.15)
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(material="IN718", property="E", temperature=923.15)


def test_grcop_exponents_are_fits_without_a_numeric_temperature(db):
    rows = db.find(source_id="gc-mahtabi")
    groups = {r.history["group_id"]: r.n for r in rows}
    assert len(groups) == 12 and sum(groups.values()) == 128
    assert len(db.find(route="LP-DED")) == 10
    assert len(db.find(material="GRCop-84", route="LPBF")) == 10
    for r in rows:
        assert r.n == r.history["group_size"] and r.specimen_id is None
        assert r.temperature_kind == "RT" and r.T_K is None
        assert "inferred" in r.history["chemistry_link"]
        assert r.condition.state == "unknown"
        if r.property == "strain_hardening_exponent":
            assert r.basis == "fit" and r.uncertainty is None
            assert r.value == r.value_SI and r.unit == "1"
            assert "group" in r.history["fit_scope"]
        else:
            assert r.basis == "measured"
            assert r.uncertainty > 0 and "unspecified" in r.uncertainty_kind
    s5 = db.get(condition_id="gc-mahtabi-s5", property="elongation")
    assert (s5.value, s5.uncertainty) == (19.83, 10.41)
    assert s5.value_SI == pytest.approx(0.1983)
    assert db.get(condition_id="gc-mahtabi-s9", property="sigma_y").value == 261
    assert db.get(condition_id="gc-mahtabi-s10", property="sigma_uts").value == 446
    assert (
        db.get(
            condition_id="gc-mahtabi-s11", property="strain_hardening_exponent"
        ).value
        == 0.292
    )
    for route, expected in (
        ("LP-DED", 2),
        ("DED", 2),
        ("WAAM", 0),
        ("LPBF", 8),
        ("AM", 10),
    ):
        proof = osl.coverage(
            "GRCop-42", route=route, temperature="RT", property_key="sigma_y"
        )["properties"]["sigma_y"]
        assert (
            proof["observations"]["matching"] == expected and not proof["reference_ids"]
        )
    with pytest.raises(obs.AmbiguousObservation):
        db.get(material="GRCop-84", temperature="RT", property="E")


@pytest.mark.parametrize(
    ("specimen", "degC", "expected"),
    [
        ("PBF-LB/M 11", 20, (203, 1223, 1413, 21, 28)),
        ("PBF-LB/M 13", 20, (191, 1221, 1402, 21.5, 30)),
        ("PBF-LB/M 17", 650, (155, 1014, 1087, 9, 14)),
        ("PBF-LB/M 20", 650, (154, 1001, 1074, 8, 13)),
    ],
)
def test_sonntag_individual_tests_and_digest_scope(db, specimen, degC, expected):
    rows = db.find(temperature=UREG.Quantity(degC, "degC"), specimen_id=specimen)
    assert len(rows) == 5
    props = {r.property: r.value for r in rows}
    assert (
        tuple(
            props[key]
            for key in ("E", "sigma_y", "sigma_uts", "elongation", "reduction_area")
        )
        == expected
    )
    assert all(
        r.n == 1 and r.uncertainty is None and "file unverified" in r.flags
        for r in rows
    )
    slope = db.get(specimen_id=specimen, property="E")
    assert slope.method == "tensile_elastic_slope"
    assert slope.history["gauge_length_mm"] == (25 if degC == 20 else 21)
    assert (
        slope.source.sha256
        == sha256((ROOT / "tools/data/sonntag2024.json").read_bytes()).hexdigest()
    )
    assert "transcription" in slope.source.attribution["sha256_basis"]
    assert "api.crossref.org" in slope.support[1]["url"]
    assert not db.find(specimen_id="REF 20")
    assert not db.find(material="IN718", temperature="RT")
    assert not db.find(
        specimen_id=specimen, temperature=math.nextafter(slope.T_K, math.inf)
    )


@pytest.mark.parametrize(
    ("state", "strength", "peak"), [("ab", 230, 243), ("ht", 265, 260)]
)
def test_biffi_graphs_never_replace_printed_values(db, state, strength, peak):
    query = {"condition_id": "lc-biffi-" + state, "temperature": "RT"}
    uts = db.get(**query, property="sigma_uts")
    assert uts.value == strength and uts.history["figure_6_peak_approx_MPa"] == peak
    assert uts.uncertainty is None and uts.n is None
    assert uts.held and set(uts.holds) == {"biffi-curve"}
    assert {r.property for r in db.find(**query, held=False)} == {
        "sigma_y",
        "elongation",
    }
    assert not db.find(source_id="lc-biffi", property="k")
    assert not db.find(material="CuCrZr", temperature=293.15)


def test_aluminum_standard_deviations_carry_separate_reading_allowances(db):
    rows = db.find(material="AlSi10Mg", temperature=UREG.Quantity(392, "degF"))
    assert len(rows) == 6
    assert not db.find(material="AlSi10Mg", temperature=472.15)
    assert not db.find(material="AlSi10Mg", temperature="RT")
    for row in rows:
        assert row.T_K == 473.15 and row.n is None and row.history["min_tests"] == 4
        assert row.history[
            "temperature_tolerance_degC"
        ] == 5 and row.statistic.startswith("mean")
        assert "10.3390/met13020263" in row.history["spread_source"]
        assert row.support[1]["url"].endswith("metals-13-00263-v2.pdf")
        if row.uncertainty is None:
            assert (row.condition_id, row.property) == ("as-di-t5", "sigma_uts")
            continue
        assert "digitized spread" in row.flags and "approximate" in row.uncertainty_kind
        h = row.history
        digitized = (
            (h["bottom_px"] - h["top_px"]) * h["scale_max"] / (2 * h["scale_height_px"])
        )
        assert abs(digitized - row.uncertainty) < h["reading_allowance"]
    ext = db.get(condition_id="as-di-t6r", property="elongation")
    assert ext.uncertainty_SI == pytest.approx(0.024) and ext.value_SI == pytest.approx(
        0.114
    )
    assert ext.history["reading_allowance"] == 0.2
    assert db.get(condition_id="as-di-t5", property="sigma_y").uncertainty_SI == 9e6
