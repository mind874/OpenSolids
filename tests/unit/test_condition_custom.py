"""Untrusted user definitions must never change official conditions."""

import json
from dataclasses import replace

import numpy as np
import pytest

import opensolids as osl
from opensolids._conditions._identity import digest
from opensolids.units import UREG


def material(*records, **kwargs):
    return osl.custom(
        "My test",
        records,
        alloy="CuCrZr",
        process="LPBF",
        condition="aged",
        source="lab",
        **kwargs,
    )


def sample():
    return material(
        osl.table(
            "k",
            [100, 200],
            [5, 10],
            "W/cm/K",
            method="linear",
            uncertainty=[0.1, 0.2],
            uncertainty_kind="instrument tolerance",
            n=2,
        ),
        osl.table("k", [300, 400], [11, 13], "W/cm/K", method="linear"),
        steps=[osl.Step("age", 750, 7200, "water")],
        orientation="Z",
        parameters={"layer": "30 μm"},
    )


def test_typed_definition_internal_gap_and_endpoint_policy():
    m = sample()
    assert m.mode == "engineering" and m.id.startswith("user:")
    assert m.identity.orientation == "Z" and m.identity.steps[0].duration_s == 7200
    assert dict(m.identity.parameters) == {"layer": "30 μm"}
    assert m.k(150) == 750 and m.k(300) == 1100
    assert m.statistics("k", 200)["uncertainty"] == 20
    assert m.statistics("k", 150)["uncertainty"] is None
    assert m.estimate("k", 200).kind == "user"
    assert not osl.conditions(m.id)
    direct = osl.restore(json.loads(json.dumps(m.snapshot())))
    assert direct == m
    report = m.check_coverage((150, 350), ["k"])
    assert report["status"] == "partial"
    assert report["common"]["internal_gaps_K"] == [
        {"min_K": 200, "max_K": 300, "include_min": False, "include_max": False}
    ]
    assert report["properties"]["k"]["intervals_K"] == [[150, 200], [300, 350]]
    assert report["common"]["endpoints_supported"]
    assert not report["supported"]
    assert m.check_coverage((150, 350), ["k"], require_continuous=False)["supported"]
    for t in (np.nextafter(200, 300), 250, np.nextafter(300, 200)):
        with pytest.raises(osl.NoEstimateError):
            m.curve("k")(t)
    with pytest.raises(osl.NoEstimateError):
        m.integral("k", 150, 350)
    assert m.sweep("k", [150, 250, 350], missing="none")[1] is None
    np.testing.assert_equal(m.integral("k", [100, 300], [200, 400]), [75000, 120000])
    assert m.derivative("k", 350) == 2


def test_inputs_are_copied_and_methods_validated():
    grid = UREG.Quantity([0.0, 100.0], "degC")
    v = np.array([1, 2])
    m = material(osl.table("k", grid, v))
    v[0] = 100
    grid[0] = UREG.Quantity(12, "degC")
    assert m.k(273.15) == 1
    with pytest.raises(osl.NoEstimateError):
        m.k(300)
    with pytest.raises(ValueError):
        material(osl.table("nu", [100, 300], [0.3, 0.5]))
    with pytest.raises(ValueError):
        material(osl.table("E", [100, 300], [1, 2], "GPa"), porosity=10)
    with pytest.raises(ValueError):
        material(osl.table("k", [100, 300], [1, 2]), steps=[osl.Step("age", 400, -1)])
    with pytest.raises(ValueError):
        material(osl.table("contact_conductance", [100], [5]))
    with pytest.raises(ValueError):
        material(osl.table("k", [100], [5]), url="file:///tmp/local.csv")
    with pytest.raises(ValueError):
        material(
            osl.table("k", [100, 300], [5, 10], method="linear"),
            osl.table("k", [200], [6]),
        )
    for bad in ([0, 300], [100, 100], [200, 100], [100, np.nan], [100, True]):
        with pytest.raises(ValueError):
            osl.table("k", bad, [5, 10])
    for kwargs in (
        {"uncertainty": [1, 2]},
        {"n": False},
        {"units": "m/s"},
        {"method": "cubic"},
    ):
        with pytest.raises(ValueError):
            osl.table("k", [100, 200], [5, 10], **kwargs)
    with pytest.raises(ValueError):
        osl.table("sigma_y", [100, 200], [5, 10], method="linear")


def test_explicit_composite_requires_opt_in_and_preserves_evidence():
    component = sample()
    components = {"k": component, "E": "ref:al-6061-t6"}
    m = osl.composite(
        "sensitivity", components, assumptions=["Deliberate independent input test"]
    )
    assert m.identity.kind == "composite"
    assert not osl.conditions(m.id)
    assert m.estimate("k", 150).component_id == component.id
    assert (
        m.estimate("k", 150).component_hash == component.estimate("k", 150).dataset_hash
    )
    assert m.estimate("E", 150).component_id == "ref:al-6061-t6"
    assert m.estimate("E", 150).material_ids == ("al-6061-t6",)
    with pytest.warns(osl.EstimateWarning, match="composite"):
        assert m.k(200) == component.k(200)
    with pytest.raises(osl.NoEstimateError):
        m.k(250)
    with pytest.raises(osl.NoEstimateError):
        m.k(250, source=osl.get("ref:al-6061-t6").datasets[0].source.identifier)
    blocked = m.check_coverage((110, 150), ["k", "E"])
    assert not blocked["supported"]
    assert blocked["properties"]["E"]["reasons"] == ["composite_excluded"]
    result = m.check_coverage((110, 150), ["k", "E"], allow_proxies=True)
    assert (
        result["supported"]
        and not result["condition_compatible"]
        and not result["property_compatible"]
    )
    assert result["experimental_composite"]
    assert osl.restore(json.loads(json.dumps(m.snapshot()))) == m
    with pytest.raises(ValueError):
        osl.composite("extra", components, assumptions=())
    with pytest.raises(TypeError):
        osl.composite("extra", {"k": m}, assumptions="test")
    with pytest.raises(ValueError):
        osl.composite("extra", {"nu": component}, assumptions="test")


def test_snapshot_integrity_even_with_recomputed_checksum():
    m = sample()
    with pytest.raises(osl.DataIntegrityError):
        replace(m, identity=replace(m.identity, orientation="X"))
    with pytest.raises(osl.DataIntegrityError):
        replace(osl.get("ref:ss316"), _definition=m._definition)
    doc = m.snapshot()
    doc["definition"]["tables"][0]["values"][0] = 1.5
    doc.pop("sha256")
    doc["sha256"] = digest(doc)
    with pytest.raises(osl.DataIntegrityError):
        osl.restore(doc)


def test_mean_expansion_can_be_measured_below_a_reference_without_crossing_it():
    measured = osl.table(
        "alpha_mean",
        [120.0, 210.0],
        [13.0, 15.0],
        "ppm/K",
        method="linear",
        reference_K=293.15,
    )
    cooling = osl.custom(
        "cooling", measured, process="test", condition="test", source="unit test"
    )
    assert cooling.alpha_mean(165.0) == pytest.approx(14e-6)
    assert cooling.estimate("alpha_mean", 120.0).reference_K == 293.15
    for xs in ([293.15, 310.0], [240.0, 293.15], [240.0, 301.0]):
        with pytest.raises(ValueError, match="Invalid mean expansion"):
            osl.table(
                "alpha_mean",
                xs,
                [13.0, 15.0],
                "ppm/K",
                method="linear",
                reference_K=293.15,
            )
