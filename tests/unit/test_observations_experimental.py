"""Additional observed conditions must never be substituted for a provider model."""

import json
from collections import Counter

import pytest

from opensolids import observations as obs
from opensolids.observations import _load


@pytest.fixture(scope="module")
def experiments():
    return obs.experimental()


def test_distinct_curated_experiments(experiments):
    db = experiments
    assert db.pack_id == "experimental" and len(db) == 451 and len(db.conditions) == 41
    assert Counter(r.source_id for r in db.find()) == {
        "ss-bam": 387,
        "cp-pacheco": 9,
        "ni-718-surface": 12,
        "aa-hosseini": 18,
        "lc-lehmhus": 16,
        "lc-zheng": 9,
    }
    assert {r.row_id for r in db.find()}.isdisjoint(
        r.row_id for r in obs.pilot().find()
    )
    assert len(db.find(held=True)) == 61
    assert len(db.find(temperature="unknown")) == 27
    assert len(db.find(temperature="RT")) == 37
    assert all(
        s.attribution["license"] == "CC BY 4.0"
        and s.attribution["authors"]
        and s.attribution["doi"] == s.doi
        and s.sha256
        for s in db.sources.values()
    )
    assert not db.find(source_id="dur-al-life")
    assert all(r.value_SI is not None and not r.loading for r in db.find())


def test_resonance_only_and_missing_modes(experiments):
    db = experiments
    assert len(db.find(material="SS316L", route="LPBF")) == 324
    assert len(db.find(material="SS316L", route="wrought")) == 63
    assert not db.find(material="SS316L", method="uniaxial_tensile")
    assert not db.find(material="SS316")
    assert not db.find(material="SS316L", property="nu")
    assert len(db.find(method="mass_and_dimensions")) == 18
    bar = db.get(specimen_id="St_W_50_h_1", property="E", temperature=1073.15)
    assert bar.value == 157 and bar.unit == "GPa" and bar.method == "dynamic_flexural"
    assert bar.uncertainty is bar.uncertainty_SI is None
    assert bar.history["room_temperature_method_limit_pct"] == 1
    assert bar.history["high_temperature_method_limit_pct"] == 3
    assert bar.support[0]["doi"] == bar.history["methods_doi"]
    assert (
        bar.pilot_sha256 is None
        and json.loads(json.dumps(bar.as_dict()))["revision"] == db.revision
    )
    sheet = db.find(specimen_id="St_C_3")
    assert len(sheet) == 21 and sum(r.held for r in sheet) == 18
    assert all(
        r.held == (r.T_K > 297.15) and (not r.held or "bam-sheet-dimensions" in r.holds)
        for r in sheet
    )
    held = [
        r for r in db.find(material="SS316L", held=True) if r.specimen_id != "St_C_3"
    ]
    assert {r.condition_id for r in held} == {
        "ss-bam-st-w-50-v-1",
        "ss-bam-st-w-50-v-2",
    }
    assert len(held) == 42 and all(
        "torsion" in next(iter(r.holds.values())) for r in held
    )
    for number in (1, 2):
        item = db.get(
            specimen_id=f"St_W_50_v_{number}", property="E", temperature=1073.15
        )
        assert item.held and item.value == 119
    assert not db.find(
        specimen_id="St_T_50_v_1", property="shear_modulus", temperature=1073.15
    )
    single = db.get(specimen_id="St_T_30_v_3", property="E", temperature=1173.15)
    assert single.value == 125 and "flat-wise mode only" in single.statistic


def test_selected_tensile_groups(experiments):
    db = experiments
    copper = db.get(condition_id="cp-pacheco-rd", property="E", temperature="unknown")
    assert copper.T_K is None and copper.value_SI == 108e9 and copper.uncertainty == 8.8
    assert (
        copper.method == "uniaxial_tensile"
        and copper.condition.grade == "C11000-H2 as printed"
    )
    assert not db.find(material="C110", temperature="RT")
    assert not db.find(material="Al6061-T6")
    assert db.get(condition_id="aa-hosseini-8", property="sigma_uts").value == 45.19
    assert db.get(condition_id="aa-hosseini-1", property="sigma_uts").value == 64.35
    turned = db.get(hold_id="lehmhus-conflict")
    assert turned.value == 169.25 and "169.45" in turned.holds["lehmhus-conflict"]
    assert not db.find(material="AlSi10Mg", temperature=293.15)
    dat = db.get(condition_id="lc-zheng-dat", property="sigma_y", temperature="RT")
    assert dat.value == 329.68 and "σ0.2" in dat.notes and dat.T_K is None
    assert not db.find(material="CuCrZr", temperature=298.15)
    tm = db.get(condition_id="ni-718-hybrid-noht", property="modulus_of_toughness")
    assert (
        tm.method == "tensile_curve_integral"
        and tm.basis == "derived"
        and tm.value_SI == 258.5e6
    )
    assert not db.find(material="IN718", property="E")


def test_pack_digests_are_independent(monkeypatch):
    original = _load._pack_bytes
    monkeypatch.setattr(_load, "_pack_bytes", lambda name: original("pilot.json"))
    assert len(obs.pilot()) == 234
    with pytest.raises(obs.IntegrityError):
        obs.experimental()
    monkeypatch.setattr(
        _load, "_pack_bytes", lambda name: original("experimental.json")
    )
    assert len(obs.experimental()) == 451
    with pytest.raises(obs.IntegrityError):
        obs.pilot()
