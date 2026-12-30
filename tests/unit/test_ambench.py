"""Specimen identities and stress definitions from the IN625 AM Bench source."""

import json
import math
from collections import Counter, defaultdict
from decimal import Decimal

import pytest

from opensolids import observations as obs
from opensolids.cli.main import main


@pytest.fixture(scope="module")
def db():
    return obs.ambench()


def test_all_groups_are_single_build_and_single_test_temperature_label(db):
    assert len(db) == 744 and len(db.conditions) == 8
    assert len(db.sources) == 1
    source = db.sources["ni-nist-2588"]
    assert source.doi == "10.18434/mds2-2588"
    assert source.attribution["version"].endswith("v1.1.1")
    assert source.attribution["methods_doi"] == "10.1007/s40192-023-00333-3"
    rows = db.find(
        temperature="RT", material="IN625", route="LPBF", method="uniaxial_tensile"
    )
    assert len(rows) == 744
    assert all(r.n == 1 and r.T_K is None and r.uncertainty_SI is None for r in rows)
    assert all(r.history["build"] == "AMB2022-625-CBM-B2" for r in rows)
    assert all(r.condition.state == "as-built, no stress relief" for r in rows)
    assert {r.split_block for r in rows} == {"ni-nist-2588"}
    assert len(db.find(temperature=293.15)) == len(db.find(temperature="unknown")) == 0
    assert not db.find(property="sigma_y")
    assert not db.find(material="IN718")
    assert not db.find(route="DED")
    groups = Counter(
        (r.history["scan"], r.history["angle_from_build_deg"])
        for r in db.find(property="E")
    )
    assert groups == {
        ("X", 0): 12,
        ("X", 60): 12,
        ("X", 90): 12,
        ("XY", 0): 12,
        ("XY", 30): 9,
        ("XY", 45): 12,
        ("XY", 60): 12,
        ("XY", 90): 12,
    }
    with pytest.raises(obs.AmbiguousObservation):
        db.get(condition_id="ni-625-b2-xy-30", property="E")


def test_force_and_stress_relationships_are_specimen_level(db):
    by_specimen = defaultdict(dict)
    for row in db.find():
        assert row.specimen_id is not None
        assert row.property not in by_specimen[row.specimen_id]
        by_specimen[row.specimen_id][row.property] = row
    assert len(by_specimen) == 93
    assert (
        sum(x["sigma_uts"].history["force_samples"] for x in by_specimen.values())
        == 1043322
    )
    for sid, group in by_specimen.items():
        assert set(group) == {
            "sigma_y_true",
            "sigma_uts_true",
            "strain_at_uts_true",
            "E",
            "stress_true_005",
            "stress_true_010",
            "stress_true_020",
            "sigma_uts",
        }
        eng = group["sigma_uts"]
        details = eng.history
        assert all(r.history == details for r in group.values())
        assert details["gauge_mm"] == 3 and details["nominal_rate_per_s"] == 0.001
        force, width, thickness = (
            Decimal(str(details[k]))
            for k in ("peak_force_N", "width_mm", "thickness_mm")
        )
        raw = force / (width * thickness)
        assert Decimal(eng.original["value"]) == round(raw, 3)
        assert eng.value_SI == pytest.approx(eng.value * 1e6, rel=1e-14)
        assert eng.unit == "MPa" and eng.unit_SI == "Pa"
        assert f"/{sid}/specimen.dat" in eng.locator
        assert group["E"].unit == "GPa" and group["E"].unit_SI == "Pa"
        assert group["sigma_y_true"].notes.startswith(
            "True stress at engineering 0.2% offset yield."
        )
        assert group["sigma_uts_true"].notes.startswith(
            "True stress at peak engineering stress."
        )
        strain = group["strain_at_uts_true"].value
        inferred = group["sigma_uts_true"].value / math.exp(strain)
        assert round(inferred, 6) == details["uts_inverse_MPa"]
        assert (
            round(inferred - float(raw), 6) == details["inverse_minus_engineering_MPa"]
        )
        ok = abs(inferred - float(raw)) <= 0.001
        assert ok == details["closure_passed"] == (sid != "90-XY.17-4")
        assert all(r.held is not ok for r in group.values())
        assert all(
            r.statistic == "NIST specimen result" and r.locator.endswith(" | " + sid)
            for prop, r in group.items()
            if prop != "sigma_uts"
        )


def test_different_instrument_labels_are_visible_and_do_not_become_aliases(db):
    changed = [
        r
        for r in db.find(property="sigma_uts")
        if not r.history["instrument_id_matches"]
    ]
    assert len(changed) == 10
    assert sum(r.history["instrument_id"].startswith("O-") for r in changed) == 9
    selected = db.get(specimen_id="90-X.08-2", property="sigma_uts")
    assert selected.history["instrument_id"] == "90-X.08-2a"
    assert not db.find(specimen_id="90-X.08-2a") and not db.find(specimen_id="TH1-C")
    with pytest.raises(TypeError):
        selected.history["width_mm"] = 2


def test_closure_failure_stays_attached_to_every_cell(db):
    held = db.find(held=True)
    assert len(held) == 8 and all(
        r.specimen_id == "90-XY.17-4" and set(r.holds) == {"tensile-closure"}
        for r in held
    )
    eng = db.get(specimen_id="90-XY.17-4", property="sigma_uts")
    assert eng.value == 984.673 and eng.history["uts_inverse_MPa"] == 991.236988
    assert not db.find(held=False, specimen_id=eng.specimen_id)
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(property="sigma_uts", temperature=300)


def test_ambench_cli(capsys):
    assert (
        main(
            [
                "observations",
                "--ambench",
                "--specimen-id",
                "0-X.01-1",
                "--property",
                "sigma_uts",
                "--temperature",
                "RT",
            ]
        )
        == 0
    )
    (row,) = json.loads(capsys.readouterr().out)
    assert row["row_id"] == "9d3d684ef8b6632b025f9d68"
    assert row["value"] == 817.22 and row["value_SI"] == 817220000 and not row["held"]
    assert main(["observations", "--ambench", "--held", "--discover"]) == 0
    (group,) = json.loads(capsys.readouterr().out)
    assert group["condition_id"] == "ni-625-b2-xy-90" and group["held_count"] == 8
