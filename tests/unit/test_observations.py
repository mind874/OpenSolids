"""Only the two explicitly licensed BAM cases are distributed."""

import json
import socket
from dataclasses import FrozenInstanceError

import numpy as np
import pint
import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.units import UREG

IN718 = "bab966693dc6049f26be27b1"
SS316L = "f2bd19ae58cf6cff76a31db6"


@pytest.fixture(scope="module")
def pilot():
    return obs.pilot()


def test_offline_pack_and_scope(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        socket, "socket", lambda *a, **kw: pytest.fail("Network access")
    )
    db = obs.pilot()
    assert len(db) == 234 and len(db.conditions) == 11
    assert set(db.sources) == {"el-bam-in718", "dur-bam"}
    assert len(db.find(material="IN718", route="LPBF")) == 132
    assert len(db.find(material="IN718", route="wrought")) == 88
    assert len(db.find(material="SS316L")) == 14
    assert [r.row_id for r in db.find(material="SS316L", held=True)] == [SS316L]
    for src in db.sources.values():
        assert (
            src.attribution["license_url"]
            == "https://creativecommons.org/licenses/by/4.0/"
        )
        assert src.attribution["authors"] and src.attribution["changes"]
        assert len(src.sha256) == 64
    assert not list(tmp_path.iterdir())


def test_exact_bar_and_conversion(pilot):
    q = pint.UnitRegistry().Quantity(800, "degC")
    row = pilot.get(
        source_id="el-bam-in718",
        condition_id="el-bam-in-a-v-1",
        property="E",
        method="dynamic_flexural",
        temperature=q,
    )
    assert (row.row_id, row.locator, row.csv_row) == (IN718, "IN_A_V_1!L14", 110)
    assert (row.n, row.value, row.unit, row.T_K) == (1, 142, "GPa", 1073.15)
    assert (row.value_SI, row.unit_SI, row.uncertainty_SI) == (142e9, "Pa", 4.26e9)
    assert row.uncertainty == 4.26 and row.original["uncertainty"] == "4.26"
    assert (
        row.history["method_limit_pct"] == 3 and "method limit" in row.uncertainty_kind
    )
    assert "two flexural modes" in row.statistic and "dynamic modulus" in row.flags
    assert (row.original["temperature"], row.original["temperature_unit"]) == (
        "800",
        "degC",
    )
    assert row.source.doi == "10.5281/zenodo.14617176"
    assert row.source.attribution["version"] == "1.1"
    assert row.query["temperature"]["magnitude"] == 800
    assert row.revision == row.pilot_sha256 == pilot.revision
    assert row.review_status == "observation_only" and not row.held
    assert "1065°C" in row.condition.state and row.condition.orientation.startswith(
        "Long axis 0°"
    )
    assert len(row.support) == 2 and row.specimen_id == "IN_A_V_1"
    for t in (1073.15, UREG.Quantity(1472, "degF"), q.to("K")):
        assert pilot.get(IN718, temperature=t).value == 142
    assert (
        pilot.get(specimen_id="IN_A_V_1", property="E", temperature=1073.15).row_id
        == row.row_id
    )


def test_discover_keeps_directions_and_ambiguity(pilot):
    query = {
        "material": "IN718",
        "route": "LPBF",
        "property": "E",
        "temperature": 1073.15,
    }
    selected = pilot.discover(**query)
    assert len(selected) == 6
    assert all(
        c.temperatures_K == (1073.15,) and c.properties == ("E",) for c in selected
    )
    assert all(
        c.methods == ("dynamic_flexural",) and c.held_count == 0 for c in selected
    )
    assert len(json.loads(json.dumps(selected[0].as_dict()))["row_ids"]) == 1
    for angle, mean in ((0, 141), (90, 176)):
        rows = pilot.find(**query, orientation=f"Long axis {angle}° to build direction")
        assert len(rows) == 2 and sum(r.value for r in rows) / 2 == mean
    with pytest.raises(obs.AmbiguousObservation) as err:
        pilot.get(**query)
    assert set(err.value.row_ids) == {c.row_ids[0] for c in selected}
    c = pilot.conditions["el-bam-in-a-v-1"]
    assert len(pilot.discover(**query, grade=c.grade, state=c.state, form=c.form)) == 6
    assert not pilot.discover(**query, state="as-built")


def test_held_fatigue_is_a_criterion_not_fracture(pilot):
    test = pilot.get(specimen_id="004A11f")
    assert test.row_id == SS316L and test.specimen_id == "004A11f"
    assert test.source.attribution["authors"] == "Luis Ávila and Birgit Skrotzki"
    assert test.source.doi == "10.5281/zenodo.23694926"
    assert (
        test.review_status == "hold" and test.held and "bam-interruption" in test.holds
    )
    assert test.loading["endpoint"] == "maximum_stress_change_10pct"
    assert test.event_observed and test.right_censored is False
    assert test.life_unit == "cycle" and test.T_K == 873.15
    assert (
        test.uncertainty is test.uncertainty_SI is None and test.uncertainty_kind == ""
    )
    assert test.chemistry["Cr_wt_pct"] == "17.7"
    h = test.history
    assert h["strain_range_pct"] == h["summary_labeled_amplitude_pct"] == 0.4
    assert h["strain_amplitude_pct"] == 0.2
    assert h["criterion_cycles"] == test.value == 41106
    assert h["end_cycles"] == 44976 and h["broken"] is False
    assert h["nominal_temperature_degC"] == 600 and h["radius_target_degC"] == 533
    assert h["uninterrupted_isothermal_verified"] is False
    assert h["radius_calibration"]["sacrificial_specimen"] is True
    cycles = {r["cycle"]: r for r in h["cycles"]}
    assert sum(r["samples"] for r in cycles.values()) == 41178
    assert (cycles[7001]["min_radius_degC"], cycles[7002]["min_radius_degC"]) == (
        46.4,
        13.7,
    )
    assert {c for c in cycles if cycles[c]["review"]} == {7001, 7002, 14002}
    assert len(test.support) == 7
    assert pilot.get(hold_id="bam-interruption", held=True).row_id == SS316L
    assert not pilot.find(specimen_id="004A11f", held=False)
    with pytest.raises(obs.UnsupportedRequest):
        pilot.evaluate(specimen_id="004A11f", uninterrupted_isothermal=True)


@pytest.mark.parametrize(
    "extra",
    [
        {"method": "static_tensile"},
        {"property": "nu"},
        {"property": "elastic_tensor"},
        {"temperature": UREG.Quantity(850, "degC")},
        {"temperature": np.nextafter(1073.15, 0)},
        {"temperature": np.nextafter(1073.15, np.inf)},
        {"temperature": "RT"},
        {"temperature": "unknown"},
        {"orientation": "unknown"},
        {"material": "IN625"},
    ],
)
def test_no_substitutions(pilot, extra):
    with pytest.raises(obs.ObservationNotFound):
        pilot.get(IN718, **extra)
    assert not pilot.find(row_id=IN718, **extra)


@pytest.mark.parametrize(
    "temperature",
    [
        True,
        np.nan,
        np.inf,
        -1,
        [],
        [1073.15],
        np.ma.array([1073.15]),
        UREG.Quantity(300, "s"),
        UREG.Quantity(800, "delta_degC"),
        UREG.Quantity([800], "degC"),
        "1073.15",
        None,
    ],
)
def test_rejects_bad_temperature(pilot, temperature):
    with pytest.raises(obs.ObservationError):
        pilot.discover(temperature=temperature)


def test_frozen_and_detached(pilot):
    row = pilot.get(SS316L)
    with pytest.raises(FrozenInstanceError):
        row.value = 100
    with pytest.raises(TypeError):
        row.history["cycles"][0]["min_radius_degC"] = 1
    with pytest.raises(TypeError):
        row.source.attribution["authors"] = ""
    with pytest.raises(TypeError):
        pilot.conditions["bad"] = row.condition
    exported = row.as_dict()
    assert json.loads(json.dumps(exported, allow_nan=False)) == exported
    exported["history"]["cycles"][0]["min_radius_degC"] = 1
    exported["holds"].clear()
    assert pilot.get(SS316L).as_dict() == row.as_dict()
    assert row.query == {"purpose": "observation", "row_id": SS316L}


def test_fails_closed(monkeypatch, pilot):
    with pytest.raises(obs.UnsupportedRequest):
        pilot.allowable(row_id=IN718)
    with pytest.raises(obs.UnsupportedRequest):
        pilot.evaluate(row_id=IN718)
    for kwargs in (
        {"statstic": "x"},
        {"form": ""},
        {"event_observed": 0},
        {"held": None},
    ):
        with pytest.raises(obs.ObservationError):
            pilot.find(**kwargs)
    monkeypatch.setattr(_load, "_pack_bytes", lambda name: b"{}")
    with pytest.raises(obs.IntegrityError):
        obs.pilot()
