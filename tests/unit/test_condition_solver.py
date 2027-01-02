"""Numerical gates on the full distribution of source equations and local tables."""

import math
import warnings
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise

import numpy as np
import pytest
from scipy.integrate import fixed_quad

import opensolids as osl
from opensolids._conditions._catalog import catalog
from opensolids.units import UREG

KIM = "obs:lt-cucrzr-lpbf-da"
PLATE = "study:thiede19-cucrzr-plate"


def test_repeated_scalar_array_and_units():
    m = osl.get(KIM)
    f = m.curve("k", units="W/(cm*K)")
    assert f.condition_id == KIM
    assert f.dataset_hashes == (m.estimate("k", 20).dataset_hash,)
    assert KIM in repr(f)
    np.testing.assert_equal(f([8, 293]), m.k([8, 293]) * 0.01)
    for t in (8, 10.0, 14.0, 20.0, 37.181, 293.0):
        assert f(t) == f([t])[0] == m.estimate("k", t, units=f.units).value
    assert f.derivative(14, units="W/m/K**2") == pytest.approx((m.k(20) - m.k(8)) / 12)
    assert f.integral(8, 20, units="W/m") == pytest.approx((m.k(20) + m.k(8)) * 6)
    assert m.conductivity_integral(8, 293) == pytest.approx(78468.6)
    assert f(UREG.Quantity(-253.15, "degC")) == f(20)
    with pytest.raises(osl.NoEstimateError):
        f(math.nextafter(293, math.inf))
    for bad in (
        True,
        math.nan,
        -1,
        2**60 + 1,
        [],
        [293, True],
        UREG.Quantity(273, "second"),
    ):
        with pytest.raises(ValueError):
            f(bad)


def test_side_and_point_rules():
    m = osl.get(KIM)
    with pytest.raises(osl.NoEstimateError, match="side"):
        m.derivative("k", 20)
    with pytest.raises(ValueError):
        m.derivative("k", 20, side="higher")
    assert m.derivative("k", 20, side="left") == m.derivative("k", 8)
    assert m.derivative("k", 20, side="right") == m.derivative("k", 30)
    with pytest.raises(osl.NoEstimateError):
        m.derivative("k", 293, side="right")
    with pytest.raises(osl.NoEstimateError):
        m.derivative("k", 7.99)
    assert m.integral("sigma_y", 77, 77) == 0
    with pytest.raises(osl.NoEstimateError):
        m.derivative("sigma_y", 77)
    m = osl.get(KIM, interpolation="point")
    with pytest.raises(osl.NoEstimateError):
        m.integral("k", 8, 20)
    with pytest.raises(osl.NoEstimateError):
        m.curve("k")(14)


def test_arrays_reverse_broadcast_and_thread_safety():
    f = osl.get(KIM).curve("k")
    lo = np.array([[9.0], [283.0]])
    hi = np.array([9, 11, 149, 292.99])
    forward = f.integral(lo, hi)
    assert forward.shape == (2, 4)
    assert not forward.flags.writeable
    np.testing.assert_equal(-forward, f.integral(hi, lo))
    np.testing.assert_allclose(
        forward, f.integral(lo, 98) + f.integral(98, hi), rtol=1e-12, atol=1e-10
    )
    a = np.linspace(8, 293, 100003)
    y = f(a)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for item in pool.map(f, [a] * 16):
            np.testing.assert_array_equal(y, item)
    np.testing.assert_array_equal(y, np.asarray([f(float(t)) for t in a]))
    assert not y.flags.writeable
    with pytest.raises(ValueError):
        y[0] = -999


def test_integrated_functions():
    m = osl.get("ref:al-6061-t6")
    assert m.enthalpy(100, reference_K=100) == 0
    assert m.enthalpy(110, reference_K=80, units="kJ/kg") == pytest.approx(
        m.integral("cp", 80, 110) / 1000
    )
    assert m.conductivity_integral(4, 300) == pytest.approx(
        32325.18629142888, rel=2e-10
    )
    for t in (100, 180, 250):
        assert m.thermal_strain(t) == m.eps_th(t)
        assert m.thermal_strain(t, reference_K=250) == pytest.approx(
            (m.eps_th(t) - m.eps_th(250)) / (1 + m.eps_th(250))
        )
    with pytest.raises(osl.NoEstimateError):
        m.thermal_strain(10, reference_K=250)
    with pytest.raises(osl.NoEstimateError):
        m.thermal_strain(130, reference_K=301)
    with pytest.raises(osl.NoEstimateError):
        m.enthalpy([110, 301], reference_K=80)
    with pytest.raises(ValueError):
        m.enthalpy(145, reference_K=90, units="kg")
    f = osl.get("ref:ofhc")
    dt = f.thermal_strain(200, reference_K=20, convention="engineering")
    assert f.thermal_strain(
        200, reference_K=20, convention="logarithmic"
    ) == pytest.approx(math.expm1(dt))
    with pytest.raises(osl.NoEstimateError):
        f.thermal_strain(200)
    with pytest.raises(ValueError):
        f.thermal_strain(200, convention="engineering")
    with pytest.raises(osl.NoEstimateError):
        osl.get("obs:sx-42-1").thermal_strain(500, reference_K=293.15)
    m = osl.get(PLATE)
    with pytest.warns(osl.EstimateWarning, match="0.14"):
        assert m.enthalpy(620, reference_K=300) > 0


@pytest.mark.filterwarnings("ignore::opensolids.EstimateWarning")
def test_all_equations_and_secants():
    """Independent 64-node quadrature and a five-point finite difference stencil."""
    seen = set()
    for e in catalog().values():
        for d in e.datasets:
            if d.method in {"point", "nominal", "linear"}:
                continue
            seen.add(d.method)
            f = osl.get(d.owner).curve(d.key)
            cuts = sorted((*d.temperatures, *d.breakpoints_K))
            for a, b in pairwise(cuts):
                ctx = (d.owner, d.key, a, b)
                x = a + 0.37 * (b - a)
                h = (b - a) * 0.0004
                check = (f(x - 2 * h) - 8 * f(x - h) + 8 * f(x + h) - f(x + 2 * h)) / (
                    12 * h
                )
                assert f.derivative(x) == pytest.approx(
                    check, rel=3e-6, abs=max(abs(f(x)) / (b - a) * 5e-7, 1e-18)
                ), ctx
                lo, hi = a + 0.005 * (b - a), b - 0.005 * (b - a)
                grid = np.geomspace(lo, hi, 10)
                expected = math.fsum(
                    fixed_quad(f, left, right, n=64)[0]
                    for left, right in pairwise(grid)
                )
                assert f.integral(lo, hi) == pytest.approx(
                    expected, rel=5e-9, abs=1e-14
                ), ctx
            for cut in d.breakpoints_K:
                with pytest.raises(osl.NoEstimateError, match="Discontinuous"):
                    f.integral(cut - 1, cut + 1)
                with pytest.raises(osl.NoEstimateError):
                    f.derivative(cut)
                side = "left" if d.method == "handbook" else "right"
                assert math.isfinite(f.derivative(cut, side=side))
                own = cut - 1 if side == "left" else cut + 1
                assert math.isfinite(f.integral(cut, own))
    assert seen == {
        "equation",
        "secant",
        "handbook",
        "polynomial",
        "ln_polynomial",
        "rebased_power",
    }


@pytest.mark.filterwarnings("ignore::opensolids.EstimateWarning")
def test_all_linear_segments_against_source_ordinates():
    """Use endpoint geometry independently of the solver's interpolation kernel."""
    from opensolids._profiles._series import UNITS
    from opensolids.units import conversion_factor

    segments = 0
    for entry in catalog().values():
        for d in entry.datasets:
            if d.method != "linear":
                continue
            f = osl.get(d.owner).curve(d.key)
            x = np.asarray(d.temperatures)
            y = np.asarray(d.values) * conversion_factor(d.unit, UNITS[d.key])
            delta = np.diff(x)
            mid = x[:-1] + delta / 2
            mean = (y[:-1] + y[1:]) / 2
            areas = mean * delta
            segments += len(delta)
            for quantity, actual, expected in (
                ("value", f(mid), mean),
                ("slope", f.derivative(mid), np.diff(y) / delta),
                ("area", f.integral(x[:-1], x[1:]), areas),
            ):
                np.testing.assert_allclose(
                    actual,
                    expected,
                    rtol=5e-11,
                    atol=5e-13 * np.max(np.abs(expected)),
                    err_msg=f"{d.owner} {d.key} {quantity}",
                )
            total = math.fsum(areas)
            # Summed absolute areas bound roundoff even when signs cancel.
            tol = 5e-12 * math.fsum(abs(areas))
            assert f.integral(x[0], x[-1]) == pytest.approx(total, abs=tol)
            assert f.integral(x[-1], x[0]) == pytest.approx(-total, abs=tol)
    assert segments > 0


def test_reuse_forewarns_once():
    m = osl.get("obs:lc-akwaboa-7")
    with pytest.warns(osl.EstimateWarning, match="chart"):
        f = m.curve("k")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert f(373.15) == 118
        with pytest.raises(osl.NoEstimateError):
            m.k(373.14)


def test_tangent_and_secant_from_strain_are_explicit_and_signed():
    m = osl.custom(
        "Synthetic length test",
        osl.table(
            "eps_th",
            [280, 300, 320, 330],
            [0.02, 0, -0.01, -0.01],
            method="linear",
            reference_K=300,
        ),
        process="test",
        condition="test",
        source="unit test",
    )
    assert m.derive("alpha_mean", 290, units="ppm/K").value == pytest.approx(-1000)
    with pytest.raises(osl.NoEstimateError):
        m.derive("alpha_mean", 300)
    with pytest.raises(ValueError):
        m.derive("alpha", 290)
    with pytest.raises(osl.NoEstimateError):
        m.derive("alpha", 300, convention="engineering")
    for side, slope, neighbor in [("left", -0.001, 280), ("right", -0.0005, 320)]:
        tangent = m.derive("alpha", 300, convention="engineering", side=side)
        assert tangent.value == pytest.approx(slope)
        assert tangent.slope_support[0].temperature_K == neighbor
        assert tangent.slope_support[0].dataset_hash == tangent.inputs[0].dataset_hash
        assert tangent.as_dict()["method"] == "derived"
    assert m.derive("alpha", 290, convention="logarithmic").value == pytest.approx(
        -0.001 / 1.01
    )
    assert m.derive("alpha", 330, convention="engineering").value == 0
    assert not m.check_coverage((290, 300), ["alpha"])["supported"]


def test_differentiated_strain_preserves_branch_and_fitted_curve_semantics():
    al = osl.get("ref:al-6061-t6")
    h = 0.01
    slope = (al.eps_th(200 + h) - al.eps_th(200 - h)) / (2 * h)
    assert al.derive("alpha", 200, convention="logarithmic").value == pytest.approx(
        slope / (1 + al.eps_th(200)), rel=1e-7
    )
    m = osl.get("obs:sx-42-1")
    d = next(x for x in m.datasets if x.key == "eps_th")
    left, right = d.temperatures[:2]
    mid = (left + right) / 2
    assert m.derive("alpha_mean", mid).value == pytest.approx(m.alpha_mean(mid))
    s = m.derive("alpha", left, convention="engineering")
    assert (
        s.slope_support[0].row_ids == d.row_ids[1]
        and s.inputs[0].row_ids == d.row_ids[0]
    )
    assert s.value == pytest.approx(
        (m.eps_th(left + 1e-3) - m.eps_th(left)) / 1e-3, rel=1e-5
    )
    with pytest.raises(osl.NoEstimateError):
        osl.get(m.id, interpolation="point").derive(
            "alpha", left, convention="engineering"
        )
