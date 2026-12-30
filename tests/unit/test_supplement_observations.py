"""Bare aluminum and wire-fed copper are temperature-unknown observations only."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.observations._supplement import supplement


@pytest.fixture(scope="module")
def catalog():
    return supplement()


def test_source_identity_and_missing_temperature(catalog):
    assert catalog.pack_id == "supplement" and len(catalog) == 4
    assert {s.doi: s.sha256 for s in catalog.sources.values()} == {
        "10.3390/fib14110132": "218af6c698c893d8fbf01b544dea4646ae770ea8f8879589842ccc250b126ea2",
        "10.3390/ma15030814": "fd2cd3eb82946308c40cefa7a0c84f7bd153f03a5c04986ca81e8464bb3d35ec",
    }
    groups = catalog.discover(temperature="unknown")
    assert len(groups) == 3 and sum(g.unknown_temperature_count for g in groups) == 4
    assert sum(g.held_count for g in groups) == 1
    assert all(not g.temperatures_K and not g.room_temperature_count for g in groups)
    for r in catalog.find():
        assert r.T_K is None and r.temperature_kind == "unknown"
        assert r.original["temperature"] == r.original["temperature_unit"] == ""
        assert "temperature unknown" in r.flags
        assert r.csv_row is None and r.research_manifest_sha256 is None
        assert r.track == r.source.track == r.condition.track == "supplement"
        assert r.source.attribution["authors"] and r.source.attribution["changes"]
        assert r.source.attribution["license"] == "CC BY 4.0"
        assert r.source.rights_url == "https://creativecommons.org/licenses/by/4.0/"
        assert r.dependencies == (r.split_block,) == (r.source_id,)
        assert r.unit_SI == "Pa"
    for temp in ("RT", 293.15, 298.15):
        assert not catalog.find(temperature=temp)
    with pytest.raises(obs.UnsupportedRequest):
        catalog.evaluate(material="C110", property="sigma_uts", temperature=298.15)
    with pytest.raises(obs.UnsupportedRequest):
        catalog.allowable(material="Al6061-T6511")


def test_unnotched_controls_only(catalog):
    q = {
        "material": "Al6061-T6511",
        "grade": "6061",
        "route": "wrought",
        "state": "T6511",
    }
    uts = catalog.get(**q, property="sigma_uts")
    slope = catalog.get(**q, property="apparent_tensile_modulus")
    assert uts.row_id == "eee60be61fd5e5e9fb373ce9"
    assert slope.row_id == "13be5d75d988928293918f32"
    assert (uts.value, uts.uncertainty, uts.unit, uts.value_SI, uts.uncertainty_SI) == (
        295.31,
        3,
        "MPa",
        295310000,
        3000000,
    )
    assert (
        slope.value,
        slope.uncertainty,
        slope.unit,
        slope.value_SI,
        slope.uncertainty_SI,
    ) == (70.72, 2, "GPa", 70720000000, 2000000000)
    assert (
        slope.method == "apparent_tensile_slope" and "apparent modulus" in slope.flags
    )
    assert len(catalog.find(source_id="sup-wright")) == 2
    assert not catalog.find(property="E") and not catalog.find(material="Al6061-T6")
    for r in (uts, slope):
        assert r.condition_id == "sup-6061-unnotched" and not r.held
        assert (
            r.condition.form == "extruded flat bar"
            and r.condition.orientation == "unknown"
        )
        assert r.history["unnotched"] and not r.history["reinforced"]
        assert r.history["gross_area_mm2"] == 125
        assert (
            r.n == 5
            and r.statistic == "mean"
            and r.uncertainty_kind == "standard deviation"
        )
        assert "Table 1" in r.locator and "§3.1" in r.locator


def test_copper_grade_and_direction(catalog):
    q = {
        "material": "C110",
        "grade": "C11000 feed wire",
        "route": "EB-DED",
        "property": "sigma_uts",
    }
    with pytest.raises(obs.AmbiguousObservation):
        catalog.get(**q)
    centre = catalog.get(**q, held=False)
    top = catalog.get(**q, hold_id="sup-cu-direction")
    assert centre.row_id == "aa0c5153db8cd56f1cb3b985"
    assert top.row_id == "68c9988bbc68bb85b51d9f94"
    assert centre.history["position"] == "18–20 mm from substrate"
    assert top.history["position"] == "upper part, height unspecified"
    assert top.held and "growth direction" in top.holds["sup-cu-direction"]
    assert "abstract direction ambiguous" in centre.flags
    assert {r.value for r in catalog.find(material="C110")} == {145, 249}
    for r, value in [(centre, 249), (top, 145)]:
        assert r.value == value and r.unit == "MPa" and r.value_SI == value * 1e6
        assert r.uncertainty == 10 and r.uncertainty_SI == 1e7
        assert r.n is None and "unspecified" in r.uncertainty_kind
        assert r.condition.orientation == "transverse" and "§3.4" in r.locator
        assert "feed wire grade only" in r.flags
        assert (
            r.history["substrate"] == "AISI 304"
            and r.history["wire_diameter_mm"] == 1.6
        )
    assert not catalog.find(grade="C11000")
    for route in ("LPBF", "EB-PBF", "wrought"):
        assert not catalog.find(material="C110", route=route)


def test_rebuild_pin_and_detached_copy(catalog, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    subprocess.run(
        [sys.executable, "-B", "tools/supplement_observations.py"], cwd=root, check=True
    )
    row = catalog.get(held=True)
    data = json.loads(json.dumps(row.as_dict(), allow_nan=False))
    data["holds"].clear()
    assert row.held
    raw = _load._pack_bytes
    monkeypatch.setattr(_load, "_pack_bytes", lambda name: raw(name) + b" ")
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        supplement()
