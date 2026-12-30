"""Reject misleading records at the numerical API boundary, before evaluation."""

from dataclasses import replace

import pytest

from opensolids.curve import curve_from_record
from opensolids.material import Material
from opensolids.validation import (
    source_from_record,
    validate_curve_record,
    validate_material_record,
)


@pytest.fixture
def modulus():
    return {
        "units": "GPa",
        "valid_T_min": 300,
        "valid_T_max": 400,
        "model": {"type": "discrete", "temperatures": [300, 400], "values": [185, 180]},
        "metadata": {
            "evidence": [
                {"row_id": "cold", "T_K": 300, "unit_SI": "Pa", "value_SI": 185e9},
                {"row_id": "hot", "T_K": 400, "unit_SI": "Pa", "value_SI": 180e9},
            ]
        },
    }


def specimen(**properties):
    return {
        "id": "coupon",
        "name": "Coupon",
        "aliases": [],
        "sources": [],
        "properties": properties,
    }


@pytest.mark.parametrize(
    "change, reason",
    [
        ({"row_id": "cold"}, "distinct"),
        ({"evidence": [{"held": True}]}, "Nested point evidence"),
        ({"metadata": {"evidence": [{"held": True}]}}, "Nested point evidence"),
        ({"temperature": "4_00", "temperature_unit": "K"}, "reported temperature"),
        (
            {"temperature": "400.0000000000000001", "temperature_unit": "K"},
            "reported temperature",
        ),
        ({"row_id": " "}, "nonempty"),
        ({"unit_SI": "GPa"}, "unit mismatch"),
        ({"value_SI": 180}, "value mismatch"),
        ({"temperature": "400"}, "temperature unit"),
        ({"temperature": "400 K", "temperature_unit": "K"}, "reported temperature"),
    ],
)
def test_discrete_evidence_must_agree_row_by_row(modulus, change, reason):
    modulus["metadata"]["evidence"][1].update(change)
    with pytest.raises(ValueError, match=reason):
        curve_from_record("E", modulus, {})


@pytest.mark.parametrize("scope", ["curve", "material", "material_metadata"])
def test_misplaced_evidence_cannot_hide_a_hold(modulus, scope):
    record = specimen(E=modulus)
    rows = modulus["metadata"]["evidence"]
    material = Material.from_record(record, {})
    assert material.evaluate("E", 400, purpose="reference").row_ids == ("hot",)
    rows[1]["held"] = True
    targets = {
        "curve": modulus,
        "material": record,
        "material_metadata": record.setdefault("metadata", {}),
    }
    targets[scope]["evidence"] = modulus["metadata"].pop("evidence")
    with pytest.raises(ValueError, match="evidence"):
        validate_material_record(record)
    with pytest.raises(ValueError, match="evidence"):
        Material.from_record(record, {})


def test_standalone_validation_cannot_ignore_null_or_inapplicable_evidence(modulus):
    curve = curve_from_record("E", modulus, {})
    null = {"evidence": None}
    with pytest.raises(ValueError, match="evidence"):
        validate_curve_record(dict(modulus, metadata=null), property_key="E")
    with pytest.raises(ValueError, match="evidence"):
        replace(curve, metadata=null)
    fit = dict(modulus, model={"type": "polynomial", "coefficients": [185]})
    with pytest.raises(ValueError, match="evidence"):
        validate_curve_record(fit, property_key="E")
    compiled = curve_from_record("E", dict(fit, metadata={}), {})
    with pytest.raises(ValueError, match="evidence"):
        replace(compiled, metadata=modulus["metadata"])


def test_discrete_evidence_cannot_be_partially_supplied(modulus):
    modulus["metadata"]["evidence"].pop()
    with pytest.raises(ValueError, match="one evidence row"):
        curve_from_record("E", modulus, {})


def test_material_metadata_cannot_be_silently_misplaced(modulus):
    record = specimen(E=modulus)
    with pytest.raises(ValueError, match="route"):
        Material.from_record(dict(record, route="LPBF"), {})
    with pytest.raises(ValueError, match="dependencies"):
        Material.from_record(dict(record, dependencies=["report"]), {})


def test_source_list_and_ancestors_must_resolve(modulus):
    record = specimen(E=modulus)
    modulus["source_id"] = "test"
    with pytest.raises(ValueError, match="Unknown curve source"):
        curve_from_record("E", modulus, {})
    record["sources"] = ["test"]
    with pytest.raises(ValueError, match="unavailable sources"):
        Material.from_record(record, {})
    record["sources"] = ["other"]
    with pytest.raises(ValueError, match="declared source"):
        Material.from_record(record, {})
    source = source_from_record(
        {
            "source_id": "test",
            "title": "Coupon",
            "publisher": "Lab",
            "url_or_citation_id": "T1",
            "retrieved_at": "2026-01-01",
        }
    )
    modulus["metadata"]["dependencies"] = ["calibration"]
    with pytest.raises(ValueError, match="dependency"):
        curve_from_record("E", modulus, {"test": source})


def test_discrete_data_cannot_become_continuous_support(modulus):
    with pytest.raises(ValueError, match="Cannot extrapolate"):
        curve_from_record(
            "E", dict(modulus, extrapolation_T_min=290, extrapolation_T_max=410), {}
        )
    branch = {"condition": {"kind": "default"}, "model": modulus["model"]}
    piece = dict(
        modulus, model={"type": "piecewise", "branches": [branch]}, metadata={}
    )
    with pytest.raises(ValueError, match="Discrete observations"):
        curve_from_record("E", piece, {})


def test_replacing_a_grid_cannot_reassign_temperatures(modulus):
    for row in modulus["metadata"]["evidence"]:
        row.update(temperature=row["T_K"], temperature_unit="K")
    grid = curve_from_record("E", modulus, {}).model
    with pytest.raises(ValueError, match="recorded coordinates"):
        replace(grid, temperatures=[301, 400])
    with pytest.raises(ValueError, match="original coordinate"):
        replace(grid, temperatures=[300, 350, 400], values=[185, 182, 180])


def test_curve_copies_must_respect_the_approved_interval(modulus):
    spec = dict(
        modulus,
        model={"type": "tabular", "T": [290, 410], "y": [190, 180]},
        metadata={},
    )
    curve = curve_from_record("E", spec, {}, guard=lambda: None)
    # Although the table extends past 400 K, only the narrower range was approved.
    with pytest.raises(ValueError, match="approved domain"):
        replace(curve, valid_T_max=410)
    with pytest.raises(ValueError, match="grid does not cover"):
        replace(curve.model, T=[310, 410])


def test_thermal_strain_requires_an_anchor_and_positive_final_length():
    strain = {
        "units": "percent",
        "valid_T_min": 300,
        "valid_T_max": 400,
        "model": {"type": "tabular", "T": [300, 400], "y": [0, -100]},
    }
    with pytest.raises(ValueError, match="reference temperature"):
        curve_from_record("eps_th", strain, {})
    with pytest.raises(ValueError, match="Invalid eps_th"):
        curve_from_record("eps_th", dict(strain, reference_temperature=300), {})


def test_derived_diffusivity_retains_constant_density_and_common_domain():
    thermal = {
        "valid_T_min": 300,
        "valid_T_max": 400,
        "model": {"type": "polynomial", "coefficients": [20]},
    }
    record = specimen(
        k=dict(thermal, units="W/m/K"),
        cp=dict(thermal, units="J/kg/K", valid_T_max=380),
    )
    material = Material.from_record(dict(record, density_ref=8000), {})
    curve = material.curve("diffusivity")
    assert curve.valid_T_max == 380
    result = material.evaluate("diffusivity", 300, purpose="reference")
    assert result.provenance["operands"]["density_ref"] == {
        "value": 8000,
        "units": "kg/m^3",
        "basis": "constant",
    }
    with pytest.raises(ValueError, match="cannot be extrapolated"):
        replace(curve, extrapolation_T_min=290, extrapolation_T_max=410)


@pytest.mark.parametrize(
    "flag",
    [{"held": True}, {"safe_for_numeric_extraction": False}, {"status": "withdrawn"}],
)
def test_standalone_validators_reject_inactive_records(modulus, flag):
    with pytest.raises(ValueError, match="inactive curve"):
        validate_curve_record(dict(modulus, **flag), property_key="E")
    with pytest.raises(ValueError, match="inactive material"):
        validate_material_record(dict(specimen(E=modulus), **flag))


@pytest.mark.parametrize(
    "omit", [("value", "unit"), ("value",), ("unit",), ("uncertainty_SI",)]
)
def test_partial_original_uncertainty_is_never_reported_alongside_si(modulus, omit):
    row = modulus["metadata"]["evidence"][0]
    row.update(value="185", unit="GPa", uncertainty="-53", uncertainty_SI=5e8)
    for field in omit:
        del row[field]
    with pytest.raises(ValueError, match="reported uncertainty"):
        validate_curve_record(modulus, property_key="E")
    with pytest.raises(ValueError, match="reported uncertainty"):
        Material.from_record(specimen(E=modulus), {})
