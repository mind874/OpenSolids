"""Directional CuCrZr results, digitizations and independent balance checks."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.units import UREG

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def catalog():
    return obs.cucrzr()


def test_provenance_and_route_limitations(catalog):
    assert catalog.pack_id == "cucrzr" and len(catalog) == 75
    assert len(catalog.conditions) == 19
    assert Counter(r.basis for r in catalog.find()) == {
        "measured": 56,
        "derived": 2,
        "digitized": 17,
    }
    assert len(catalog.find(held=True)) == 9
    assert len(catalog.find(material="CuCrZr", route="LPBF")) == 75
    assert not catalog.find(route="wrought") and not catalog.find(property="rho")
    assert not catalog.find(temperature="RT")
    with pytest.raises(obs.UnsupportedRequest):
        catalog.evaluate(material="CuCrZr", temperature=298.15, property="k")
    for sid, name in [("lc-candela", "candela2024"), ("lc-xie", "xie2025")]:
        source = catalog.sources[sid]
        data = (ROOT / f"tools/data/{name}.json").read_bytes()
        assert source.sha256 == hashlib.sha256(data).hexdigest()
        assert (
            source.attribution["license_url"]
            == "https://creativecommons.org/licenses/by/4.0/"
        )
        assert name in source.attribution["sha256_basis"]
        controls = json.loads(data)
        assert source.doi == controls["doi"] and source.attribution["authors"]
        expected = {source.sha256, *controls.get("images", {}).values()}
        for row in catalog.find(source_id=sid):
            assert {item["sha256"] for item in row.support} == expected
            assert "file unverified" in row.flags
            assert row.dependencies == (sid,)
            assert row.held == ("specific hold" in row.flags)


def test_candela_processing_temperature_is_never_the_test_temperature(catalog):
    bars = catalog.find(source_id="lc-candela", temperature="unknown")
    assert len(bars) == 40 and all(r.T_K is None for r in bars)
    assert not catalog.find(
        source_id="lc-candela", temperature=UREG.Quantity(550, "degC")
    )
    assert {r.condition.orientation for r in bars} == {"horizontal", "vertical"}
    strength = catalog.get(condition_id="lc-candela-1h", property="sigma_y")
    assert (strength.n, strength.value_SI, strength.uncertainty_SI) == (2, 377e6, 7e6)
    assert strength.uncertainty_kind == "standard deviation"
    assert strength.history["yield_definition"] == "unspecified"
    assert "550 °C for 1 h" in strength.condition.state
    assert catalog.get(condition_id="lc-candela-1v", property="sigma_y").n == 3
    assert catalog.get(condition_id="lc-candela-0h", property="E").value_SI == 104.44e9
    assert catalog.get(
        condition_id="lc-candela-0h", property="elongation"
    ).value_SI == pytest.approx(0.318)
    held = catalog.find(hold_id="candela-average")
    assert {(r.condition.orientation, r.value) for r in held} == {
        ("horizontal", 258.36),
        ("vertical", 212),
    }
    assert sum(r.value for r in held) / 2 == pytest.approx(235.18)
    assert all("253 MPa" in r.holds["candela-average"] for r in held)
    heat = catalog.get(condition_id="lc-candela-3v-k", property="k")
    assert (heat.value, heat.uncertainty, heat.unit) == (320, 5, "W/(m*K)")
    assert heat.n == 1 and heat.history["heat_flux_count"] == 3
    assert "unspecified" in heat.uncertainty_kind
    assert heat.method == "guarded_comparative_longitudinal_heat_flow"


def test_xie_different_test_geometries_and_reported_conflicts(catalog):
    ambient = catalog.get(temperature=298.15, property="sigma_y")
    assert (ambient.condition_id, ambient.n) == ("lc-xie-rt", 4)
    assert ambient.value_SI == 487e6 and ambient.basis == "digitized"
    assert ambient.uncertainty_SI == 10e6 and "read-off" in ambient.uncertainty_kind
    assert (
        ambient.history["aggregation"]
        == ambient.history["yield_definition"]
        == "unspecified"
    )
    assert ambient.history["marker"] == "green star, present work"
    assert catalog.get(hold_id="xie-peak").value == 585
    hot = catalog.get(temperature=873.15, property="sigma_uts")
    assert (
        hot.condition_id == "lc-xie-hot"
        and hot.condition.form != ambient.condition.form
    )
    assert hot.row_id == "f43c33873b335f86c9cfedb3"
    assert hot.value == 180 and "199 MPa" in hot.holds["xie-conflict"]
    assert catalog.get(hold_id="xie-extension").value == 3.8
    assert len(catalog.find(hold_id="xie-ablation", temperature=973.15)) == 3
    assert not catalog.find(held=False, condition_id="lc-xie-hot", temperature=973.15)
    assert (
        len(catalog.find(held=False, condition_id="lc-xie-thermal", temperature=973.15))
        == 3
    )


def test_xie_cross_property_balance_is_diagnostic_only(catalog):
    assert not catalog.find(property="cp", temperature=298.15)
    ambient = catalog.get(property="k", temperature=298.15)
    assert "xie-ambient" in ambient.holds and "thermal_balance" not in ambient.history
    for t in (100, 300, 500, 700, 900):
        cp, d, k = (
            catalog.get(property=p, temperature=UREG.Quantity(t, "degC"))
            for p in ("cp", "diffusivity", "k")
        )
        assert (cp.unit_SI, d.unit_SI, k.unit_SI) == ("J/(kg*K)", "m^2/s", "W/(m*K)")
        assert k.method == "conductivity_from_diffusivity_cp_density"
        assert k.history["underlying_basis"] == "derived"
        balance = k.history["thermal_balance"]
        assert balance["density_control"]["temperature"] == "unspecified"
        implied = cp.value_SI * d.value_SI * 8850
        assert balance["implied_W_per_mK"] == pytest.approx(implied)
        assert balance["implied_minus_source_W_per_mK"] == pytest.approx(
            implied - k.value_SI
        )
        if t == 100:
            assert "xie-inputs" in k.holds and k.value_SI == 320
            assert implied == pytest.approx(329.2377)
        else:
            assert not k.held and abs(implied - k.value_SI) < 2


def test_rebuild_copper_controls_without_raw_images(tmp_path):
    if not (ROOT / "research/verify.py").is_file():
        pytest.skip("Optional local archive")
    db = tmp_path / "evidence.sqlite"
    for script in ("research/verify.py", "tools/cucrzr_observations.py"):
        subprocess.run(
            [sys.executable, "-B", script, "--database", str(db)], cwd=ROOT, check=True
        )
