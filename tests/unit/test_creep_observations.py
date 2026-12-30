"""Check the IN718 pack independently by source, load case and printed column."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.observations._creep import creep
from opensolids.units import UREG


@pytest.fixture(scope="module")
def db():
    return creep()


def test_twelve_load_cases_and_two_distinct_sources(db):
    assert db.pack_id == "creep" and len(db) == 36
    assert len(db.discover(material="IN718")) == 6
    assert (
        len(db.find(method="tensile_creep", event_observed=True, life_unit="h")) == 36
    )
    assert len(db.find(property="creep_rupture_time")) == 12
    assert not db.find(right_censored=True) and not db.find(route="wrought")
    assert Counter(r.basis for r in db.find()) == {"measured": 17, "derived": 19}
    assert Counter(r.source_id for r in db.find()) == {
        "dur-borges": 21,
        "dur-palleda": 15,
    }
    cases = Counter(r.history["case_id"] for r in db.find())
    assert len(cases) == 12 and set(cases.values()) == {3}
    assert set(db.sources) == {"dur-borges", "dur-palleda"}
    for sid, doi, author in (
        ("dur-borges", "10.3390/met16060641", "Daniel Augusto de Souza Borges"),
        ("dur-palleda", "10.3390/met12030446", "Thaviti Naidu Palleda"),
    ):
        src = db.sources[sid]
        assert src.doi == src.attribution["doi"] == doi
        assert src.attribution["authors"].startswith(author)
        assert src.rights == src.attribution["license"] == "CC BY 4.0"
        assert (
            src.rights_url
            == src.attribution["license_url"]
            == "https://creativecommons.org/licenses/by/4.0/"
        )
        for row in db.find(source_id=sid):
            assert row.support[0]["url"] == src.url
            assert row.support[0]["sha256"] == src.sha256 and len(src.sha256) == 64
            assert row.revision == db.revision and row.research_manifest_sha256
            assert row.dependencies == (row.split_block,) == (sid,)
            assert (
                row.n
                is row.specimen_id
                is row.uncertainty
                is row.uncertainty_SI
                is None
            )
            assert not row.chemistry
            assert (
                row.original["temperature_unit"] == "degC"
                and row.history["temperature_role"] == "test"
            )
            assert row.T_K == float(row.original["temperature"]) + 273.15
            assert row.history["case_id"] == row.loading["case_id"]
            assert (
                row.history["stress_Pa"] == int(row.loading["stress_MPa"]) * 1_000_000
            )
            assert (
                row.loading["control"] == "constant_load"
                and row.loading["endpoint"] == "rupture"
            )
            assert row.loading["status_locator"] == row.locator
            assert row.loading["temperature"] == row.original["temperature"]
            assert (
                json.loads(json.dumps(row.as_dict(), allow_nan=False))["row_id"]
                == row.row_id
            )


def schedule(row):
    return tuple(
        (s["temperature_degC"], s["duration_h"], s["cooling"])
        for s in row.history["heat_treatment"]
    )


def test_borges_table_2_in_hours_and_per_hour(db):
    # Per temperature, columns arranged by stress in MPa. Preserve all printed digits.
    q = {"condition_id": "dur-718-lpbf-x"}
    by_temp = {
        590: ("500 550", "164.67 57.84", "21.96 1.94", "1.64e-4 4.24e-4"),
        620: ("500 550", "20.02 34.71", "0.67 2.73", "2.64e-3 1.35e-3"),
        650: (
            "450 500 550",
            "19.65 5.27 2.25",
            "0.65 0.35 0.22",
            "1.43e-3 6.63e-3 5.66e-2",
        ),
    }
    for temp, (stress, life, primary, rate) in by_temp.items():
        query = dict(q, temperature=UREG.Quantity(temp, "degC"))
        with pytest.raises(obs.AmbiguousObservation):
            db.get(**query, property="creep_rupture_time")
        for prop, values in (
            ("creep_rupture_time", life),
            ("primary_creep_time", primary),
            ("steady_creep_rate", rate),
        ):
            rows = db.find(**query, property=prop)
            assert {r.loading["stress_MPa"]: r.original["value"] for r in rows} == dict(
                zip(stress.split(), values.split(), strict=True)
            )
            for r in rows:
                assert (
                    r.condition.route == "LPBF"
                    and "perpendicular to build Z" in r.condition.orientation
                )
                assert schedule(r) == (
                    (1095, 1, "water"),
                    (720, 8, "air"),
                    (620, 8, "air"),
                )
                assert (
                    r.history["state_code"] == "DA"
                    and "double aged" in r.condition.state
                )
                assert (
                    r.history["standard"] == "ASTM E139"
                    and "gauge_length_mm" not in r.history
                )
                assert r.held == (temp == 620)
                assert r.basis == (
                    "measured" if prop == "creep_rupture_time" else "derived"
                )
                if prop == "steady_creep_rate":
                    assert (
                        r.statistic == "linear regression"
                        and r.unit == "1/h"
                        and r.unit_SI == "1/s"
                    )
                    assert float(r.history["printed_coefficient"]) * r.history[
                        "factor_per_h"
                    ] == pytest.approx(r.value)
                    assert r.value_SI == pytest.approx(r.value / 3600, rel=1e-13, abs=0)
                    assert "failure strain scale disputed" in r.flags
                else:
                    assert (
                        r.unit == "h"
                        and r.unit_SI == "s"
                        and r.value_SI == pytest.approx(r.value * 3600)
                    )
    assert not db.find(**q, property="creep_elongation")
    assert not db.find(**q, property="minimum_creep_rate")
    assert not db.find(**q, temperature=993.15)  # 720 °C age
    assert not db.find(**q, temperature=878.15)  # no interpolation


def test_palleda_table_3_and_heat_treatment_codes(db):
    ages = ((720, 8, "furnace"), (620, 10, "air"))
    cases = {
        "ab": ("296.78", "4.20", "0.50", ()),
        "da": ("617.05", "4.05", "0.15", ages),
        "sa": ("124.70", "6.05", "4.96", ((980, 1, "air"), *ages)),
        "hsa": ("116.46", "7.16", "5.52", ((1095, 1, "air"), (955, 6, "air"), *ages)),
        "ha": ("238.62", "9.64", "1.01", ((1095, 1, "air"), *ages)),
    }
    for code, (life, elongation, coefficient, steps) in cases.items():
        q = {"condition_id": f"dur-718-eb-{code}", "temperature": 923.15}
        rows = db.find(**q)
        assert len(rows) == 3
        for r in rows:
            assert (
                r.condition.route == "EB-PBF"
                and r.condition.orientation == "Tensile axis parallel to build"
            )
            assert schedule(r) == steps and r.history["state_code"] == code.upper()
            assert (
                r.loading["stress_MPa"] == "650"
                and r.history["case_id"] == f"dur-eb-{code}"
            )
            assert (
                r.history["temperature_control_limit_K"] == 2 and not r.uncertainty_kind
            )
            assert (
                r.history["soak_min"] == 30
                and r.history["heating_rate_degC_per_min"] == 10
            )
            assert r.history["gauge_length_mm"] == 19.6 and r.history["section_mm"] == (
                2.5,
                3.0,
            )
            assert r.held == (code == "ha" and r.property == "creep_elongation")
        time = db.get(**q, property="creep_rupture_time")
        assert time.original["value"] == life and time.value_SI == pytest.approx(
            float(life) * 3600
        )
        strain = db.get(**q, property="creep_elongation")
        assert (
            strain.original["value"] == elongation
            and strain.unit == "%"
            and strain.unit_SI == "1"
        )
        assert strain.value_SI == pytest.approx(float(elongation) / 100)
        rate = db.get(**q, property="minimum_creep_rate")
        assert (
            rate.history["printed_coefficient"] == coefficient
            and rate.history["factor_per_s"] == 1e-8
        )
        assert rate.unit == rate.unit_SI == "1/s" and rate.basis == "derived"
        assert rate.value == rate.value_SI == float(coefficient + "e-8")
        assert ("check treatment labels" in rate.flags) == (code in {"sa", "hsa"})
    assert not db.find(
        route="EB-PBF", temperature=893.15
    )  # an aging step, no 620 °C test here
    assert not db.find(route="EB-PBF", property="steady_creep_rate")


def test_only_the_disputed_elongation_and_the_two_anomalous_cases_are_held(db):
    assert len(db.find(held=True)) == 7 and len(db.find(held=False)) == 29
    anomaly = db.find(hold_id="creep-anomaly")
    assert len(anomaly) == 6 and all(
        r.T_K == 893.15 and "anomaly" in r.history for r in anomaly
    )
    assert {
        r.loading["stress_MPa"]: r.value
        for r in anomaly
        if r.property == "creep_rupture_time"
    } == {"500": 20.02, "550": 34.71}
    conflict = db.get(hold_id="creep-check")
    assert conflict.row_id == "1fda93a15109856554f3a67f"
    assert (
        conflict.value == 9.64
        and conflict.history["section_3_2_elongation_pct"] == 9.66
    )
    assert conflict.review_status == "hold" and conflict.right_censored is False
    assert len(db.find(condition_id=conflict.condition_id, held=False)) == 2
    with pytest.raises(TypeError):
        conflict.history["heat_treatment"][0]["duration_h"] = 2
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(material="IN718", property="creep_rupture_time", temperature=923.15)
    with pytest.raises(obs.UnsupportedRequest):
        db.allowable(material="IN718")


def test_creep_refuses_changed_pack(monkeypatch):
    read = _load._pack_bytes
    monkeypatch.setattr(_load, "_pack_bytes", lambda filename: read(filename) + b" ")
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        creep()


def test_read_only_rebuild_and_archive_identity(tmp_path, db):
    root = Path(__file__).resolve().parents[2]
    if not (root / "research/verify.py").is_file():
        pytest.skip("Research checkout unavailable")
    database = tmp_path / "creep.sqlite"
    pack = root / "src/opensolids/observations/_creep/creep.json"
    original_mtime = pack.stat().st_mtime_ns
    for script in ("research/verify.py", "tools/creep_observations.py"):
        subprocess.run(
            [sys.executable, "-B", script, "--database", str(database)],
            cwd=root,
            check=True,
        )
    assert pack.stat().st_mtime_ns == original_mtime
    archive = obs.open_research(database)
    for r in db.find():
        local = archive.get(r.row_id)
        assert local.condition == r.condition and local.original == r.original
        assert local.value_SI == r.value_SI and local.unit_SI == r.unit_SI
        assert local.loading == r.loading and local.holds == r.holds
        assert local.held == r.held and local.basis == r.basis
