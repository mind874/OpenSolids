import copy
import json
import pickle
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction

import numpy as np
import pint
import pytest
from scipy.interpolate import PchipInterpolator

from opensolids.curve import curve_from_record, validate_curve_spec
from opensolids.material import Material
from opensolids.models import DiscreteModel, LogPolynomialModel, TabularModel
from opensolids.policies import apply_temperature_policy
from opensolids.types import SourceRef
from opensolids.units import UREG, as_array_with_scalar_flag, convert_values


def equation(coefficients, units="W/m/K", lo=200, hi=500, **changes):
    return {
        "units": units,
        "valid_T_min": lo,
        "valid_T_max": hi,
        "model": {"type": "polynomial", "coefficients": coefficients},
    } | changes


def make_material(properties, **options):
    return Material.from_record(
        {"id": "synthetic", "name": "test", "properties": properties, **options}, {}
    )


def fixture_properties():
    return {
        "k": equation([100]),
        "cp": equation([0.5], "kJ/kg/K"),
        "rho": equation([8], "g/cm^3"),
        "alpha": equation([10], "ppm/K"),
    }


def source(sid, **metadata):
    return SourceRef(
        sid,
        "title",
        "publisher",
        None,
        "doi",
        "license",
        "date",
        "p3",
        "manual",
        metadata,
    )


@pytest.mark.parametrize(
    "bad",
    [
        True,
        np.bool_(False),
        [1, True],
        [[300], [False]],
        "25",
        None,
        np.nan,
        np.inf,
        -np.inf,
        -0.01,
        np.timedelta64(25, "D"),
        np.array([300], dtype=object),
        np.ma.array([300], mask=[False]),
        np.array([300 + 1j]),
        [[], [100]],
        [UREG.Quantity(25, "K")],
        UREG.Quantity(25, "delta_degC"),
        UREG.Quantity(25, "delta_degF"),
        UREG.Quantity(25, "second"),
        UREG.Quantity(-274, "degC"),
        UREG.Quantity(2, "K*percent"),
    ],
)
def test_invalid_temperatures_cannot_be_clamped(bad):
    with pytest.raises(ValueError):
        make_material({"k": equation([1])}).k(bad, policy="clamp")


def test_kelvin_pint_and_shape_roundtrip():
    m = make_material({"k": equation([0, 1])})
    foreign = pint.UnitRegistry()
    assert m.k(foreign.Quantity(25, "degC")) == pytest.approx(298.15)
    assert m.k(UREG.Quantity(32, "degF")) == pytest.approx(273.15)
    assert m.k(UREG.Quantity(300000, "mK")) == pytest.approx(300)
    inputs = np.arange(24, dtype=np.float32).reshape(4, 6)[::2, ::-2]
    got = m.k(foreign.Quantity(inputs, "degC"))
    np.testing.assert_array_equal(got, inputs.astype(float) + 273.15)
    assert got.dtype == np.float64
    assert m.k(np.empty((3, 0, 2))).shape == (3, 0, 2)
    assert isinstance(m.k(np.array(300.0)), float)
    assert m.k([300]).shape == (1,)
    assert as_array_with_scalar_flag(0)[1]


@pytest.mark.parametrize("bad", ["s", "123 * Pa", "", "1 *", "bleh", True, {}, 3])
def test_invalid_units_always_rejected(bad):
    with pytest.raises(ValueError):
        make_material({"E": equation([42], "GPa")}).E([], units=bad)


def test_property_units_and_negative_values():
    assert convert_values(-0.1, "1", "percent") == -10
    assert make_material({"E": equation([42], "GPa")}).E(
        300, units="MPa"
    ) == pytest.approx(42000)
    with pytest.raises(ValueError):
        make_material({"k": equation([1], "m")})
    with pytest.raises(ValueError):
        make_material({"eps_th": equation([1], "dB", reference_temperature=300)})


def test_strict_bounds_and_controlled_extension():
    m = make_material(
        {"k": equation([0, 1], extrapolation_T_min=180, extrapolation_T_max=510)}
    )
    assert m.k(200, policy="raise") == 200
    assert m.k(500) == 500
    for outside in (np.nextafter(200.0, -np.inf), np.nextafter(500.0, np.inf)):
        with pytest.raises(ValueError):
            m.k(outside)
    with pytest.raises(ValueError):
        m.k(300, policy="unknown")
    with pytest.raises(ValueError):
        m.k(511, policy="extrapolate")
    result = m.evaluate("k", [180, 200, 510], policy="extrapolate", purpose="reference")
    np.testing.assert_array_equal(result.value, [180, 200, 510])
    assert result.extrapolated.tolist() == [True, False, True]
    assert not result.clamped.any()
    with pytest.raises(ValueError):
        make_material({"k": equation([1])}).k(150, policy="extrapolate")
    assert apply_temperature_policy(np.array([300.0]), 200, 400, "raise").item() == 300


@pytest.mark.parametrize("policy", [None, "raise", "clamp", "extrapolate"])
def test_singleton_and_exact_discrete_support(policy):
    single = make_material({"k": equation([42], lo=300, hi=300)})
    assert single.k(300, policy=policy) == 42
    with pytest.raises(ValueError):
        single.k([300, np.nextafter(300.0, 301.0)], policy=policy)
    props = fixture_properties()
    props["cp"]["model"] = {
        "type": "discrete",
        "temperatures": [200, 500],
        "values": [1, 2],
    }
    m = make_material(props)
    assert m.curve("cp").temperatures == (200.0, 500.0)
    assert "diffusivity" not in m.available_properties()
    np.testing.assert_array_equal(m.cp([[500, 200]], policy=policy), [[2, 1]])
    with pytest.raises(ValueError, match="exact"):
        m.cp([np.nextafter(200.0, 500.0), 200], policy=policy)


def test_mixed_units_and_dependency_preflight():
    props = fixture_properties()
    props["cp"].update(valid_T_max=390)
    props["k"].update(valid_T_min=250)
    m = make_material(props)
    d = m.curve("diffusivity")
    assert d.valid_T_min == 250 and d.valid_T_max == 390
    assert d.dependencies == ("k", "cp", "rho")
    assert d(300) == pytest.approx(2.5e-5)
    assert m.diffusivity(300, units="mm^2/s") == pytest.approx(25)
    bad = [[300, 222], [400, 600]]
    with pytest.raises(ValueError) as error:
        m.diffusivity(bad)
    for marker in ("(0, 1)=222", "(1, 0)=400", "(1, 1)=600", "k", "cp", "rho"):
        assert marker in str(error.value)
    result = m.evaluate("diffusivity", bad, purpose="reference", policy="clamp")
    assert result.clamped.tolist() == [[False, True], [True, True]]
    assert result.evaluated_temperature_K.tolist() == [[300, 250], [390, 390]]
    assert result.temperature_K.tolist() == bad
    assert result.provenance["operands"]["cp"]["scale_to_SI"] == 1000


def test_common_clamp_uses_one_temperature_and_disjoint_ranges_are_absent():
    props = {"k": equation([0, 1]), "cp": equation([0, 1], "J/kg/K", lo=300, hi=400)}
    m = make_material(props, density_ref=1000)
    assert m.diffusivity(490, policy="clamp") == pytest.approx(0.001)
    assert m.curve("diffusivity").dependencies[-1] == "density_ref"
    assert "rho" not in m.available_properties()
    props["cp"].update(valid_T_min=510, valid_T_max=550)
    with pytest.raises(KeyError):
        make_material(props, density_ref=1000).curve("diffusivity")
    props["cp"].update(valid_T_min=300, valid_T_max=400, metadata={"condition_id": "B"})
    assert (
        "diffusivity"
        not in make_material(props, density_ref=1000).available_properties()
    )


@pytest.mark.parametrize("density", [-1, 0, True, "8000", np.nan, np.inf])
def test_invalid_constant_density(density):
    with pytest.raises(ValueError):
        make_material(fixture_properties(), density_ref=density)


def test_direct_strain_preserves_fit_and_rebases_exactly():
    m = make_material(
        {"eps_th": equation([-29, 0.1], "percent", reference_temperature=293.0)}
    )
    assert m.eps_th(293.0) == pytest.approx(0.3)
    assert m.eps_th(293.0, T_ref=293.0) == pytest.approx(0.3)
    assert m.eps_th(400.0, T_ref=300.0, units="1") == pytest.approx(0.1 / 1.01)
    assert m.eps_th(300.0, T_ref=300.0) == 0
    with pytest.raises(ValueError):
        m.eps_th(400.0, T_ref=600.0, policy="clamp")
    with pytest.raises(ValueError):
        m.eps_th(400.0, T_ref=[300.0])
    with pytest.raises(ValueError):
        m.evaluate("eps_th", 400, T_ref=UREG.Quantity(1, "second"), purpose="reference")


def test_thermal_integral_references_clamp_empty_and_shape():
    m = make_material(fixture_properties())
    assert m.eps_th(400, T_ref=300) == pytest.approx(0.001)
    assert m.eps_th(
        400, T_ref=UREG.Quantity(26.85, "degC"), units="ppm"
    ) == pytest.approx(1000)
    temperatures = [[300, 350], [500, 150]]
    result = m.curve("eps_th")(temperatures, policy="clamp", T_ref=300)
    np.testing.assert_allclose(result, [[0, 0.0005], [0.002, -0.001]])
    assert m.eps_th(np.empty((0, 2))).shape == (0, 2)
    with pytest.raises(ValueError):
        m.eps_th(300, T_ref=199, policy="clamp")
    with pytest.raises(ValueError):
        m.evaluate("alpha", 300, T_ref=300, purpose="reference")
    m = make_material({"alpha": equation([10], "ppm/K", reference_temperature=200)})
    assert m.eps_th(400, T_ref=300) == pytest.approx(0.001 / 1.001)
    m = make_material(
        {"alpha": equation([10], "ppm/K", metadata={"alpha_definition": "mean"})}
    )
    assert "eps_th" not in m.available_properties()


@pytest.mark.parametrize("interpolation", ["linear", "pchip"])
def test_tabular_knots_and_both_integral_directions(interpolation):
    x = [200, 222, 259, 360, 500]
    y = [2, 5, 0, -2, 8]
    spec = equation(
        [],
        "ppm/K",
        model={"type": "tabular", "interpolation": interpolation, "T": x, "y": y},
    )
    m = make_material({"alpha": spec})
    arr = np.arange(200.0, 501.0, 25.0)
    if interpolation == "linear":
        expected = np.interp(arr, x, y)

        def integral(t):
            grid = np.unique([t, *[v for v in x if min(t, 300) < v < max(t, 300)], 300])
            vals = np.interp(grid, x, y)
            return np.sign(t - 300) * np.sum(np.diff(grid) * (vals[1:] + vals[:-1]) / 2)
    else:
        reference = PchipInterpolator(x, y)
        expected = reference(arr)
        integral = lambda t: reference.integrate(300, t)
    np.testing.assert_array_equal(m.alpha(x), y)
    np.testing.assert_allclose(m.alpha(arr), expected, atol=1e-14)
    np.testing.assert_allclose(
        m.eps_th(arr, T_ref=300, units="ppm"), [integral(t) for t in arr], atol=1e-12
    )


def branch(kind, coefficients, **bounds):
    return {
        "condition": dict(kind=kind, **bounds),
        "model": {"type": "polynomial", "coefficients": coefficients},
    }


def test_piecewise_exact_owner_default_and_thermal_integration():
    spec = equation(
        [],
        "ppm/K",
        model={
            "type": "piecewise",
            "branches": [
                branch("lt", [10], upper=300),
                branch("ge", [20], lower=300),
            ],
        },
    )
    m = make_material({"alpha": spec})
    np.testing.assert_array_equal(
        m.alpha([np.nextafter(300.0, 0.0), 300.0, np.nextafter(300.0, 500.0)]),
        [10, 20, 20],
    )
    assert m.eps_th(400, T_ref=200) == pytest.approx(0.003)
    spec["model"]["branches"][1] = branch("default", [20])
    assert make_material({"alpha": spec}).alpha(300) == 20


@pytest.mark.parametrize(
    "branches",
    [
        [],
        [branch("lt", [1], upper=300), branch("gt", [2], lower=300)],
        [branch("le", [1], upper=300), branch("ge", [2], lower=300)],
        [branch("lt", [1], upper=300), branch("ge", [2], lower=310)],
        [branch("lt", [1], upper=100), branch("default", [2])],
        [branch("lt", [1])],
        [branch("default", [1]), branch("default", [1])],
        [branch("default", [1], lower=300)],
    ],
)
def test_invalid_branches(branches):
    with pytest.raises(ValueError):
        validate_curve_spec(
            equation([], model={"type": "piecewise", "branches": branches}), "k"
        )


@pytest.mark.parametrize(
    "change",
    [
        {"valid_T_min": np.nan},
        {"valid_T_max": -10},
        {"valid_T_min": True},
        {"valid_T_min": 600},
        {"recommended_T_min": 100, "recommended_T_max": 500},
        {"recommended_T_min": 300},
        {"extrapolation_T_max": 520},
        {"model": {}},
        {"model": {"type": "unsupported"}},
        {"model": {"type": "polynomial", "coefficients": [True]}},
        {"model": {"type": "polynomial", "coefficients": [1, np.nan]}},
        {"model": {"type": "polynomial", "coefficients": []}},
        {"model": {"type": "polynomial", "coefficients": [89999.0, -600.0, 1.0]}},
        {"model": {"type": "log_polynomial", "coefficients": [999.0]}},
        {"model": {"type": "log_polynomial", "coefficients": [1.0]}, "valid_T_min": 0},
        {"model": {"type": "tabular", "T": [210, 500], "y": [1, 2]}},
        {"model": {"type": "discrete", "temperatures": [200, 500], "values": [1, -2]}},
        {"model": {"type": "discrete", "temperatures": [200, 300], "values": [1, 2]}},
        {
            "model": {
                "type": "tabular",
                "T": [200, 500],
                "y": [1, 2],
                "interpolation": "cubic",
            }
        },
        {
            "model": {
                "type": "tabular",
                "T": [200, 500],
                "y": [1, 2],
                "interpolatoin": "linear",
            }
        },
    ],
)
def test_invalid_records(change):
    with pytest.raises(ValueError):
        validate_curve_spec(equation([1]) | change, "k")


def test_log_domain_and_models():
    for constructor in (TabularModel, DiscreteModel):
        with pytest.raises(ValueError):
            constructor([200, 200], [1, 2])
    with pytest.raises(ValueError):
        LogPolynomialModel([1]).evaluate([0])
    m = make_material(
        {"k": equation([], model={"type": "log_polynomial", "coefficients": [0, 1]})}
    )
    with pytest.raises(ValueError):
        m.k(0, policy="clamp")
    assert m.k(300) == pytest.approx(300)


@pytest.mark.parametrize(
    "coeffs",
    [
        [1.0, -1.0, 1.0, 0.25, 0.0, 0.0, 0.0, 0.0, 0.0],  # double pole at sqrt(T)=2
        [1.0, -0.5, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [1.0, -1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],  # endpoint
        [1.0, 1.0, 2.0],
    ],
)
def test_singular_or_incomplete_rational(coeffs):
    model = {"type": "sqrt_rational_log10", "coefficients": coeffs}
    with pytest.raises(ValueError):
        make_material({"k": equation([], lo=1, hi=9, model=model)})


def test_rational_coefficient_order():
    coeffs = [0.5, -0.1, 0.3, 0.1, -0.01, 0.015, 0.006, 0.001, 0.0001]
    model = {"type": "sqrt_rational_log10", "coefficients": coeffs}
    m = make_material({"k": equation([], lo=1, hi=9, model=model)})

    def evaluate(z):
        a, b, c, d, e, f, g, h, i = coeffs
        return 10 ** (
            (a + c * z + e * z**2 + g * z**3 + i * z**4)
            / (1 + b * z + d * z**2 + f * z**3 + h * z**4)
        )

    np.testing.assert_allclose(m.k([1, 4, 9]), [evaluate(1), evaluate(2), evaluate(3)])


def test_evaluation_trace_evidence_and_alias():
    measurements = [
        {
            "T_K": t,
            "row_id": row_id,
            "value_SI": y,
            "unit_SI": "Pa",
            "uncertainty_SI": uncertainty,
            "uncertainty_kind": "SD",
        }
        for row_id, t, y, uncertainty in [("a", 200, 1e9, 1e6), ("b", 500, 2e9, None)]
    ]
    spec = equation(
        [],
        "GPa",
        model={"type": "discrete", "temperatures": [200, 500], "values": [1, 2]},
        metadata={"upstream_source_ids": ["parent"], "evidence": measurements},
        source_id="exp",
    )
    refs = {"exp": source("exp"), "parent": source("parent")}
    record = {
        "id": "test",
        "name": "Example",
        "sources": ["exp"],
        "properties": {"E": spec},
    }
    m = Material.from_record(record, refs, data_revision="pinned", query="original")
    alias = m._with_query("other")
    assert m.query == "original"
    assert alias.curve("E") is m.curve("E")
    trace = alias.evaluate(
        "E", [[500, 200], [200, 500]], purpose="reference", units="MPa"
    )
    assert trace.query == "other"
    assert trace.row_ids == ("b", "a", "a", "b")
    assert trace.uncertainty[1]["value"] == pytest.approx(1.0)
    assert trace.uncertainty[1]["kind"] == "SD"
    assert trace.uncertainty[0] is None
    assert tuple(ref.source_id for ref in trace.sources) == ("exp", "parent")
    assert trace.value.tolist() == [[2000.0, 1000.0], [1000.0, 2000.0]]
    assert trace.code_version and trace.data_revision == "pinned"
    data = json.loads(json.dumps(trace.as_dict(), allow_nan=False))
    assert data["row_ids"] == ["b", "a", "a", "b"]
    data["evidence"][0]["row_id"] = "edited"
    assert trace.row_ids[0] == "b"
    measurements[0]["T_K"] = 210.0
    with pytest.raises(ValueError, match="mismatch"):
        Material.from_record(record, refs)


def test_eval_refuses_allowables_and_survives_serialization():
    m = make_material(fixture_properties())
    with pytest.raises(TypeError):
        m.evaluate("k", 300)
    with pytest.raises(ValueError):
        m.evaluate("k", 300, purpose="allowable")
    trace = m.evaluate("k", 600, purpose="reference", policy="clamp")
    assert trace.clamped is True and trace.extrapolated is False
    assert trace.temperature_K == 600 and trace.evaluated_temperature_K == 500
    assert trace.uncertainty is None
    assert trace.data_revision.startswith("sha256:")
    json.dumps(trace.as_dict(), allow_nan=False)


def test_revoked_references_and_held_material():
    withdrawn = False

    def guard():
        if withdrawn:
            raise KeyError("withdrawn")

    record = {"id": "sample", "name": "sample", "properties": fixture_properties()}
    m = Material.from_record(record, {}, guard=guard)
    k, derived = m.curve("k"), m.curve("diffusivity")
    withdrawn = True
    for target in (k, derived, m.k, m.diffusivity):
        with pytest.raises(KeyError, match="withdrawn"):
            target(300)
    with pytest.raises(ValueError):
        Material.from_record(record | {"active": False}, {})
    with pytest.raises(ValueError):
        curve_from_record("k", equation([1], metadata={"hold_ids": ["hold"]}), {})
    with pytest.raises(ValueError):
        curve_from_record(
            "k", equation([1], source_id="s"), {"s": source("s", active=False)}
        )


def test_immutable_snapshots_and_read_only_arrays():
    props = fixture_properties()
    props["k"]["metadata"] = {"notes": ["original"]}
    m = make_material(props)
    props["k"]["metadata"]["notes"][0] = "edited"
    c = m.curve("k")
    assert c.metadata["notes"] == ("original",)
    with pytest.raises(FrozenInstanceError):
        c.valid_T_min = 0
    with pytest.raises(TypeError):
        m._curve_cache["k"] = None
    t = np.array([300.0, 400.0])
    trace = m.evaluate("k", t, purpose="reference")
    t[:] = 42
    assert trace.temperature_K.tolist() == [300, 400]
    for arr in (
        trace.value,
        trace.temperature_K,
        trace.clamped,
        c.model.coefficients,
        m.k([300]),
    ):
        with pytest.raises(ValueError):
            arr[0] = 0
        with pytest.raises(ValueError):
            arr.setflags(write=True)
    with pytest.raises(TypeError):
        trace.provenance["operands"]["k"]["units"] = "MW/m/K"


def test_fahrenheit_discrete_round_trip_and_serialized_units():
    temps = [300, 400]
    knots = [float(UREG.Quantity(t, "degF").to("K").magnitude) for t in temps]
    model = {"type": "discrete", "temperatures": knots, "values": [12.0, 27.0]}
    spec = equation([], "MPa", lo=knots[0], hi=knots[-1], model=model)
    m = make_material({"sigma_uts": spec})
    result = m.evaluate(
        "sigma_uts", UREG.Quantity(temps, "degF"), units="Pa", purpose="reference"
    )
    assert result.value.tolist() == [12e6, 27e6]
    assert result.temperature_K.tolist() == knots
    assert result.provenance["temperature_input_unit"] == "degree_Fahrenheit"
    with pytest.raises(ValueError):
        m.sigma_uts(np.nextafter(knots, np.inf))
    for t, y in zip(temps, [12.0, 27.0]):
        assert m.sigma_uts(UREG.Quantity(t, "degF")) == y
    with pytest.raises(ValueError):
        m.sigma_uts([UREG.Quantity(t, "degF") for t in temps])


def test_unusable_unit_scales_and_malformed_expressions():
    m = make_material({"E": equation([1e300], "Pa"), "nu": equation([0.3], "1")})
    for bad in [
        "(",
        ")",
        "123*Pa",
        "Pa*degree",
        "1/0",
        "dB",
        "Pa / )",
        "Pa**(1/0)",
        "pPa",
    ]:
        with pytest.raises(ValueError):
            m.E(300, units=bad)
    for bad in ["radian", "degree", "steradian", "dB"]:
        with pytest.raises(ValueError):
            m.nu(300, units=bad)
    assert m.nu(300, units="percent") == 30


def test_model_handles_are_immutable_and_cannot_bypass_withdrawal():
    withdrawn = False

    def guard():
        if withdrawn:
            raise KeyError("gone")

    props = fixture_properties()
    props["k"]["model"] = {
        "type": "piecewise",
        "branches": [
            branch("lt", [100], upper=300),
            branch("ge", [120], lower=300),
        ],
    }
    record = {"id": "test", "name": "test", "properties": props}
    m = Material.from_record(record, {}, guard=guard)
    models = [m.curve(key).model for key in m.available_properties()]
    first = m.curve("k").model.branches[0].model
    models.append(first)
    with pytest.raises(ValueError):
        first.evaluate(300)
    for model in models:
        assert model.evaluate([222, 234]).shape == (2,)
        with pytest.raises(ValueError):
            model.evaluate([150])
    values = first.coefficients
    # Each access gives a separate array handle, so even NumPy versions
    # allowing dtype reassignment cannot modify the model's stored metadata.
    assert values is not first.coefficients
    with pytest.raises(ValueError):
        values.view(np.int64)[0] = 0
    assert first.evaluate(250).item() == 100.0
    result = m.evaluate("k", [250, 350], purpose="reference")
    snapshot = result.value
    assert snapshot is not result.value
    with pytest.raises(ValueError):
        snapshot.view(np.int64)[0] = 0
    assert result.value.tolist() == [100.0, 120.0]
    withdrawn = True
    for model in models:
        with pytest.raises(KeyError):
            model.evaluate(222)


def test_piecewise_logarithmic_cold_branch_clamp_domain():
    spec = equation(
        [],
        model={
            "type": "piecewise",
            "branches": [
                {
                    "condition": {"kind": "lt", "upper": 300},
                    "model": {"type": "log_polynomial", "coefficients": [1.0]},
                },
                branch("ge", [20], lower=300),
            ],
        },
    )
    with pytest.raises(ValueError):
        make_material({"k": spec}).k(0, policy="clamp")


def test_discards_whole_batch_on_runtime_fault():
    # Each positive operand is finite. Forming rho*cp for the second point overflows.
    m = make_material(
        {
            "cp": equation(
                [],
                "J/kg/K",
                model={"type": "tabular", "T": [200, 500], "y": [1.0, 1e200]},
            ),
            "rho": equation([1.0e150], "kg/m^3"),
            "k": equation([10]),
        }
    )
    assert m.diffusivity(200) > 0
    with pytest.raises(ValueError):
        m.evaluate("diffusivity", [200, 500], purpose="reference")


def test_conflicting_directions_and_held_evidence_disable_results():
    props = fixture_properties()
    props["cp"]["metadata"] = {"orientation": "parallel"}
    props["rho"]["metadata"] = {"orientation": "transverse"}
    assert "diffusivity" not in make_material(props).available_properties()
    row = {"row_id": "a", "T_K": 300, "value_SI": 2.0, "unit_SI": "Pa", "active": False}
    spec = equation(
        [],
        "Pa",
        lo=300,
        hi=300,
        model={"type": "discrete", "temperatures": [300], "values": [2.0]},
        metadata={"evidence": [row]},
    )
    with pytest.raises(ValueError):
        make_material({"E": spec})


def test_sourced_alpha_needs_derivative_definition_and_anchor():
    rec = {
        "id": "test",
        "name": "test",
        "properties": {"alpha": equation([10], "ppm/K", source_id="a")},
        "sources": ["a"],
    }
    refs = {"a": source("a")}

    def read():
        return Material.from_record(rec, refs)

    assert "eps_th" not in read().available_properties()
    rec["properties"]["alpha"]["metadata"] = {
        "alpha_definition": "engineering_derivative"
    }
    assert "eps_th" not in read().available_properties()
    rec["properties"]["alpha"]["reference_temperature"] = 300
    result = read().evaluate("eps_th", 400, purpose="reference")
    assert result.dependencies == ("alpha",)
    assert result.sources == (refs["a"],)
    assert result.value == pytest.approx(0.001)
    assert result.reference_temperature_K == 300


def test_unrepresentable_uncertainty_refused():
    row = {
        "row_id": "a",
        "T_K": 300,
        "value_SI": 2.0,
        "unit_SI": "Pa",
        "uncertainty_SI": 1e-321,
    }
    spec = equation(
        [],
        "Pa",
        lo=300,
        hi=300,
        model={"type": "discrete", "temperatures": [300], "values": [2.0]},
        metadata={"evidence": [row]},
    )
    with pytest.raises(ValueError, match="uncertainty"):
        make_material({"E": spec}).evaluate("E", 300, units="GPa", purpose="reference")


@pytest.mark.parametrize(
    "bad",
    [
        2**53 + 1,
        np.uint64(2**64 - 1),
        np.array(2**53 + 1, dtype=np.int64),
        np.array([2**64 - 1], dtype=np.uint64),
        -Fraction(1, 10**400),
        UREG.Quantity(5e-324, "mK"),
        UREG.Quantity(-5e-324, "mK"),
    ],
)
def test_temperatures_cannot_round_into_a_different_supported_point(bad):
    with pytest.raises(ValueError):
        as_array_with_scalar_flag(bad)


def test_no_silent_underflow_in_linear_slopes_or_derived_strain():
    with pytest.raises(ValueError):
        TabularModel([0.0, 1e300], [1e-150, 2e-150])
    alpha = equation([1e-300], "1/K", lo=0.0, hi=1e-300)
    with pytest.raises(ValueError):
        make_material({"alpha": alpha}).eps_th(1e-300, T_ref=0)


def test_support_includes_the_default_integration_anchor():
    m = make_material({"alpha": equation([1e-6], "1/K", lo=350, hi=500)})
    assert not m.curve("eps_th").supports(450)
    with pytest.raises(ValueError):
        m.eps_th(450)
    assert m.eps_th(450, T_ref=350) == pytest.approx(1e-4)


def test_copy_and_pickle_cannot_strip_support_or_live_guard():
    revoked = False

    def guard():
        if revoked:
            raise KeyError("revoked")

    record = {"id": "test", "name": "test", "properties": fixture_properties()}
    m = Material.from_record(record, {}, guard=guard)
    handles = []
    for prop in ("k", "diffusivity", "eps_th"):
        live = m.curve(prop).model
        with pytest.raises(TypeError, match="guard"):
            pickle.dumps(live)
        for clone in (copy.copy(live), copy.deepcopy(live)):
            handles.append(clone)
            with pytest.raises(ValueError, match="domain"):
                clone.evaluate(501)
    revoked = True
    for obj in handles:
        with pytest.raises(KeyError, match="revoked"):
            obj.evaluate(300)
    obj = Material.from_record(record, {}).curve("k").model
    restored = pickle.loads(pickle.dumps(obj))
    assert restored.evaluate(300).item() == 100
    with pytest.raises(ValueError):
        restored.evaluate(501)
    assert not restored.coefficients.flags.writeable


def test_direct_record_cannot_ignore_missing_or_inactive_source_ancestors():
    record = {
        "id": "test",
        "name": "test",
        "sources": ["data"],
        "properties": {"k": equation([1], source_id="data")},
    }
    refs = {
        "data": source("data", dependencies=["lab"]),
        "lab": source("lab", parent_source_ids=["reference"]),
    }
    with pytest.raises(ValueError, match="Missing"):
        Material.from_record(record, refs)
    refs["reference"] = source("reference", active=False)
    with pytest.raises(ValueError, match="Inactive"):
        curve_from_record("k", record["properties"]["k"], refs)
    refs["reference"] = source("reference")
    m = Material.from_record(record, refs)
    assert tuple(
        s.source_id for s in m.evaluate("k", 300, purpose="reference").sources
    ) == ("data", "lab", "reference")


def test_conflicts_between_material_curve_and_evidence_or_between_derived_inputs():
    props = fixture_properties()
    props["k"]["metadata"] = {"process": "LPBF"}
    props["cp"]["metadata"] = {"route": "wrought"}
    assert "diffusivity" not in make_material(props).available_properties()
    with pytest.raises(ValueError):
        make_material(props, metadata={"route": "LPBF"})
    spec = equation(
        [],
        model={"type": "discrete", "temperatures": [300], "values": [2.0]},
        lo=300,
        hi=300,
        metadata={
            "condition_id": "A",
            "evidence": [
                {
                    "row_id": "sample",
                    "condition_id": "B",
                    "T_K": 300,
                    "value_SI": 2.0,
                    "unit_SI": "W/m/K",
                }
            ],
        },
    )
    with pytest.raises(ValueError, match="condition_id"):
        curve_from_record("k", spec, {})


@pytest.mark.parametrize(
    "changes",
    [
        {"temperature": "26.9"},
        {"temperature": "26.8500000000000001"},
        {"temperature": "2_6.85"},
        {"value": "50.00000000000000001"},
        {"uncertainty": "0.49999999999999999999"},
        {"temperature": "NaN"},
        {"temperature": "1e-400"},
        {"temperature_unit": "delta_degC"},
        {"temperature_unit": "s"},
        {"value": "51"},
        {"unit": "MPa"},
        {"uncertainty": "4.2"},
    ],
)
def test_source_numbers_and_units_must_agree_with_normalized_point(changes):
    row = {
        "row_id": "test",
        "temperature": "26.85",
        "temperature_unit": "degC",
        "T_K": 300.0,
        "value": "50.0",
        "unit": "GPa",
        "value_SI": 50e9,
        "unit_SI": "Pa",
        "uncertainty": "0.50",
        "uncertainty_SI": 5e8,
    }
    spec = equation(
        [],
        "Pa",
        lo=300,
        hi=300,
        model={"type": "discrete", "temperatures": [300], "values": [50e9]},
        metadata={"evidence": [row]},
    )
    assert make_material({"E": spec}).E(300, units="GPa") == pytest.approx(50.0)
    row.update(changes)
    with pytest.raises(ValueError):
        make_material({"E": spec})


def test_model_descriptor_and_derived_model_endpoint_checks():
    curve = make_material({"k": equation([100])}).curve("k")
    with pytest.raises(ValueError):
        replace(curve, model_type="discrete")
    with pytest.raises(ValueError):
        replace(curve, dependencies=("cp",))
    bad = make_material({"alpha": equation([-0.02], "1/K")})
    with pytest.raises(ValueError):
        bad.curve("eps_th").model.evaluate(400)


@pytest.mark.parametrize("precise", ["77.000000000000001", "76.999999999999999"])
def test_high_precision_temperatures_must_survive_conversion(precise):
    for value in (
        Fraction(precise),
        [Fraction(77), Fraction(precise)],
        UREG.Quantity(Fraction(precise), "degF"),
    ):
        with pytest.raises(ValueError, match="unrepresentable"):
            as_array_with_scalar_flag(value)
    for n in (Fraction("298.15"), Fraction.from_float(298.15)):
        assert as_array_with_scalar_flag(n)[0][0] == 298.15
    if np.finfo(np.longdouble).nmant > 52:
        wider = np.longdouble(precise)
        for value in (wider, np.array([77, wider]), UREG.Quantity(wider, "degF")):
            with pytest.raises(ValueError, match="unrepresentable"):
                as_array_with_scalar_flag(value)
        for n in (np.longdouble("298.15"), np.longdouble(298.15)):
            assert as_array_with_scalar_flag(n)[0][0] == 298.15


def test_integrated_log_model_and_quadrature_failure(monkeypatch):
    # log10(alpha) = log10(T) - 7. Integrate from the source gauge reference.
    spec = equation(
        [],
        "1/K",
        model={"type": "log_polynomial", "coefficients": [-7, 1]},
        reference_temperature=300,
    )
    m = make_material({"alpha": spec})
    t = np.array([[300.0, 200.0], [430.0, 350.0]])
    np.testing.assert_allclose(m.eps_th(t), 5e-8 * (t**2 - 300**2), rtol=1e-13)
    monkeypatch.setattr(
        "opensolids._numeric_derived.quad", lambda *a, **kw: (42.0, 1.0, {}, "failed")
    )
    with pytest.raises(ValueError, match="failed to converge"):
        m.eps_th(400.0)


def test_invalid_source_gauge_anchors_prevent_thermal_strain():
    m = make_material({"alpha": equation([10], "ppm/K", reference_temperature=199)})
    assert "eps_th" not in m.available_properties()
    m = make_material({"alpha": equation([-0.02], "1/K", reference_temperature=200)})
    with pytest.raises(ValueError, match="length ratio"):
        m.eps_th(310, T_ref=300)


@pytest.mark.parametrize(
    "value,source,target",
    [(np.finfo(float).max, "GPa", "Pa"), (np.finfo(float).tiny, "Pa", "GPa")],
)
def test_property_conversion_overflow_and_underflow_are_errors(value, source, target):
    with pytest.raises(ValueError, match="outside numeric range"):
        convert_values(value, source, target)
