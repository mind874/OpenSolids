"""Absolute scales must preserve exact table, branch and interval membership."""

import math
import pickle
from dataclasses import replace
from decimal import localcontext
from fractions import Fraction

import numpy as np
import pint
import pytest

import opensolids as osl
from opensolids.material import Material
from opensolids.models import (
    BranchCondition,
    DiscreteModel,
    PiecewiseBranch,
    PiecewiseModel,
)
from opensolids.providers.base import WithdrawnError
from opensolids.registry import bundled_registry
from opensolids.units import UREG


def coordinates(value, unit="K"):
    """Use rational arithmetic independent of the runtime conversion and Pint."""
    source = Fraction(str(value))
    zero = Fraction("273.15")
    kelvin = {
        "K": source,
        "degC": source + zero,
        "degF": (source - 32) * 5 / 9 + zero,
    }[unit]
    return {
        "K": float(kelvin),
        "degC": float(kelvin - zero),
        "degF": float((kelvin - zero) * 9 / 5 + 32),
        "degR": float(kelvin * 9 / 5),
        "mK": float(kelvin * 1000),
    }


def curves():
    for hit in osl.search():
        material = osl.material(hit.id)
        for key in material.available_properties():
            yield material, key, material.curve(key)


def test_every_released_discrete_point_round_trips_in_five_scales():
    count = 0
    for material, key, curve in curves():
        if curve.temperatures is None:
            continue
        rows = curve.metadata["evidence"]
        readings = [
            coordinates(row["temperature"], row["temperature_unit"]) for row in rows
        ]
        assert tuple(axis["K"] for axis in readings) == curve.temperatures
        repeated = (*rows, *reversed(rows))
        expected = np.array([r["value_SI"] for r in repeated]).reshape(2, -1)
        knots = np.array([r["T_K"] for r in repeated]).reshape(2, -1)
        for unit in readings[0]:
            scale = [r[unit] for r in readings]
            raw = np.array([scale, scale[::-1]])
            query = UREG.Quantity(raw, unit)
            assert curve.supports(query)
            np.testing.assert_array_equal(curve(query), expected)
            np.testing.assert_array_equal(curve.model.evaluate(query), expected)
            trace = material.evaluate(key, query, purpose="reference")
            np.testing.assert_array_equal(trace.value, expected)
            np.testing.assert_array_equal(trace.temperature_K, knots)
            assert trace.row_ids == tuple(r["row_id"] for r in repeated)
            assert trace.provenance["temperature_input_unit"] == str(query.units)
            np.testing.assert_array_equal(
                trace.provenance["temperature_input_magnitude"], raw
            )
            for direction in (-math.inf, math.inf):
                # No epsilon tolerance, including in °C when raw ± 1 ULP can
                # give the same float64 K after adding the absolute offset.
                neighbors = np.nextafter(raw, direction)
                for x in neighbors[0]:
                    assert not curve.supports(UREG.Quantity(x, unit))
                mixed = UREG.Quantity(np.stack((raw[0], neighbors[0])), unit)
                with pytest.raises(ValueError):
                    curve.model.evaluate(mixed)
                for policy in ("raise", "clamp", "extrapolate"):
                    with pytest.raises(ValueError):
                        curve(mixed, policy=policy)
        count += len(rows)
    assert count >= 460


@pytest.mark.parametrize(
    "family,key,x,unit,n",
    [
        ("CuCrZr", "k", 77.0, "degF", 5),
        ("GRCop-42", "E", -150.0, "degC", 2),
        ("Al6061-T6", "sigma_y", coordinates(300, "degF")["degC"], "degC", 4),
    ],
)
def test_search_and_coverage_check_the_original_request(family, key, x, unit, n):
    for raw, expected in (
        (x, n),
        (math.nextafter(x, math.inf), 0),
        (math.nextafter(x, -math.inf), 0),
    ):
        q = UREG.Quantity(raw, unit)
        hits = osl.search(family, required_properties=key, temperature=q)
        detail = osl.coverage(family, property_key=key, temperature=q)["properties"][
            key
        ]
        assert len(hits) == expected
        assert set(detail["reference_ids"]) == {hit.id for hit in hits}


def test_search_arrays_and_observation_coordinates():
    def matches(x):
        q = UREG.Quantity([[x, 212.0]], "degF")
        return [
            hit.id
            for hit in osl.search("CuCrZr", required_properties="k", temperature=q)
        ]

    assert matches(77.0) == ["cucrzr-lpbf-bhandari"]
    assert not matches(math.nextafter(77.0, -math.inf))
    db = osl.observations.reports()
    ids = {r.row_id for r in db.find(temperature=UREG.Quantity(400, "degF"))}
    assert ids
    for unit, x in coordinates(400, "degF").items():
        if unit == "K":
            # Report rows carry their own ledger K rounded to 12 decimal places.
            continue
        rows = db.find(temperature=UREG.Quantity(x, unit))
        assert {r.row_id for r in rows} == ids
        for direction in (-math.inf, math.inf):
            near = UREG.Quantity(math.nextafter(x, direction), unit)
            assert not db.find(temperature=near)


def test_scaled_interval_endpoints_reject_the_next_float_outside():
    count = 0
    for material, key, curve in curves():
        if curve.temperatures is not None:
            continue
        for endpoint, direction in (
            (curve.valid_T_min, -math.inf),
            (curve.valid_T_max, math.inf),
        ):
            native = curve(endpoint)
            for unit, x in coordinates(endpoint).items():
                q = UREG.Quantity(x, unit)
                assert curve.supports(q) and curve(q) == native
                outside = UREG.Quantity(math.nextafter(x, direction), unit)
                assert not curve.supports(outside)
                with pytest.raises(ValueError):
                    curve.model.evaluate(outside)
                with pytest.raises(ValueError):
                    curve(outside)
                trace = material.evaluate(
                    key, outside, policy="clamp", purpose="reference"
                )
                assert trace.clamped and trace.value == native
                assert trace.evaluated_temperature_K == endpoint
        count += 1
    assert count >= 21


@pytest.mark.parametrize(
    "material,key,k",
    [
        ("ss304", "E", 57),
        ("ss316", "cp", 50),
        ("ss316", "E", 50),
        ("ss304", "eps_th", 23),
        ("ss316", "eps_th", 23),
        ("al-6061-t6", "eps_th", 18),
        ("in718-nist", "eps_th", 20),
    ],
)
def test_piecewise_joins_keep_the_original_side(material, key, k):
    curve = osl.material(material).curve(key)
    for unit, x in coordinates(k).items():
        assert curve(UREG.Quantity(x, unit)) == curve(k)
        for direction in (-math.inf, math.inf):
            neighbor = UREG.Quantity(math.nextafter(x, direction), unit)
            assert curve(neighbor) == pytest.approx(
                curve(math.nextafter(k, direction)), rel=1e-10, abs=1e-15
            )


def test_indistinguishable_offset_knots_do_not_select_an_arbitrary_row():
    grid = np.array([4.0, math.nextafter(4.0, 5.0)])
    model = DiscreteModel(grid, [1.0, 2.0])
    np.testing.assert_array_equal(model.evaluate(grid), [1.0, 2.0])
    with pytest.raises(ValueError, match="unique"):
        model.evaluate(UREG.Quantity(-269.15, "degC"))


def test_application_decimal_context_does_not_change_exact_support():
    curve = osl.material("cucrzr-lpbf-bhandari").curve("k")
    with localcontext() as ctx:
        ctx.prec = 4
        assert curve(UREG.Quantity(77, "degF")) == curve(298.15)
        assert not curve.supports(UREG.Quantity(math.nextafter(77, -math.inf), "degF"))


def synthetic(**properties):
    return Material.from_record(
        {
            "id": "test",
            "name": "synthetic",
            "density_ref": 1.0,
            "properties": properties,
        },
        {},
    )


def equation(model, units, **kwargs):
    return {
        "model": model,
        "units": units,
        "valid_T_min": 285.0,
        "valid_T_max": 315.0,
        **kwargs,
    }


def polynomial(value):
    return {"type": "polynomial", "coefficients": [value]}


def test_derived_domains_respect_the_open_interval_at_the_join():
    join = 298.15
    pw = {
        "type": "piecewise",
        "branches": [
            {"condition": {"kind": "lt", "upper": join}, "model": polynomial(10)},
            {"condition": {"kind": "ge", "lower": join}, "model": polynomial(20)},
        ],
    }
    material = synthetic(
        k=equation(pw, "W/m/K"),
        cp=equation(polynomial(1), "J/kg/K"),
        alpha=equation(pw, "ppm/K"),
    )
    before = UREG.Quantity(math.nextafter(25.0, -math.inf), "degC")
    after = UREG.Quantity(math.nextafter(25.0, math.inf), "degC")
    assert material.diffusivity(before) == 10.0
    assert material.diffusivity(after) == 20.0
    assert material.diffusivity(UREG.Quantity(25.0, "degC")) == 20.0
    assert material.eps_th(before, T_ref=join) == pytest.approx(
        -math.ulp(join) * 1e-5, abs=0, rel=1e-14
    )
    assert material.eps_th(after, T_ref=join) == pytest.approx(
        math.ulp(join) * 2e-5, abs=0, rel=1e-14
    )


def test_extrapolation_and_strain_reference_are_independently_bounded():
    material = synthetic(
        k=equation(
            polynomial(10),
            "W/m/K",
            extrapolation_T_min=283.15,
            extrapolation_T_max=323.15,
        ),
        eps_th=equation(
            {
                "type": "discrete",
                "temperatures": [285.0, 315.0],
                "values": [-0.01, 0.01],
            },
            "1",
            reference_temperature=298.15,
        ),
    )
    for x, direction in ((10.0, -math.inf), (50.0, math.inf)):
        q = UREG.Quantity(x, "degC")
        outside = UREG.Quantity(math.nextafter(x, direction), "degC")
        assert material.k(q, policy="extrapolate") == 10.0
        with pytest.raises(ValueError):
            material.k(outside, policy="extrapolate")
    assert material.eps_th(315.0, T_ref=UREG.Quantity(25, "degC")) == 0.01
    with pytest.raises(ValueError, match="rebased"):
        material.eps_th(
            315.0, T_ref=UREG.Quantity(math.nextafter(25, math.inf), "degC")
        )


def test_unbound_model_preserves_source_coordinates_and_unit_aliases_after_pickle():
    k = coordinates(70, "degF")["K"]
    item = {
        "row_id": "a",
        "unit_SI": "Pa",
        "T_K": k,
        "value_SI": 1e6,
        "temperature": "70",
        "temperature_unit": "°F",
    }
    material = synthetic(
        E=equation(
            {"type": "discrete", "temperatures": [k], "values": [1e6]},
            "Pa",
            valid_T_min=k,
            valid_T_max=k,
            metadata={"evidence": [item]},
        )
    )
    model = material.curve("E").model
    for candidate in (model, pickle.loads(pickle.dumps(model))):
        assert candidate.evaluate(UREG.Quantity(70, "degF")) == 1e6
        with pytest.raises(ValueError):
            candidate.evaluate(UREG.Quantity(math.nextafter(70.0, -math.inf), "degF"))


@pytest.mark.parametrize(
    "unit,x",
    [("degRe", 20.0), ("uK", 298150000.0), ("nK", 298150000000.0), ("kK", 0.29815)],
)
def test_other_absolute_scales_do_not_admit_neighbors(unit, x):
    curve = osl.material("cucrzr-lpbf-bhandari").curve("k")
    if unit == "degRe" and UREG.Quantity(x, unit).to("kelvin").magnitude != 298.15:
        # Older Pint registries define Réaumur with the inverse slope.
        with pytest.raises(ValueError, match="Nonstandard"):
            curve(UREG.Quantity(x, unit))
        return
    assert curve(UREG.Quantity(x, unit)) == curve(298.15)
    for direction in (-math.inf, math.inf):
        assert not curve.supports(UREG.Quantity(math.nextafter(x, direction), unit))


def test_foreign_pint_registry_preserves_standard_aliases_and_output_dimensions():
    reg = pint.UnitRegistry()
    reg.define("@alias degree_Celsius = testC")
    reg.define("@alias kelvin = testK")
    curve = osl.material("cucrzr-lpbf-bhandari").curve("k")
    c = reg.Quantity(25.0, "testC")
    assert curve(c) == curve(reg.Quantity(298.15, "testK")) == curve(298.15)
    assert curve(reg.Quantity(77, "degF")) == curve(298.15)
    np.testing.assert_array_equal(
        curve(reg.Quantity([[77, 212]], "degF")), curve([[298.15, 373.15]])
    )
    assert curve(c, units="W/(cm*K)") == pytest.approx(curve(298.15) / 100)
    for bad in ("Pa", "W/m", "degC", reg.Unit("W/(m*K)")):
        with pytest.raises(ValueError):
            curve(c, units=bad)
    db = osl.observations.reports()
    assert db.find(temperature=reg.Quantity(400, "degF"))
    assert not db.find(
        temperature=reg.Quantity(math.nextafter(400.0, math.inf), "degF")
    )


def test_untrusted_absolute_axes_are_refused_in_every_temperature_path():
    reg = pint.UnitRegistry(None)
    for definition in (
        "kelvin = [temperature] = K",
        "degree_Celsius = 2 * kelvin; offset: 100 = degC",
        "degree_Fahrenheit = 5 * kelvin; offset: 200 = degF",
        "millikelvin = 2 * kelvin = mK",
        "singular = 0 * kelvin; offset: 298.15",
        "backwards = -1 * kelvin; offset: 273.15",
        "custom = kelvin; offset: 273.15",
    ):
        reg.define(definition)
    tests = [
        reg.Quantity(x, unit)
        for x, unit in [
            (25, "degC"),
            (77, "degF"),
            (298150, "mK"),
            (999, "singular"),
            (-25, "backwards"),
            (math.nextafter(25.0, math.inf), "custom"),
        ]
    ]
    tests.extend(
        UREG.Quantity(x, unit)
        for x, unit in [
            (298.15, "delta_degC"),
            (536.67, "delta_degF"),
            (25, "s"),
            (25, "m*K/m**2"),
            (math.nan, "degC"),
            (math.inf, "degF"),
            (np.array([True, False]), "K"),
            (np.array(["77"]), "degF"),
            (np.array([25 + 0j]), "degC"),
            (np.array([object()]), "degC"),
        ]
    )
    tests.append(UREG.Quantity(math.nextafter(-459.67, -math.inf), "degF"))
    curve = osl.material("cucrzr-lpbf-bhandari").curve("k")
    db = osl.observations.reports()
    for q in tests:
        with pytest.raises(ValueError):
            curve(q)
        with pytest.raises(ValueError):
            curve.model.evaluate(q)
        with pytest.raises(ValueError):
            curve.supports(q)
        with pytest.raises(ValueError):
            osl.search("CuCrZr", temperature=q, required_properties="k")
        with pytest.raises(ValueError):
            osl.coverage("CuCrZr", property_key="k", temperature=q)
        with pytest.raises(ValueError):
            db.find(temperature=q)
        with pytest.raises(ValueError):
            db.discover(reference_temperature=q)
        with pytest.raises(ValueError):
            osl.material("ss316").eps_th(120, T_ref=q)


def test_temperature_validation_checks_current_definitions_and_kelvin_root():
    reg = pint.UnitRegistry(on_redefinition="ignore")
    curve = osl.material("cucrzr-lpbf-bhandari").curve("k")
    q = reg.Quantity(25, "degC")
    assert curve(q) == curve(298.15)
    reg.define("degree_Celsius = 2 * kelvin; offset: 273.15 = degC")
    with pytest.raises(ValueError):
        curve(q)
    non_kelvin = pint.UnitRegistry(None)
    non_kelvin.define("arbitrary = [temperature]")
    non_kelvin.define("kelvin = 2 * arbitrary = K")
    with pytest.raises(ValueError):
        curve(non_kelvin.Quantity(298.15, "K"))
    bad_alias = pint.UnitRegistry(None)
    bad_alias.define("kelvin = [temperature]")
    bad_alias.define("custom = 2 * kelvin = K")
    assert curve(bad_alias.Quantity(298.15, "kelvin")) == curve(298.15)
    with pytest.raises(ValueError):
        curve(bad_alias.Quantity(298.15, "K"))


@pytest.mark.parametrize(
    "name,alias",
    [
        ("grade", "grade"),
        ("family", "family"),
        ("route", "process"),
        ("condition_id", "condition_id"),
        ("state", "heat_treatment"),
        ("orientation", "orientation"),
        ("form", "product_form"),
        ("surface", "surface"),
    ],
)
def test_derivation_preserves_flat_labels_and_rejects_cross_condition_inputs(
    name, alias
):
    k = equation(polynomial(5), "W/(m*K)", **{name: "A"})
    cp = equation(polynomial(1), "J/(kg*K)")
    for other in (cp, dict(cp, **{name: "B"}), dict(cp, metadata={alias: "B"})):
        material = synthetic(k=k, cp=other)
        assert material.curve("k").metadata[name] == "A"
        assert "diffusivity" not in material.available_properties()
    pair = synthetic(k=k, cp=dict(cp, metadata={alias: "A"}))
    assert pair.diffusivity(300) == 5
    assert pair.curve("diffusivity").metadata[name] == "A"
    common = Material.from_record(
        {
            "id": "test",
            "name": "test",
            "density_ref": 1,
            "metadata": {alias: "A"},
            "properties": {"k": k, "cp": cp},
        },
        {},
    )
    assert common.diffusivity(300) == 5


def test_nested_evidence_source_requires_attribution():
    row = {
        "row_id": "a",
        "T_K": 298.15,
        "value_SI": 1.0,
        "unit_SI": "Pa",
        "metadata": {"source_id": "missing"},
    }
    spec = equation(
        {"type": "discrete", "temperatures": [298.15], "values": [1.0]},
        "Pa",
        valid_T_min=298.15,
        valid_T_max=298.15,
        metadata={"evidence": [row]},
    )
    with pytest.raises(ValueError, match="direct source"):
        synthetic(E=spec)


def test_dataclass_replacement_does_not_detach_model_handles_or_indices():
    registry = bundled_registry()
    cid = "cucrzr-lpbf-bhandari"
    c = registry.material(cid).curve("k")
    live = c.model
    q = UREG.Quantity(77, "degF")
    query = UREG.Quantity([[212, 77], [77, 212]], "degF")
    near = UREG.Quantity(math.nextafter(77, -math.inf), "degF")
    handles = [live, replace(live), replace(c).model]
    for model in handles:
        assert model.evaluate(q) == c(298.15)
        np.testing.assert_array_equal(model.indices(query), [[1, 0], [0, 1]])
        with pytest.raises(ValueError):
            model.indices(near)
        with pytest.raises(TypeError, match="guard"):
            pickle.dumps(model)
    registry.withdraw(cid, reason="test withdrawal")
    for model in handles:
        for t in (q, near):
            with pytest.raises(WithdrawnError):
                model.indices(t)
            with pytest.raises(WithdrawnError):
                model.evaluate(t)
    # Defining a fresh mathematical kernel from independent inputs is allowed.
    assert DiscreteModel([298.15], [2.0]).evaluate(q) == 2


def test_replacing_live_continuous_handles_keeps_their_interval_and_guard():
    registry = bundled_registry()
    curve = registry.material("ss316").curve("cp")
    with pytest.raises(ValueError, match="guard"):
        PiecewiseModel((PiecewiseBranch(BranchCondition("default"), curve.model),))
    handles = [
        replace(curve.model),
        replace(curve).model,
        replace(curve.model.branches[0].model),
    ]
    assert all(model.evaluate(40) == curve(40) for model in handles)
    with pytest.raises(ValueError):
        handles[-1].evaluate(50)
    for model in handles:
        with pytest.raises(ValueError):
            model.evaluate(301)
    registry.withdraw("ss316", reason="test withdrawal")
    for model in handles:
        with pytest.raises(WithdrawnError):
            model.evaluate(40)


def test_tabular_and_derived_replacements_remain_guarded():
    def check():
        if revoked:
            raise WithdrawnError("test withdrawal")

    revoked = False
    spec = {"type": "tabular", "T": [280, 320], "y": [1, 2]}
    material = Material.from_record(
        {
            "id": "test",
            "name": "test",
            "density_ref": 1,
            "properties": {
                "k": equation(spec, "W/(m*K)"),
                "cp": equation(polynomial(1), "J/(kg*K)"),
            },
        },
        {},
        guard=check,
    )
    kernels = [replace(material.curve(key).model) for key in ("k", "diffusivity")]
    for model in kernels:
        assert model.evaluate(300) == 1.5
        with pytest.raises(ValueError):
            model.evaluate(282)
    revoked = True
    for model in kernels:
        with pytest.raises(WithdrawnError):
            model.evaluate(300)
