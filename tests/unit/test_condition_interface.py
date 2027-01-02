"""Fixed contact states, explicit derivations and statistics with scoped assumptions."""

import json

import numpy as np
import pytest

import opensolids as osl


def local(*tables):
    return osl.custom(
        "coupon", tables, process="test", condition="synthetic", source="unit test"
    )


def pair(**changes):
    left = local(osl.table("E", [150], [2]))
    opts = {
        "first": left,
        "second": "ref:al-6061-t6",
        "tables": osl.table(
            "contact_conductance", [100, 200], [50, 100], method="linear"
        ),
        "process": "bolted",
        "condition": "vacuum",
        "source": "synthetic test",
        "pressure_Pa": 1e6,
        "roughness_m": (0.2e-6, 0.4e-6),
        "roughness_measure": "Ra",
        "parameters": {"atmosphere": "vacuum"},
    }
    return osl.interface(**{**opts, **changes})


def test_pair_order_fixed_state_and_reciprocal():
    m = pair()
    assert m.id.startswith("interface:") and m.identity.kind == "interface"
    assert m.available_properties() == ["contact_conductance"]
    assert dict(m.identity.parameters)["second"] == "ref:al-6061-t6"
    assert (
        m.contact(
            150, pressure_Pa=1e6, roughness_m=(0.2e-6, 0.4e-6), roughness_measure="Ra"
        )
        == 75
    )
    np.testing.assert_equal(m.contact([100, 200]), [50, 100])
    r = m.derive("contact_resistance", 150, units="cm**2*K/W")
    assert r.value == pytest.approx(1e4 / 75)
    assert r.inputs[0].condition_id == m.id and r.inputs[0].value == 75
    json.dumps(r.as_dict(), allow_nan=False)
    result = m.check_coverage([100, 200], ["contact_conductance", "contact_resistance"])
    assert result["properties"]["contact_conductance"]["supported"]
    assert not result["properties"]["contact_resistance"]["supported"]
    assert not result["analyses"]["steady_thermal"]["supported"]
    assert osl.restore(json.loads(json.dumps(m.snapshot()))) == m
    for variation in (
        {"pressure_Pa": 1e5},
        {"roughness_measure": "Rq"},
        {"roughness_m": (0.4e-6, 0.2e-6)},
        {"process": "brazed"},
        {"condition": "other"},
        {"second": "ref:ss316"},
    ):
        assert pair(**variation).id != m.id
    for kw in (
        {"pressure_Pa": 1e6 + 0.1},
        {"roughness_measure": "Ra", "roughness_m": (0.4e-6, 0.2e-6)},
        {"roughness_measure": "Rq", "roughness_m": (0.2e-6, 0.4e-6)},
    ):
        with pytest.raises(osl.NoEstimateError):
            m.contact(150, **kw)
    with pytest.raises(osl.NoEstimateError):
        m.contact(201)
    with pytest.raises(TypeError):
        osl.get("ref:al-6061-t6").contact(150)


def test_contact_unknown_is_not_a_wildcard():
    resistance = osl.table("contact_resistance", [300, 450], [0.001, 0.0001])
    m = pair(
        pressure_Pa=None,
        roughness_m=None,
        roughness_measure=None,
        process="welded",
        tables=resistance,
        steps=[osl.Step("age", 500, 3600)],
    )
    assert m.contact(300) == 0.001
    assert m.derive("contact_conductance", 300).value == 1000
    assert m.identity.steps[0].temperature_K == 500
    with pytest.raises(osl.NoEstimateError):
        m.contact(300, pressure_Pa=0)
    with pytest.raises(osl.NoEstimateError):
        m.contact(400)
    with pytest.raises(TypeError):
        pair(first=m)
    for kw in (
        {"roughness_measure": None},
        {"roughness_m": [-1e-6, None]},
        {"pressure_Pa": -1},
        {"parameters": {"pressure": "20 Pa"}},
        {"tables": osl.table("k", [100], [5])},
        {"tables": [resistance, osl.table("contact_conductance", [300], [1000])]},
    ):
        with pytest.raises(ValueError):
            pair(**kw)


def test_explicit_isotropic_and_volumetric_derivations():
    m = local(
        osl.table("E", [100], [150], "GPa"),
        osl.table("nu", [100], [0.25]),
        osl.table("k", [100], [8]),
        osl.table("rho", [100, 200], [2e3, 2e3]),
        osl.table("cp", [100], [400]),
    )
    assert m.derive("diffusivity", 100, units="mm**2/s").value == pytest.approx(10.0)
    for k, expected in (("G", 60.0), ("K", 100.0)):
        assert k not in m.available_properties()
        with pytest.raises(ValueError):
            m.derive(k, 100)
        r = m.derive(k, 100, isotropic=True, units="GPa")
        assert r.value == pytest.approx(expected)
        assert [i.property_key for i in r.inputs] == ["E", "nu"]
        assert not r.design_allowable and r.method == "derived"
    with pytest.raises(osl.NoEstimateError):
        m.derive("diffusivity", 200)
    with pytest.raises(osl.NoEstimateError):
        osl.get("obs:lt-in718-hot-rolled").derive("G", 100, isotropic=True)


def test_ci_requires_individual_identified_repeats_and_user_assumption():
    m = osl.get("obs:aa-adams-ram-zx")
    with pytest.raises(ValueError):
        m.statistics("E", 20, confidence=0.95)
    stats = m.statistics("E", 20, units="GPa", confidence=0.95, assume_iid_normal=True)
    assert stats["n"] == 5 and len(set(stats["specimen_ids"])) == 5
    assert stats["mean"] == pytest.approx(77.82)
    assert stats["sample_sd"] == pytest.approx(6.180372157)
    # t_0.975 with four degrees of freedom is about 2.776445.
    half = 2.776445 * stats["sample_sd"] / 5**0.5
    assert stats["confidence_interval"] == pytest.approx([77.82 - half, 77.82 + half])
    assert not stats["design_allowable"] and "assumed by user" in stats["distribution"]
    grouped = local(
        osl.table(
            "k",
            [100, 200],
            [2.0, 3.0],
            method="linear",
            uncertainty=[0.1, 0.05],
            uncertainty_kind="reported",
            n=5,
        )
    )
    for t in (100, 150):
        with pytest.raises(osl.NoEstimateError):
            grouped.statistics("k", t, confidence=0.95, assume_iid_normal=True)
    for invalid in (-1.0, 0, 1.0, True, np.nan):
        with pytest.raises(ValueError):
            m.statistics("E", 20, confidence=invalid, assume_iid_normal=True)


def test_bonded_pair_has_a_distinct_property_namespace():
    k = osl.table("joint_k", [250, 300], [40, 50], method="linear")
    uts = osl.table("joint_uts", [250], [200], "MPa")
    bonded = pair(process="brazed", tables=[k, uts])
    assert bonded.identity.kind == "bonded_pair"
    assert bonded.estimate("joint_k", 275).value == 45
    assert bonded.estimate("joint_uts", 250).value == 200e6
    assert osl.restore(json.loads(json.dumps(bonded.snapshot()))) == bonded
    with pytest.raises(TypeError):
        bonded.contact(250)
    with pytest.raises(ValueError):
        pair(tables=[k, osl.table("contact_resistance", [250], [0.1])])
    with pytest.raises(ValueError):
        local(k)
    with pytest.raises(TypeError):
        osl.composite("invalid", {"joint_k": bonded}, assumptions=["no"])
    with pytest.raises(TypeError):
        pair(first="study:pianese21-bond-316l")


def test_released_contacts_do_not_round_or_bridge_pressures(capsys):
    from opensolids.cli.main import main
    from opensolids.units import UREG

    m = osl.get("SS316L / CuCrZr", pressure_Pa=5010000)
    assert m.id == "study:liang19-pressed-5010kpa"
    assert m.identity.pressure_Pa == 5010000
    assert m.contact(UREG.Quantity(102.87, "degC"), pressure_Pa=5010000) == 5185
    assert m.statistics("contact_conductance", 376.02)["uncertainty"] == pytest.approx(
        0.062 * 5185
    )
    assert m.derive("contact_resistance", 376.02).value == pytest.approx(1 / 5185)
    with pytest.raises(osl.NoEstimateError):
        m.contact(376.02, pressure_Pa=5000000)
    with pytest.raises(osl.NoEstimateError):
        m.contact(376.02, roughness_m=(1e-6, 1e-6), roughness_measure="Ra")
    with pytest.raises(osl.NoEstimateError):
        m.contact(373.15)
    assert not osl.conditions(m.id, pressure_Pa=0)
    assert not osl.conditions("SS316L / CuCrZr", pressure_Pa=5000000)
    assert len(osl.conditions("SS316L / CuCrZr", property="contact_conductance")) == 15
    n = osl.get("SS316L / CuCrZr", pressure_Pa=5020000)
    assert n.statistics("contact_conductance", 475.13)["uncertainty"] is None
    assert main(["conditions", "SS316L / CuCrZr", "--pressure-pa", "5010000"]) == 0
    (c,) = json.loads(capsys.readouterr().out)
    assert c["id"] == m.id
    assert osl.restore(m.snapshot()).contact(376.02) == 5185


def test_cryogenic_copper_pair_is_not_an_ofhc_grade():
    m = osl.get("Cu / Cu", pressure_Pa=40000)
    np.testing.assert_equal(m.contact([110, 147, 157, 170]), [2422, 2576, 2618, 2674])
    assert osl.get("Cu / Cu", pressure_Pa=20000).contact(157) == 1582
    assert not osl.conditions("OFHC", pressure_Pa=40000)
    assert not osl.conditions("CuCrZr / SS316L", pressure_Pa=105000000)
    with pytest.raises(osl.NoEstimateError):
        m.contact(148)
    with pytest.raises(ValueError):
        osl.get(m.id, pressure_Pa=True)
    with pytest.raises(osl.MaterialUnavailableError):
        osl.get(m.id, pressure_Pa=np.nextafter(40000.0, 41000.0))


def test_weld_geometry_history_and_brazed_interface_controls():
    a, b, spun, plate = (
        osl.get("study:ellis05-84-" + x) for x in ("round", "full", "spun", "plate")
    )
    for m in [a, b, spun]:
        assert m.identity.kind == "bonded_pair"
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y(811.15)
    assert a.nominal("joint_yield_02")["value"] == pytest.approx(203.6e6)
    assert b.nominal("joint_yield_02")["evidence"][0]["n"] == 8
    with pytest.raises(osl.NoEstimateError):
        b.nominal("joint_reduction_of_area")
    assert spun.nominal("joint_uts")["value"] == pytest.approx(419.5e6)
    with pytest.raises(osl.NoEstimateError):
        spun.value("joint_uts", 298.15)
    assert spun.value("joint_uts", 811.15) == pytest.approx(176.6e6)
    assert plate.sigma_y_02(811.15) == pytest.approx(107.8e6)
    assert plate.nominal("sigma_y_02")["value"] == pytest.approx(225.6e6)
    assert not spun.check_coverage((811.15, 811.15), ["joint_uts"])["analyses"][
        "yield"
    ]["supported"]
    assert osl.get("study:wang23-t2-316l").nominal("joint_shear")["value"] == 205e6
    m = osl.get("study:scherman22-rotor-b")
    assert m.identity.steps[-1].duration_s == 18000
    assert m.nominal("joint_shear")["evidence"][0]["uncertainty_SI"] == 15.7e6
    assert not m.available_properties()
    for key in ("joint_yield_02", "joint_elongation", "joint_reduction_of_area"):
        with pytest.raises(ValueError):
            osl.table(key, [300, 400], [0.1, 0.2], method="linear")
    for key, v in (("joint_elongation", -0.01), ("joint_reduction_of_area", 1.1)):
        with pytest.raises((ValueError, osl.DataIntegrityError)):
            pair(tables=[osl.table(key, [350], [v])], process="welded")


def test_custom_bonded_yield_is_never_bulk_yield():
    s = osl.table(
        "joint_yield_02", [300, 500], [240, 120], "MPa", locator="illustrative coupon"
    )
    joint = pair(process="welded", tables=[s])
    assert joint.identity.kind == "bonded_pair"
    assert joint.available_properties() == ["joint_yield_02"]
    y = joint.estimate("joint_yield_02", 300)
    assert y.value == 240e6 and y.property_key == "joint_yield_02"
    assert y.source_sha256 == joint.id.split(":")[-1]
    assert "user-supplied" in y.source_hash_basis
    assert osl.restore(joint.snapshot()) == joint
    for key in ("sigma_y", "sigma_y_02"):
        with pytest.raises(osl.NoEstimateError):
            joint.value(key, 300)
    with pytest.raises(ValueError):
        local(s)
