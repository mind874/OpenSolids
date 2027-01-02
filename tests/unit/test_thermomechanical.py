"""Independent physical, source, review and lookup checks for the added experiments."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import mean

import numpy as np
import pytest

# Keep the retired recipe behavior under direct regression tests for migration.
import opensolids as osl
from opensolids import _profiles as historical
from opensolids import observations as obs
from opensolids.units import UREG

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def db():
    return obs.thermomechanical()


def test_published_pack_keeps_source_specific_evidence_and_licenses(db):
    assert len(db) == 184 and len(db.conditions) == 26
    assert Counter(r.source_id for r in db.find()) == {
        "tm-chen": 40,
        "sx-chen": 96,
        "tm-adamczyk": 18,
        "tm-chierici": 16,
        "tm-tosto": 13,
        "tm-promakhov": 1,
    }
    assert Counter(r.basis for r in db.find()) == {
        "measured": 29,
        "derived": 99,
        "digitized": 56,
    }
    assert Counter(r.temperature_kind for r in db.find()) == {
        "unknown": 24,
        "numeric": 154,
        "RT": 6,
    }
    assert Counter(key for r in db.find() for key in r.holds) == {
        "tm-625-mean": 9,
        "tm-tosto-cp": 1,
        "tm-tosto-k": 3,
        "tm-tosto-uts": 3,
    }
    assert not db.find(material="SS316")
    assert not db.find(basis="digitized", held=True)
    for row in db.find():
        assert row.research_manifest_sha256 is row.pilot_sha256 is None
        assert row.review_status == ("hold" if row.held else "observation_only")
        assert row.history and row.locator and len(row.source.sha256) == 64
        assert row.source.attribution["authors"]
        assert (
            "creativecommons.org/licenses/by/4.0"
            in row.source.attribution["license_url"]
        )
        assert row.pack_id == "thermomechanical" and row.revision == db.revision
        assert row.unit_SI
        if "tm-tosto-cp" in row.holds:
            assert row.value_SI is row.uncertainty_SI is None
            assert any("withheld" in step for step in row.transformations)
        else:
            assert row.value_SI > 0
        json.dumps(row.as_dict(), allow_nan=False)
        with pytest.raises(TypeError):
            row.history["instrument"] = "new"
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(property="cp")


def test_pack_rebuild_is_offline_and_byte_exact():
    result = subprocess.run(
        [sys.executable, "tools/thermomechanical_observations.py"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    assert obs.thermomechanical().revision in result.stdout


@pytest.mark.parametrize(("grade", "labels"), [(42, (6, 7, 8)), (84, (1, 2))])
def test_xenon_flash_builds_have_real_coordinates_and_chart_precision(
    db, grade, labels
):
    grid = [25, 100, 200, 300, 400, 500, 600, 700]
    profile = historical.get(f"GRCop-{grade} AM")
    for t in grid:
        query = UREG.Quantity(t, "degC")
        trace = profile.estimate("diffusivity", query, units="mm^2/s")
        rows = trace.records()
        assert trace.method == "point" and trace.input_basis == ("digitized",)
        assert trace.origin == "observation_mean" and not trace.proxy
        assert {r.condition_id for r in rows} == {
            f"tm-lpbf-{grade}-{i}" for i in labels
        }
        assert trace.value == pytest.approx(mean(r.value for r in rows), rel=1e-14)
        assert all(r.T_K == trace.temperature_K and r.unit == "mm^2/s" for r in rows)
        for row in rows:
            assert row.condition.state == "HIP" and row.condition.route == "LPBF"
            assert row.method == "xenon_flash" and row.n == 3
            assert row.uncertainty is None and row.history["cycles"] == 2
            assert row.history["flash_source"] == "xenon lamp"
            assert row.value_SI == pytest.approx(row.value / 1e6, rel=1e-14)
            f = row.history["figure"]
            assert f["reading_allowance_mm2_s"] == 0.4
            _, _, top, bottom = f["axes_px"]
            reconstructed = 50 + (bottom - f["y_center_px"]) * 60 / (bottom - top)
            assert abs(row.value - reconstructed) <= 0.050001
            assert db.get(row.row_id).split_block == "kt-bhandari"
    at_room = profile.estimate("diffusivity", 293.15)
    assert at_room.method == "ambient" and at_room.basis_K == (298.15,)
    for out in [math.nextafter(293.15, 0), math.nextafter(973.15, math.inf)]:
        with pytest.raises(osl.NoEstimateError):
            profile.estimate("diffusivity", out)
    middle = profile.estimate("diffusivity", 773.15, units="mm^2/s")
    assert middle.value == pytest.approx({42: 86.2, 84: 78.05}[grade])


def test_strain_reconstructs_all_secant_parents_without_creating_new_specimens(db):
    baseline = UREG.Quantity(20, "degC")
    strains = db.find(property="eps_th", reference_temperature=baseline)
    assert len(strains) == 96
    assert not db.find(property="eps_th", reference_temperature=293)
    assert not db.find(property="alpha")
    parents = obs.expansion()
    assert {r.history["parent_row_id"] for r in strains} == {
        r.row_id for r in parents.find(property="alpha_mean", held=False)
    }
    for row in strains:
        h = row.history
        parent = parents.get(h["parent_row_id"])
        assert (h["parent_pack"], h["parent_revision"]) == (
            parent.pack_id,
            parent.revision,
        )
        assert parent.reference_K == row.reference_K == 293.15
        assert (
            row.specimen_id == parent.specimen_id and row.condition == parent.condition
        )
        assert parent.split_block == row.split_block
        assert row.method == "secant_to_strain" and row.basis == "derived"
        assert row.T_K == parent.T_K and parent.unit == "ppm/K"
        assert row.unit == "mm/mm" and row.unit_SI == "1"
        expected = (
            Decimal(parent.original["value"])
            * (Decimal(parent.original["temperature"]) - 20)
            / 10**6
        )
        assert Decimal(row.original["value"]) == expected
        assert row.value == float(expected) and not row.held
        assert h["pretest_treatment"] is None and h["heating_cycles"] == (2, 3)


@pytest.mark.parametrize(("name", "count"), [("GRCop-42 AM", 4), ("GRCop-84 AM", 2)])
def test_free_strain_equals_the_interpolated_mean_times_interval(name, count):
    metal = historical.get(name)
    grid = np.linspace(373.15, 1123.15, 3001)
    coeff = metal.alpha_mean(grid, source="sx-chen")
    eps = metal.eps_th(grid, source="sx-chen")
    np.testing.assert_allclose(eps, coeff * (grid - 293.15), rtol=1e-14, atol=0)
    exact, between = metal.sweep(
        "eps_th", UREG.Quantity([100, 125], "degC"), units="ppm"
    )
    assert exact.method == "point" and exact.input_basis == ("derived",)
    assert between.method == "secant" and between.basis_K == (373.15, 423.15)
    assert between.reference_K == 293.15 and not between.proxy
    assert len(between.row_ids) == 2 * count and len(exact.row_ids) == count
    assert {r.history["parent_row_id"] for r in between.records()} == set(
        metal.estimate("alpha_mean", 398.15).row_ids
    )
    assert between.value == pytest.approx(eps[100] * 1e6, rel=1e-14)
    assert not math.isclose(between.value, (eps[0] + eps[200]) * 5e5, rel_tol=1e-6)
    assert (
        metal.sweep(
            "eps_th",
            [293.15, math.nextafter(373.15, 0), math.nextafter(1123.15, math.inf)],
            missing="none",
        )
        == (None,) * 3
    )


def test_lens_316l_retains_three_entries_and_never_pools_temperatures(db):
    profile = historical.get("SS316L AM")
    table = [(4.874, 5.087, 4.873), (4.997, 5.021, 4.851), (5.061, 5.099, 5.101)]
    for i, values in enumerate(table):
        t = UREG.Quantity([40.2, 60.2, 80.2][i], "degC")
        query = {
            "condition_id": "tm-lens-316l",
            "temperature": t,
            "property": "diffusivity",
        }
        with pytest.raises(obs.AmbiguousObservation):
            db.get(**query)
        rows = db.find(**query)
        assert sorted(r.value for r in rows) == sorted(values)
        assert all(
            r.n is r.specimen_id is r.uncertainty is None and not r.held for r in rows
        )
        assert all(
            r.condition.route == "LP-DED" and r.condition.material == "SS316L"
            for r in rows
        )
        assert {r.history["table_data_row"] for r in rows} == set(
            range(1 + 3 * i, 4 + 3 * i)
        )
        trace = profile.estimate("diffusivity", t, units="mm^2/s")
        assert trace.value == pytest.approx(mean(values), rel=1e-14)
        assert not trace.proxy and trace.method == "point"
        assert (
            trace.source.identifier == "tm-adamczyk" and trace.source.route == "LP-DED"
        )
        assert set(trace.row_ids) == {r.row_id for r in rows}
        assert all(
            r.history["possible_thicknesses_mm"] == (3, 4, 6) for r in trace.records()
        )
    assert "64 decimal fields" in db.sources["tm-adamczyk"].attribution["sha256_basis"]
    values = profile.sweep(
        "diffusivity",
        UREG.Quantity(
            [25, math.nextafter(40.2, 0), 50.2, math.nextafter(80.2, 100), 100], "degC"
        ),
        missing="none",
    )
    assert [v is None for v in values] == [True, True, False, True, True]
    assert values[2].value == pytest.approx(mean(table[0] + table[1]) * 1e-6, rel=1e-14)
    assert values[2].method == "linear" and len(values[2].row_ids) == 6
    assert not db.find(property="diffusivity", material="SS316L", route="LPBF")


def test_in625_disputed_flash_results_stay_separate_from_deposit_density(db):
    rows = db.find(condition_id="tm-lens-in625")
    assert len(rows) == 9 and all("tm-625-mean" in r.holds for r in rows)
    assert mean(r.value for r in rows) == pytest.approx(3.877111111111, rel=1e-12)
    assert {float(r.history["printed_pooled_mean_mm2_s"]) for r in rows} == {3.871}
    assert not db.find(material="IN625", property="diffusivity", held=False)
    with pytest.raises(osl.NoEstimateError):
        historical.get("IN625 AM").estimate("diffusivity", 333.35)
    rho = db.get(material="IN625", property="rho")
    assert rho.value_SI == 8422 and rho.unit_SI == "kg/m^3"
    assert rho.temperature_kind == "unknown" and rho.condition.route == "LP-DED"
    assert rho.history["laser_power_W"] == 1300 and not rho.held
    assert rho.source_id == "tm-promakhov" and rho.n is None
    assert not db.find(material="IN625", property="rho", temperature="RT")


def test_sintered_filament_keeps_the_published_units_and_discrepancies(db):
    src = "tm-tosto"
    cp = db.get(source_id=src, property="cp")
    assert (
        cp.holds.keys() == {"tm-tosto-cp"}
        and cp.unit == "J/(kg*K)"
        and cp.value == 0.54
    )
    assert cp.T_K is None and cp.temperature_kind == "unknown"
    assert not db.find(source_id=src, temperature=298.15)
    assert len(db.find(route="MEX", temperature="RT", held=False)) == 3
    for setting in ("fast", "quality", "strong"):
        cid = "tm-fff-" + setting
        rho, d, k, uts = [
            db.get(condition_id=cid, property=p)
            for p in ("rho", "diffusivity", "k", "sigma_uts")
        ]
        assert rho.temperature_kind == "unknown" and d.temperature_kind == "RT"
        assert d.n == rho.n == 5 and not d.held and not rho.held
        assert k.basis == "derived" and "tm-tosto-k" in k.holds
        # Use the printed magnitude for this dimensional check only.
        assert 990 < k.value_SI / (rho.value_SI * d.value_SI * cp.value) < 1010
        assert "tm-tosto-uts" in uts.holds
        assert d.history["setting"].lower() == setting
    inputs = {
        uid
        for s in historical.get("SS316L AM").describe()["series"]
        for ids in s["row_ids"]
        for uid in ids
    }
    assert not inputs.intersection(r.row_id for r in db.find(source_id=src))


def test_unwelded_steel_controls_separate_plane_codes_and_standard_errors(db):
    rows = db.find(source_id="tm-chierici")
    assert len(rows) == 16 and all(r.T_K is None and not r.held for r in rows)
    for r in rows:
        assert r.uncertainty_kind == "standard error (digitized)" and r.uncertainty > 0
        f = r.history["figure"]
        scale = f["top_tick"] / (f["ticks_y_pt"][-1] - f["ticks_y_pt"][0])
        top, bottom = f["cap_y_pt"]
        assert abs((bottom - top) * scale / 2 - r.uncertainty) <= f["reading_allowance"]
        assert (
            abs((f["ticks_y_pt"][-1] - f["top_y_pt"]) * scale - r.value)
            <= f["reading_allowance"]
        )
        assert ("printing" in r.history) == (r.condition.route == "LPBF")
    assert {r.condition.orientation: r.value for r in rows if r.property == "nu"} == {
        "H": 0.295,
        "HV": 0.316,
        "Incl": 0.293,
        "VH": 0.321,
    }
    assert not db.find(route="wrought", property="nu")
    assert db.get(orientation="Horizontal", property="E").value_SI == 195e9
    assert db.get(route="wrought", property="sigma_y").value_SI == 293e6
    assert not db.find(property="nu", orientation="Horizontal")
    assert not db.find(source_id="tm-chierici", temperature="RT")


@pytest.mark.parametrize(
    ("name", "key", "T", "status", "matching", "held"),
    [
        ("SS316L AM", "diffusivity", 313.35, "observations_only", 3, 0),
        ("SS316L AM", "diffusivity", 333.15, "temperature_unavailable", 0, 0),
        ("SS316L AM", "diffusivity", 298.15, "temperature_unavailable", 0, 0),
        ("SS316L AM", "cp", None, "held_only", 1, 1),
        ("IN625 AM", "diffusivity", 333.35, "held_only", 3, 3),
        ("GRCop-42 AM", "eps_th", 773.15, "observations_only", 4, 0),
        ("GRCop-84 AM", "eps_th", 500, "temperature_unavailable", 0, 0),
        ("GRCop-84 AM", "diffusivity", 773.15, "observations_only", 2, 0),
    ],
)
def test_profile_estimates_cannot_be_mistaken_for_exact_material_support(
    name, key, T, status, matching, held
):
    cell = osl.coverage(name, property_key=key, temperature=T)["properties"][key]
    assert (
        cell["status"] == status and cell["reference_ids"] == [] and not cell["support"]
    )
    observed = cell["observations"]
    assert (observed["matching"], observed["held_matching"]) == (matching, held)
    if key == "diffusivity" and name == "SS316L AM":
        assert observed["unheld_room_temperature"] == 3
        assert observed["unheld_temperatures_K"] == [313.35, 333.35, 353.35]
        lpbf = osl.coverage("SS316L", property_key=key, route="LPBF")["properties"][key]
        assert lpbf["status"] == "missing"
    if T is not None and status == "observations_only":
        trace = historical.get(name).estimate(key, T)
        assert len(trace.records()) == matching and trace.purpose == "estimate"
        assert not trace.material_ids
