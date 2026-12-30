"""Check the 316L service pack against the published specimen groups."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.observations._service import service
from opensolids.units import UREG


@pytest.fixture(scope="module")
def db():
    return service()


def test_service_scope_and_provenance(db):
    assert db.pack_id == "service"
    assert len(db) == len({r.row_id for r in db.find()}) == 90
    assert len(db.find(held=False)) == 89
    assert len(db.find(held=True)) == 1
    assert len(db.discover(material="SS316L")) == 4
    assert set(db.sources) == {"ht-avila"}
    source = db.sources["ht-avila"]
    assert source.doi == "10.1016/j.msea.2021.142223"
    assert (
        source.sha256
        == "721677a24a9707b79ecb8790e95001cd31b3c8f76c814d497c86dfae991f119f"
    )
    assert source.rights == "CC BY 4.0"
    assert source.attribution["urn"] == "urn:nbn:de:kobv:b43-539373"
    assert (
        source.attribution["license_url"]
        == "https://creativecommons.org/licenses/by/4.0/"
    )
    assert Counter(r.method for r in db.find()) == {
        "uniaxial_tensile": 30,
        "tensile_creep": 60,
    }
    assert Counter(r.condition.route for r in db.find()) == {"LPBF": 46, "wrought": 44}
    assert len({r.history["case_id"] for r in db.find()}) == 20
    assert not db.find(material="SS316")
    assert not db.find(route="DED")
    assert not db.find(source_id="ht-lee")
    for r in db.find():
        assert r.n == 1 and r.uncertainty is r.uncertainty_SI is None
        assert r.support[0]["sha256"] == source.sha256
        assert r.history["superseded_hold"] == "ss316l-avila"
        assert r.split_block == "dur-bam"
        assert "file unverified" not in r.flags
        assert r.T_K in (873.15, 923.15)
        assert r.T_K == float(r.original["temperature"]) + 273.15
        assert r.history["temperature_role"] == "test"
        assert (
            json.loads(json.dumps(r.as_dict(), allow_nan=False))["specimen_id"]
            == r.specimen_id
        )
        if r.condition.route == "LPBF":
            assert r.condition.orientation == "Load parallel to build Z"
            assert "450 °C for 4 h" in r.condition.state
            assert r.chemistry["N_wt_pct"] == "0.077"
        else:
            assert r.condition.orientation == "Load parallel to rolling"
            assert "1100 °C and water quenched" in r.condition.state
            assert r.chemistry["N_wt_pct"] == "0.045"


@pytest.mark.parametrize(
    ("cid", "prop", "observations", "mean", "sd", "single"),
    [
        ("ht-lpbf-tension", "sigma_y", (315, 323, 316), 318, 4, 282),
        ("ht-lpbf-tension", "sigma_uts", (372, 381, 385), 379, 7, 328),
        ("ht-lpbf-tension", "elongation", (43, 43, 37), 41, 3, 21),
        ("ht-lpbf-tension", "reduction_of_area", (52, 53, 50), 52, 2, 32),
        ("ht-hr-tension", "sigma_y", (120, 128, 117), 122, 6, 118),
        ("ht-hr-tension", "sigma_uts", (360, 365, 362), 362, 3, 305),
        ("ht-hr-tension", "elongation", (None, 63, 56), 60, 5, 42),
        ("ht-hr-tension", "reduction_of_area", (None, 81, 84), 83, 2, 82),
    ],
)
def test_tensile_statistics_stay_on_specimens(
    db, cid, prop, observations, mean, sd, single
):
    q = {"condition_id": cid, "property": prop}
    group = db.find(**q, temperature=UREG.Quantity(600, "degC"))
    assert len(group) == sum(v is not None for v in observations)
    with pytest.raises(obs.AmbiguousObservation):
        db.get(**q, temperature=873.15)
    assert not db.find(**q, statistic="mean")
    unit, scale = ("MPa", 1e6) if prop.startswith("sigma") else ("%", 0.01)
    for i, expected in enumerate(observations, 1):
        if expected is None:
            assert not db.find(**q, temperature=873.15, specimen_id=str(i))
            continue
        r = db.get(**q, temperature=873.15, specimen_id=str(i))
        assert r.value == expected and r.value_SI == pytest.approx(expected * scale)
        assert r.right_censored is r.event_observed is None
        assert r.history["tests_at_temperature"] == 3
        assert r.history["group_summary"] == {
            "n": len(group),
            "unit": unit,
            "reported_mean": mean,
            "reported_sd": sd,
        }
        assert r.history["initial_strain_rate_per_s"] == 7e-5
        assert r.history["extensometer_gauge_mm"] == 21
        assert r.history["approximate_soak_min"] == 70
        if prop == "sigma_y":
            assert r.history["proof_offset_pct"] == 0.2
        with pytest.raises(TypeError):
            r.history["group_summary"]["n"] = 4
    only = db.get(**q, temperature=923.15)
    assert only.value == single and only.specimen_id == "1"
    assert only.history["group_n"] == 1
    assert only.history["group_summary"] is None
    assert "single tensile test at this temperature" in only.flags


def test_creep_tests_are_not_replicates_at_fixed_temperature(db):
    qs = {"method": "tensile_creep", "event_observed": True, "life_unit": "h"}
    assert len(db.find(**qs)) == 60 and not db.find(right_censored=True)
    # Nominal MPa, at-minimum-rate MPa, rupture hours and rate in units of 1e-8/s.
    series = {
        ("LPBF", 873.15): (
            (200, 201, 402, 0.58),
            (225, 226, 260, 0.7),
            (250, 251, 79.3, 2.5),
        ),
        ("LPBF", 923.15): (
            (175, 176, 155, 2.4),
            (200, 201, 42, 7.6),
            (225, 226, 16.4, 19),
        ),
        ("wrought", 873.15): (
            (225, 240, 4287, 0.21),
            (250, 270, 716, 2.2),
            (275, 302, 184, 7.1),
        ),
        ("wrought", 923.15): (
            (200, 218, 640, 5.0),
            (225, 243, 33.9, 100),
            (250, 276, 9.6, 360),
        ),
    }
    for (route, temp), cases in series.items():
        for i, (initial, corrected, life, coefficient) in enumerate(cases, 1):
            q = dict(qs, route=route, temperature=temp, specimen_id=str(i))
            rows = db.find(**q)
            assert len(rows) == 5
            assert len({r.history["case_id"] for r in rows}) == 1
            for r in rows:
                assert r.loading["case_id"] == r.history["case_id"]
                assert r.loading["stress_MPa"] == str(initial)
                assert r.loading["stress_at_min_rate_MPa"] == str(corrected)
                assert (
                    r.loading["break_location"] == "outside extensometer gauge length"
                )
                assert r.history["approximate_soak_min"] == 90
                assert r.history["extensometer_gauge_options_mm"] == (50, 52)
            time = db.get(**q, property="creep_rupture_time")
            assert time.value == life and time.value_SI == pytest.approx(life * 3600)
            assert time.unit == "h" and time.unit_SI == "s"
            rate = db.get(**q, property="minimum_creep_rate")
            assert rate.basis == "derived" and rate.unit == rate.unit_SI == "1/s"
            assert float(rate.history["printed_coefficient"]) == coefficient
            assert rate.value_SI == float(f"{coefficient}e-8")
    q = dict(qs, route="LPBF", temperature=873.15, specimen_id="2")
    for key, num in {
        "initial_loading_strain": 0.17,
        "creep_strain": 4.6,
        "creep_reduction_area": 6.5,
    }.items():
        r = db.get(**q, property=key)
        assert r.value == num and r.value_SI == pytest.approx(num / 100)
        assert r.unit == "%" and r.unit_SI == "1"
    assert not db.find(**q, property="elongation")


def test_acquisition_gap_affects_only_the_longer_test_at_200_mpa(db):
    flagged = db.find(flag="data acquisition gap")
    assert len(flagged) == 5
    for r in flagged:
        assert r.history["case_id"] == "ht-hr-creep-650-1"
        assert r.history["approximate_gap_time_h"] == 150
        assert r.event_observed and not r.right_censored
        assert r.held == (r.property == "minimum_creep_rate")
    rate = db.get(hold_id="avila-rate-gap")
    assert rate.history["printed_coefficient"] == "5.0"
    assert rate.value == 5e-8
    for route, hours in (("LPBF", 42), ("wrought", 640)):
        events = db.find(
            property="creep_rupture_time", route=route, temperature=923.15, held=False
        )
        assert [e.value for e in events if e.loading["stress_MPa"] == "200"] == [hours]


def test_service_exact_only_and_integrity(db, monkeypatch):
    assert not db.find(temperature=898.15)
    assert not db.find(temperature=723.15)
    assert not db.find(temperature="RT")
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(material="SS316L", temperature=873.15, property="sigma_y")
    with pytest.raises(obs.UnsupportedRequest):
        db.allowable(material="SS316L")
    read = _load._pack_bytes
    monkeypatch.setattr(_load, "_pack_bytes", lambda path: read(path) + b" ")
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        service()


def test_service_rebuild_leaves_local_archive_held(tmp_path, db):
    root = Path(__file__).resolve().parents[2]
    if not (root / "research/verify.py").is_file():
        pytest.skip("Research checkout unavailable")
    path = tmp_path / "service.sqlite"
    for script in ("research/verify.py", "tools/service_observations.py"):
        subprocess.run(
            [sys.executable, "-B", script, "--database", str(path)],
            cwd=root,
            check=True,
        )
    local = obs.open_research(path)
    assert len(local.find(source_id="ht-lee", held=True)) == 21
    for r in db.find():
        archived = local.get(r.row_id)
        assert archived.original == r.original and archived.T_K == r.T_K
        assert archived.value_SI == r.value_SI
        assert archived.loading == r.loading and archived.chemistry == r.chemistry
        assert set(archived.holds) == {"ss316l-avila"} and not archived.source.sha256
        assert "ss316l-avila" not in r.holds
