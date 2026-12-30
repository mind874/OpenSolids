"""Exact retrieval of the public reports with no material-provider fallback."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.units import UREG


@pytest.fixture(scope="module")
def catalog():
    return obs.reports()


def test_only_additions_are_outside_snapshot(catalog):
    research = Path(__file__).resolve().parents[2] / "research"
    if not (research / "manifest.sha256").is_file():
        pytest.skip("Research checkout unavailable")
    for track, count in (("conventional", 55), ("t6511", 20)):
        with (research / track / "observations.csv").open(
            encoding="utf-8", newline=""
        ) as src:
            original = {n: row for n, row in enumerate(csv.DictReader(src), 2)}
        selected = catalog.find(track=track)
        assert len(selected) == count
        for row in selected:
            cell = original[row.csv_row]
            assert cell["locator"] == row.locator
            assert cell["condition_id"] == row.condition_id
            assert cell["source_id"] == row.source_id
            assert cell["property"] == row.property
            assert all(cell[k] == v for k, v in row.original.items())
    assert len(catalog.find(track="report_extension")) == 3


def test_scope_attribution_and_integrity(catalog):
    assert catalog.pack_id == "reports" and len(catalog) == 78
    assert len(catalog.conditions) == 8 and len(catalog.sources) == 2
    rows = catalog.find()
    assert Counter(r.source_id for r in rows) == {"t6-casem": 23, "cv-aerojet": 55}
    assert Counter(r.property for r in rows) == {
        "sigma_y": 27,
        "sigma_uts": 28,
        "vickers_hardness": 11,
        "compressive_flow_stress": 12,
    }
    assert Counter(r.temperature_kind for r in rows) == {"numeric": 66, "RT": 12}
    assert Counter(r.review_status for r in rows) == {
        "observation_only": 68,
        "hold": 10,
    }
    assert all(r.event_observed is r.right_censored is None for r in rows)
    assert all(r.pilot_sha256 is None and r.revision == catalog.revision for r in rows)
    assert len({r.row_id for r in rows}) == len(rows)
    assert all(r.row_id == catalog.get(r.row_id).row_id for r in rows)
    assert all(r.n == 1 and r.unit_SI == "Pa" for r in rows)
    assert all(
        r.dependencies == (r.source_id,) and r.split_block == r.source_id for r in rows
    )
    assert all(r.support and r.source.attribution["changes"] for r in rows)
    assert (
        "GOV_PUBLIC_USE_PERMITTED"
        in catalog.sources["cv-aerojet"].attribution["license"]
    )
    assert (
        "Distribution Statement A" in catalog.sources["t6-casem"].attribution["license"]
    )
    assert all(
        len(s.sha256) == 64 and s.url.startswith("https://")
        for s in catalog.sources.values()
    )
    assert {r.row_id for r in rows}.isdisjoint(
        r.row_id for other in (obs.experimental(), obs.pilot()) for r in other.find()
    )


def test_filtering_never_substitutes_an_alloy_or_temper(catalog):
    for material, grade, state, count in (
        ("C110", "C11000", "annealed", 3),
        ("Al6061-T6511", "6061", "T6511", 20),
        ("Al6061-T6", "6061", "T6", 55),
    ):
        filters = {"material": material, "grade": grade, "state": state}
        selected = catalog.find(**filters)
        found = catalog.discover(**filters)
        assert len(selected) == count
        assert {r.row_id for r in selected} == {
            uid for group in found for uid in group.row_ids
        }
        for row in selected:
            for mismatch in (
                {"grade": "C10100"},
                {"material": "Al6061"},
                {"source_id": "missing"},
                {"state": "T651"},
            ):
                bad = {"row_id": row.row_id, **mismatch}
                assert not catalog.find(**bad) and not catalog.discover(**bad)
                with pytest.raises(obs.ObservationNotFound):
                    catalog.get(**bad)
    assert not catalog.find(material="Al6061-T6511", property="sigma_y")
    assert not catalog.discover(material="Al6061-T6", state="T6511")
    assert not catalog.find(material="C110", property="sigma_uts")
    assert not catalog.find(material="C101") and not catalog.find(grade="C10200")
    with pytest.raises(obs.UnsupportedRequest):
        catalog.evaluate(material="Al6061-T6")
    with pytest.raises(obs.UnsupportedRequest):
        catalog.allowable(material="C110")


def test_unnotched_individual_strengths_and_absent_cells(catalog):
    cold = UREG.Quantity(-423, "degF")
    plate = catalog.find(condition_id="cv-plate", temperature=cold)
    assert {r.value for r in plate} == {72300, 71600, 53000, 52000}
    assert all(r.held == (r.property == "sigma_y") for r in plate)
    assert {r.T_K for r in plate} == {20.372222222222}
    assert all(r.unit == "psi" and r.original["temperature"] == "-423" for r in plate)
    assert all(
        r.value_SI == pytest.approx(r.value * 6894.757293168, rel=1e-12) for r in plate
    )
    ring = catalog.find(condition_id="cv-ring", temperature=cold)
    assert len(ring) == 7
    assert all(
        r.history["heat"] == "4034" and r.history["stress_control_possible"]
        for r in ring
    )
    (first,) = [r for r in ring if r.history["unnotched_row"] == 1]
    assert first.value == 63800 and first.property == "sigma_uts"
    assert not first.history["yield_cell_present"]
    assert not catalog.find(locator=first.locator, property="sigma_y")
    assert not catalog.find(temperature=20.37)
    assert not catalog.find(temperature=np.nextafter(first.T_K, 0.0))
    for t_k in (293, 293.15, 294, 298.15):
        assert not catalog.find(temperature=t_k, source_id="cv-aerojet")
    rt = catalog.find(temperature="RT")
    assert len(rt) == 12 and all(
        r.T_K is None and r.original["temperature"] == "RT" for r in rt
    )
    hot = catalog.find(
        condition_id="cv-ring",
        temperature=UREG.Quantity(400, "degF"),
        property="sigma_y",
    )
    assert sorted(r.value for r in hot) == [34800, 35000, 35500, 35500]
    assert all(not r.held and r.method == "uniaxial_tensile" for r in hot)
    with pytest.raises(obs.AmbiguousObservation):
        catalog.get(
            condition_id="cv-ring",
            temperature=UREG.Quantity(400, "degF"),
            property="sigma_y",
        )


def test_strain_estimates_and_instrument_holds(catalog):
    estimated = catalog.find(hold_id="aerojet-head-travel")
    assert len(estimated) == 4 and all(r.basis == "estimated" for r in estimated)
    assert {r.temperature_kind for r in estimated} == {"RT", "numeric"}
    failed = catalog.find(hold_id="aerojet-extensometer")
    assert len(failed) == 5
    assert all(
        r.original["temperature"] == "-423" and r.property == "sigma_y" for r in failed
    )
    assert len({r.row_id for r in estimated + failed}) == 7
    assert all("0.2%" in r.history["yield_definition"] for r in failed)
    assert all("unnotched" in r.locator for r in catalog.find(source_id="cv-aerojet"))


def test_rate_and_temperature_basis_preserved_for_every_marker(catalog):
    rows = catalog.find(method="uniaxial_compression")
    assert len(rows) == 12
    assert all(
        r.history["true_strain"] == 0.1 and r.history["temperature_role"] == "initial"
        for r in rows
    )
    assert all(
        r.uncertainty == 0.5 and r.uncertainty_SI == 500000 and r.basis == "digitized"
        for r in rows
    )
    assert all(
        r.history["instantaneous_strain_rate_per_s"] == float(r.loading["rate_per_s"])
        for r in rows
    )
    assert {r.history["thermal_regime"] for r in rows} == {
        "largely isothermal",
        "adiabatic",
    }
    slow = catalog.find(condition_id="t6-casem-frame", temperature=294)
    assert sorted(r.value for r in slow) == [371, 374.6]
    assert {r.history["instantaneous_strain_rate_per_s"] for r in slow} == {0.0014}
    assert all(r.condition.orientation == "through thickness" for r in rows)
    assert all(r.uncertainty_kind.startswith("estimated vector reading") for r in rows)


def test_indentation_pressures_and_extensions_are_traceable(catalog):
    (group,) = catalog.discover(grade="C11000", temperature=294)
    assert group.held_count == 3 and group.research_manifest_sha256 is None
    assert group.condition.reported_material == "ETP Cu"
    assert not catalog.discover(grade="C11000", held=False)
    copper = catalog.find(track="report_extension")
    assert {r.value for r in copper} == {583, 585, 603}
    assert all(
        r.history["load_gf"] == 1000 and r.history["dwell_s"] == 15 for r in copper
    )
    assert all(r.csv_row is None and r.research_manifest_sha256 is None for r in copper)
    assert all("author-grade-link" in r.holds for r in copper)
    assert len(catalog.find(track="t6511")) == 20
    assert len(catalog.find(track="conventional")) == 55
    aluminum = catalog.find(condition_id="t6-casem-hv")
    assert len(aluminum) == 8 and all(r.history["load_gf"] == 100 for r in aluminum)
    assert all(r.csv_row and r.research_manifest_sha256 for r in aluminum)
    for r in copper + aluminum:
        assert r.property == "vickers_hardness" and r.method == "vickers_indentation"
        assert r.unit == "MPa" and r.value_SI == r.value * 1e6
        assert r.history["temperature_role"] == "test" and r.T_K == 294
        assert len(r.history["diagonals_um"]) == 2


def test_detached_export_and_fail_closed(catalog, monkeypatch):
    row = catalog.get("cac37af880c47c4c1ef84821")
    detached = json.loads(json.dumps(row.as_dict()))
    assert (
        detached["pilot_sha256"] is None
        and detached["research_manifest_sha256"] is None
    )
    detached["history"]["diagonals_um"][0] = 0
    assert row.history["diagonals_um"] == (175.10, 178.10)
    with pytest.raises(TypeError):
        row.history["load_gf"] = 0
    with pytest.raises(TypeError):
        row.source.attribution["license"] = ""
    raw = _load._pack_bytes("_reports/reports.json")
    monkeypatch.setattr(_load, "_pack_bytes", lambda name: raw + b" ")
    with pytest.raises(obs.IntegrityError):
        obs.reports()
    monkeypatch.setattr(_load, "_pack_bytes", lambda name: raw)
    with pytest.raises(obs.IntegrityError):
        obs.experimental()
