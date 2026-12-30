"""Audit the discrete AlSi10Mg observations and their figure coordinates."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.observations._thermal import thermal
from opensolids.units import UREG


@pytest.fixture(scope="module")
def db():
    return thermal()


def test_pack_and_source(db):
    assert db.pack_id == "thermal"
    assert len(db) == len({r.row_id for r in db.find()}) == 105
    assert (
        len(db.discover(material="AlSi10Mg", route="LPBF", orientation="unknown")) == 9
    )
    assert len(db.find(held=True)) == 16
    assert len(db.find(held=False)) == 89
    assert Counter(r.property for r in db.find()) == {
        "rho": 9,
        "cp": 36,
        "k": 28,
        "diffusivity": 32,
    }
    assert set(db.sources) == {"lc-akwaboa"}
    source = db.sources["lc-akwaboa"]
    assert source.doi == "10.3390/ma16144920"
    assert (
        source.attribution["license_url"]
        == "https://creativecommons.org/licenses/by/4.0/"
    )
    assert "Akwaboa" in source.attribution["authors"]
    assert source.attribution["changes"]
    assert (
        source.sha256
        == "1db20ff5737a5f055be805b2012c3679e8bf9eaae6824423ed46e2a0995c443b"
    )
    for r in db.find():
        assert r.revision == db.revision and r.pack_id == "thermal"
        assert r.dependencies == ("lc-akwaboa",)
        assert r.support[0]["sha256"] == source.sha256
        assert r.research_manifest_sha256 is not None and r.pilot_sha256 is None
        assert r.held == (r.review_status == "hold") == ("specific hold" in r.flags)
        assert r.event_observed is r.right_censored is None
        assert r.specimen_id is None
        assert json.loads(json.dumps(r.as_dict(), allow_nan=False)) == r.as_dict()


def test_table_3_preserves_rt_condition_and_spread(db):
    expected = [
        (2620, 3),
        (2681, 7),
        (2715, 5),
        (2661, 8),
        (2651, 4),
        (2644, 6),
        (2696, 5),
        (2697, 3),
        (2695, 5),
    ]
    assert len(db.find(temperature="RT")) == len(expected)
    assert not db.find(temperature="unknown")
    for i, values in enumerate(expected, start=1):
        row = db.get(condition_id=f"lc-akwaboa-{i}", property="rho", temperature="RT")
        assert row.T_K is None and row.n is None
        assert row.uncertainty_kind == "Reported ±, type unspecified"
        assert row.method == "helium_pycnometry" and row.unit_SI == "kg/m^3"
        assert (row.value_SI, row.uncertainty_SI) == pytest.approx(values)
        assert row.history["diameter_mm"] == 8 and row.history["thickness_mm"] == 5
        assert row.history["sample_index"] == i
        assert row.history["power_W"] == (50, 75, 100)[(i - 1) // 3]
        assert row.history["speed_m_per_s"] == (0.2, 0.4, 0.6)[(i - 1) % 3]
        assert row.history["layer_um"] == 30 and row.history["hatch_um"] == 100
        assert row.held == (i == 3)
    for t in (293.15, 298.15, 373.15, 473.15):
        assert not db.find(property="rho", temperature=t)


def test_all_markers_use_figure_axes_and_original_units(db):
    expected = {
        "cp": ("2b", "comparative_heat_capacity", 0.006, 1000),
        "diffusivity": ("2d", "laser_flash", 0.6, 1e-6),
        "k": ("2f", "conductivity_from_diffusivity_cp_density", 2, 1),
    }
    markers = {
        100: "green down triangle",
        200: "blue up triangle",
        300: "red circle",
        400: "black square",
    }
    for r in db.find(basis="digitized"):
        panel, method, tolerance, scale = expected[r.property]
        fig = r.history["figure"]
        assert fig["pdf_page"] == 4 and fig["panel"] == panel
        assert fig["jpeg_sha256"] == r.support[1]["sha256"]
        assert fig["marker"] == markers[int(r.original["temperature"])]
        assert r.n == r.history["protocol_samples_per_temperature"] == 3
        assert (
            not fig["error_bars_transcribed"]
            and not r.history["thermal_sequence_known"]
        )
        assert r.method == method and r.uncertainty == tolerance
        assert r.uncertainty_kind == "estimated read-off tolerance only"
        assert r.value_SI == pytest.approx(r.value * scale, rel=1e-12, abs=0)
        assert r.uncertainty_SI == pytest.approx(tolerance * scale, rel=1e-12, abs=0)
        assert fig["y_axis"]["unit"] == r.unit
        assert r.T_K == float(r.original["temperature"]) + 273.15
        for axis, expected_value in (("x", r.history["sample_index"]), ("y", r.value)):
            a, b = fig[f"{axis}_axis"]["tick_pixels"]
            low, high = fig[f"{axis}_axis"]["tick_values"]
            step = (high - low) / (b - a)
            value = low + step * (fig[f"{axis}_px"] - a)
            assert round(value, 0 if axis == "x" else fig["decimals"]) == expected_value
        assert (
            fig["vertical_allowance_px"] * abs(step) + 0.5 * 10 ** -fig["decimals"]
            <= tolerance
        )


def test_k_dependencies_are_same_condition_and_inherit_holds(db):
    closed, missing = [], []
    for r in db.find(property="k"):
        assert r.basis == "digitized" and r.history["source_basis"] == "derived"
        inputs = r.history["input_row_ids"]
        assert set(inputs) == {"rho", "diffusivity", "cp"}
        values = {}
        for key, uid in inputs.items():
            t = "RT" if key == "rho" else r.T_K
            query = {"condition_id": r.condition_id, "temperature": t, "property": key}
            if uid is None:
                assert key == "diffusivity" and not db.find(**query)
                continue
            other = db.get(uid, **query)
            assert set(other.holds) <= set(r.holds)
            values[key] = other.value_SI
        if len(values) == 3:
            assert not r.history["missing_inputs"]
            closed.append(abs(math.prod(values.values()) / r.value_SI - 1))
        else:
            assert r.history["missing_inputs"] == ("diffusivity",)
            assert r.held and "akwaboa-input-gap" in r.holds
            missing.append((r.history["sample_index"], r.T_K))
    assert len(closed) == 24 and max(closed) < 0.005
    assert sorted(missing) == [(1, 373.15), (1, 473.15), (2, 373.15), (2, 473.15)]
    assert len(db.find(hold_id="akwaboa-density")) == 4
    assert len(db.find(hold_id="akwaboa-cp-label")) == 13
    for t in (373.15, 473.15, 573.15, 673.15):
        second, third = (
            db.get(condition_id=f"lc-akwaboa-{i}", property="cp", temperature=t)
            for i in (2, 3)
        )
        assert second.value < third.value and second.held and third.held


def test_no_proxy_or_filled_gap(db):
    q = {"condition_id": "lc-akwaboa-7", "property": "k"}
    row = db.get(**q, temperature=UREG.Quantity(200, "degC"))
    assert row.value == 144 and row.uncertainty == 2 and not row.held
    assert (row.history["figure"]["x_px"], row.history["figure"]["y_px"]) == (
        1387,
        1484,
    )
    with pytest.raises(TypeError):
        row.history["input_row_ids"]["rho"] = None
    for t in (np.nextafter(473.15, 0), 400, 773.15):
        assert not db.find(**q, temperature=t)
    assert not db.find(material="Al6061")
    assert not db.find(condition_id="lc-akwaboa-1", property="k", temperature=573.15)
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(**q, temperature=473.15)
    with pytest.raises(obs.UnsupportedRequest):
        db.allowable(**q)


def test_thermal_corruption_stops_loading(monkeypatch):
    original = _load._pack_bytes
    monkeypatch.setattr(
        _load, "_pack_bytes", lambda filename: original(filename) + b" "
    )
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        thermal()


def test_rebuild_offline(tmp_path):
    root = Path(__file__).resolve().parents[2]
    if not (root / "research/verify.py").is_file():
        pytest.skip("Research checkout unavailable")
    db = tmp_path / "evidence.sqlite"
    for script in ("research/verify.py", "tools/thermal_observations.py"):
        subprocess.run(
            [sys.executable, "-B", script, "--database", str(db)], cwd=root, check=True
        )
    local = obs.open_research(db)
    for row in thermal().find():
        archived = local.get(row.row_id)
        assert row.original == archived.original
        assert row.value_SI == archived.value_SI
        assert row.T_K == archived.T_K
