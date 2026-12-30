"""Protect the GRCop sample assignments, definitions and exact reported setpoints."""

from __future__ import annotations

import importlib.util
import json
import math
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest

import opensolids as osl
from opensolids.observations import (
    AmbiguousObservation,
    IntegrityError,
    UnsupportedRequest,
    _load,
)
from opensolids.observations._expansion import expansion
from opensolids.units import UREG

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".research-work"
DATABASE = WORK / "evidence.sqlite"
BUILDER = ROOT / "tools/expansion_observations.py"
SAMPLES = ("42-1", "42-4", "42-5", "42-7", "84-1", "84-2")


@pytest.fixture(scope="module")
def db():
    return expansion()


def test_source_and_pack(db):
    assert db.pack_id == "expansion"
    assert len(db) == len({r.row_id for r in db.find()}) == 192
    assert set(db.sources) == {"sx-chen"}
    source = db.sources["sx-chen"]
    assert source.doi == "10.1016/j.mtcomm.2023.106665"
    assert source.url.endswith("1-s2.0-S2352492823013569-mmc1.docx")
    assert (
        source.sha256
        == "df56583d5ca69475baac8cc6cd06c10e5e509e649e13d4e8dfb7b4aaa9e9527e"
    )
    assert (
        source.attribution["license_url"]
        == "https://creativecommons.org/licenses/by/4.0/"
    )
    assert source.attribution["supplement_terms"].endswith(
        "standard-cc-by-jpla.pdf#page=2"
    )
    assert "Yehong Chen" in source.attribution["authors"]
    assert source.attribution["changes"]
    assert Counter(r.condition.material for r in db.find()) == {
        "GRCop-42": 128,
        "GRCop-84": 64,
    }
    # Historical IDs, temperature locators and exact source precision are stable.
    text = "\n".join(f"{r.row_id} {r.original['value']} {r.locator}" for r in db.find())
    assert (
        sha256(text.encode()).hexdigest()
        == "b7b100c82b0b7a7fd8303910d259872f718865b4fd566239604adc9c77b5c8cb"
    )
    for r in db.find():
        assert r.pack_id == "expansion" and r.revision == db.revision
        assert r.dependencies == ("sx-chen",) and r.split_block == "kt-bhandari"
        assert r.research_manifest_sha256 and r.pilot_sha256 is None
        assert r.support[0]["sha256"] == source.sha256
        assert r.support[1]["sha256"] == r.history["table"]["sha256"]
        assert r.support[2]["sha256"] == r.history["verification_plot"]["sha256"]
        assert r.event_observed is r.right_censored is None
        assert json.loads(json.dumps(r.as_dict(), allow_nan=False)) == r.as_dict()


def test_samples_endpoints_cycles_and_units(db):
    groups = db.discover(
        route="LPBF", method="push_rod_dilatometry", orientation="unknown"
    )
    assert {g.condition_id for g in groups} == {"sx-" + s for s in SAMPLES}
    assert len(groups) == 6
    for group in groups:
        assert len(group.row_ids) == 32 and group.held_count == 16
        assert group.properties == ("alpha", "alpha_mean")
        assert group.temperatures_K == tuple(t + 273.15 for t in range(100, 851, 50))
        assert group.room_temperature_count == group.unknown_temperature_count == 0
        assert group.condition.material == group.condition.grade
        assert group.condition.state == "thermally cycled, prior treatment unknown"
        assert group.condition.form == "feature build plate coupon"
    for r in db.find():
        history = r.history
        assert history["sample_label"] == r.specimen_id == "GRCop-" + r.condition_id[3:]
        assert history["cycle_count"] == 3
        assert history["averaged_cycles"] == (2, 3) and history["excluded_cycles"] == (
            1,
        )
        assert history["direction"] == "heating" and history["atmosphere"] == "argon"
        assert history["pretest_treatment"] is history["heating_rate_K_per_min"] is None
        assert history["nominal_length_mm"] == (20, 22)
        assert "Alumina" in history["instrument_correction"]
        assert r.original["temperature_unit"] == "degC"
        assert r.T_K == int(r.original["temperature"]) + 273.15
        assert r.n is r.uncertainty is r.uncertainty_SI is None
        assert r.uncertainty_kind == ""
        assert r.basis == "derived" and r.statistic == "mean of heating cycles 2 and 3"
        assert r.unit == "ppm/K" and r.unit_SI == "1/K"
        assert r.value_SI == pytest.approx(r.value * 1e-6, rel=2e-15, abs=0)
        assert history["table"]["printed_unit"] == "ppm/°C"
        assert (
            db.get(
                r.row_id,
                temperature=UREG.Quantity(int(r.original["temperature"]), "degC"),
            ).row_id
            == r.row_id
        )
        assert not db.find(row_id=r.row_id, temperature=math.nextafter(r.T_K, math.inf))


def test_only_secants_have_interval_reference_and_only_local_slopes_are_held(db):
    secants = db.find(
        property="alpha_mean",
        held=False,
        expansion_kind="secant",
        reference_temperature=293.15,
    )
    locals_ = db.find(
        property="alpha",
        held=True,
        hold_id="chen-heading",
        expansion_kind="instantaneous from strain slope",
    )
    assert len(secants) == len(locals_) == 96
    assert len(db.find(reference_temperature=UREG.Quantity(68, "degF"))) == 96
    assert not db.find(reference_temperature=293.0)
    assert not db.find(property="alpha", reference_temperature=293.15)
    assert not db.find(property="alpha", held=False)
    assert not db.find(property="eps_th")
    assert not db.find(material="SS316L")
    for r in secants:
        assert r.history["secant_reference_degC"] == 20
        assert r.history["local_slope_points"] is None
        assert r.history["table"]["appendix"] == "A"
        assert r.history["temperature_role"] == "upper endpoint"
        assert r.review_status == "observation_only"
    for r in locals_:
        assert r.reference_K is r.history["secant_reference_degC"] is None
        assert r.history["local_slope_points"] == 5
        assert r.history["local_slope_spacing_K"] is None
        assert r.history["temperature_role"] == "local setpoint"
        assert r.history["table"]["appendix"] == "B"
        assert r.history["table"]["caption_kind"] == "instantaneous"
        assert r.history["table"]["internal_heading"] == "Average CTE"
        assert "specific hold" in r.flags and r.review_status == "hold"
        assert tuple(r.holds) == ("chen-heading",)


def test_crosscheck_reordered_specimen_columns_at_500_degrees(db):
    # Each row is specimen-column number (ignoring temperature), text x, value, plot.
    controls = {
        "42-1": ((1, 161, 17.12, "E(a)"), (5, 590, 18.84, "G(a)")),
        "42-4": ((4, 401, 17.58, "E(d)"), (1, 198, 18.95, "G(d)")),
        "42-5": ((5, 481, 17.66, "E(e)"), (6, 688, 19.55, "G(e)")),
        "42-7": ((7, 641, 17.15, "E(g)"), (4, 492, 19.28, "G(g)")),
        "84-1": ((8, 721, 16.35, "F(a)"), (8, 884, 18.51, "H(a)")),
        "84-2": ((9, 801, 16.67, "F(b)"), (9, 982, 18.43, "H(b)")),
    }
    for label, pair in controls.items():
        for prop, y, expected in zip(
            ("alpha_mean", "alpha"), (312, 369), pair, strict=True
        ):
            row = db.get(
                property=prop,
                temperature=UREG.Quantity(932, "degF"),
                specimen_id="GRCop-" + label,
            )
            col, x, v, panel = expected
            assert row.value == v
            assert row.history["table"]["specimen_column"] == col
            assert row.history["table"]["emf_text_xy"] == (x, y)
            assert row.history["verification_plot"]["panel"] == panel
    assert db.get("3067b37c410c33e6409ff7c4").value_SI == 17.12e-6
    assert db.get("e80eb72d76304c8581afbd9f").held
    assert (
        db.get(
            condition_id="sx-42-5", temperature=373.15, property="alpha_mean"
        ).original["value"]
        == "9.50"
    )


def test_nonphysical_queries_and_unreviewed_uses_are_not_substituted(db):
    for t in (25, 50, 125, 900, 950, 1000):
        assert not db.find(temperature=UREG.Quantity(t, "degC"))
    for label in (2, 3, 6, 8):
        assert not db.find(specimen_id=f"GRCop-42-{label}")
    assert not db.find(temperature="RT") and not db.find(temperature="unknown")
    for q in (
        {"route": "wrought"},
        {"state": "HIP"},
        {"state": "as built"},
        {"orientation": "vertical"},
    ):
        assert not db.find(**q)
    with pytest.raises(AmbiguousObservation):
        db.get(condition_id="sx-42-1", temperature=773.15)
    with pytest.raises(UnsupportedRequest):
        db.evaluate(property="alpha_mean", temperature=773.15)
    with pytest.raises(UnsupportedRequest):
        db.allowable(property="alpha")
    with pytest.raises(KeyError):
        osl.point("3067b37c410c33e6409ff7c4", purpose="reference")
    row = db.get("3067b37c410c33e6409ff7c4")
    with pytest.raises(TypeError):
        row.history["table"]["appendix"] = "B"


def test_pack_rejects_edited_bytes(monkeypatch):
    original = _load._pack_bytes
    monkeypatch.setattr(_load, "_pack_bytes", lambda name: original(name) + b"\n")
    with pytest.raises(IntegrityError, match="Digest mismatch"):
        expansion()


@pytest.mark.skipif(
    not (DATABASE.is_file() and BUILDER.is_file()),
    reason="Needs offline research checkout",
)
def test_builder_is_reproducible_and_preserves_historical_holds(db):
    archive = osl.observations.open_research(DATABASE)
    for row in db.find():
        old = archive.get(row.row_id)
        assert row.holds == old.holds and row.locator == old.locator
        assert row.original == old.original and row.T_K == old.T_K
        assert row.reference_K == old.reference_K and row.value_SI == old.value_SI
    result = subprocess.run(
        [sys.executable, "-B", str(BUILDER)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert db.revision in result.stdout


@pytest.mark.skipif(
    not all(p.is_file() for p in (BUILDER, DATABASE, WORK / "ss_expansion/chen.docx")),
    reason="Needs local Chen supplement and research index",
)
def test_builder_checks_emf_text_locations_and_every_blue_marker(db):
    if importlib.util.find_spec("pymupdf") is None:
        pytest.skip("Optional PDF reader required by the builder")
    result = subprocess.run(
        [sys.executable, "-B", str(BUILDER), "--raw", str(WORK)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert db.revision in result.stdout
    assert "Verified 192 positioned cells and 12 plots" in result.stdout
