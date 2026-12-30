import json
import math

import numpy as np
import pytest

import opensolids as osl
from opensolids.units import UREG


def test_material_lookup_and_property_calls():
    mat = osl.material("al-6061-t6")
    k = mat.k(300.0)
    assert isinstance(k, float) and k > 0
    E = mat.E([77.0, 293.15])
    assert isinstance(E, np.ndarray)
    assert E.shape == (2,)
    assert mat.k(UREG.Quantity(25, "degC")) == mat.k(298.15)


def test_eps_th_reference_shift_behavior():
    mat = osl.material("al-6061-t6")
    eps_default = mat.eps_th(120.0)
    eps_shifted = mat.eps_th(120.0, T_ref=150.0)
    assert eps_default != eps_shifted
    assert mat.eps_th(150.0, T_ref=150.0) == 0
    assert eps_shifted == pytest.approx(
        (eps_default - mat.eps_th(150)) / (1 + mat.eps_th(150))
    )


def test_unit_conversion_strength_to_mpa():
    mat = osl.material("grcop-42-lpbf-ht-tensile")
    assert mat.sigma_y(298.15) == pytest.approx(283_500_000)
    assert mat.sigma_y(298.15, units="MPa") == pytest.approx(283.5)
    result = mat.evaluate("sigma_y", 298.15, purpose="reference", units="MPa")
    assert result.uncertainty[0]["value"] == 2.5
    assert result.uncertainty[0]["kind"].startswith("2σ")
    assert result.evidence[0]["notes"] == "Yield convention unspecified."


def test_diffusivity_is_explicit_without_density_assumptions():
    mat = osl.material("in718-lpbf-as-deposited")
    assert mat.diffusivity(323.15) == pytest.approx(3.077e-6)
    assert mat.diffusivity(323.15, units="mm^2/s") == pytest.approx(3.077)
    assert mat.k(323.15) == 11.666
    assert mat.cp(323.15) == 462.345
    assert mat.rho(323.15) == 8200
    result = mat.evaluate("k", 323.15, purpose="reference")
    assert result.evidence[0]["basis"] == "derived"
    for key in ("cp", "rho", "diffusivity"):
        assert (
            result.evidence[0]["inputs"][key]
            == mat.evaluate(key, 323.15, purpose="reference").row_ids[0]
        )
    for key in mat.available_properties():
        with pytest.raises(ValueError):
            mat.curve(key)(1273.15)


def test_exact_discrete_points_and_query_trace():
    cond = "gc-cortis-ht-c"
    result = osl.evaluate(
        cond, "k", np.array([[200.0, 40.0], [40.0, 200.0]]), purpose="reference"
    )
    np.testing.assert_allclose(result.value, [[291.6, 252.4], [252.4, 291.6]])
    assert result.material_id == "grcop-42-lpbf-ht-k"
    assert result.query == cond
    assert result.row_ids[1] == result.row_ids[2] == "673bcdb1ee9af7f087fca038"
    assert not result.clamped.any()
    assert result.code_version == osl.__version__
    assert len(result.data_revision) == 64
    assert result.sources[0].metadata["doi"] == "10.3390/met15060604"
    assert (
        json.loads(json.dumps(result.as_dict(), allow_nan=False))["value"]
        == result.value.tolist()
    )
    for policy in (None, "raise", "clamp", "extrapolate"):
        for T in (77.0, math.nextafter(40, 41), 298.15, [40.0, 77.0, 200.0]):
            with pytest.raises(ValueError):
                osl.material(cond).k(T, policy=policy)


def test_list_providers_and_search():
    assert osl.list_providers() == ["curated-public", "mil-hdbk-5", "nist-cryo", "ntrs"]
    assert all(hit.provider == "canonical" for hit in osl.search("cucrzr"))
    hits = osl.search("cucrzr", include_provider_records=True)
    ids = {r.id for r in hits}
    assert {"cucrzr-lpbf-dat-zheng", "curated-public:cucrzr-lpbf-dat-zheng"} <= ids
    assert "ntrs:20210010991:cucrzr" not in ids


def test_temperature_and_purpose_are_explicit():
    with pytest.raises(TypeError):
        osl.evaluate("ss316", "k", 20)
    for purpose in ["allowable", "design", "qualification", "", None]:
        with pytest.raises(ValueError, match="reference"):
            osl.evaluate("ss316", "k", 20, purpose=purpose)
    with pytest.raises(ValueError):
        osl.material("ss316").k(700)
    response = osl.evaluate(
        "ss316", "k", [299.0, 700.0], purpose="reference", policy="clamp"
    )
    assert response.evaluated_temperature_K.tolist() == [299.0, 300.0]
    assert response.clamped.tolist() == [False, True]
