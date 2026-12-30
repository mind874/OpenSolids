"""Analytical controls independent of installed property packs."""

import numpy as np
import pytest

from opensolids.material import Material


def polynomial(unit, lo, hi, *coefficients, **extra):
    return {
        "units": unit,
        "valid_T_min": lo,
        "valid_T_max": hi,
        "model": {"type": "polynomial", "coefficients": coefficients},
        **extra,
    }


def sample(*, omit=None):
    properties = {
        "k": polynomial("W/(cm*K)", 220, 900, 0.2, 0.0001),
        "cp": polynomial("kJ/(kg*K)", 277.125, 870, 0.45, 0.0002),
        "rho": polynomial("g/cm^3", 250, 832.625, 8.3, -0.0003),
        "alpha": polynomial(
            "ppm/K", 200, 900, 5, 0.005, 3e-6, reference_temperature=400
        ),
    }
    properties.pop(omit, None)
    return Material.from_record(
        {"id": "test", "name": "Synthetic", "properties": properties}, {}
    )


def test_shared_domain_endpoints_and_variable_si_operands():
    m = sample()
    d = m.curve("diffusivity")
    lo, hi = 277.125, 832.625
    rng = np.random.default_rng(1564)
    t = rng.uniform(lo, hi, (4, 7)).T[::-1]
    t[0] = [lo, np.nextafter(lo, hi), np.nextafter(hi, lo), hi]
    assert d.supports(t)
    expected = (20 + 0.01 * t) / ((450 + 0.2 * t) * (8300 - 0.3 * t))
    np.testing.assert_allclose(d(t), expected, rtol=2e-15)
    np.testing.assert_allclose(
        m.diffusivity(t, units="mm^2/s"), 1e6 * expected, rtol=2e-15
    )
    np.testing.assert_allclose(d(t).ravel(), [d(x) for x in t.flat], rtol=2e-15)

    t[0, [0, -1]] = [np.nextafter(lo, -np.inf), np.nextafter(hi, np.inf)]
    assert not d.supports(t)
    with pytest.raises(ValueError):
        d(t)
    trace = m.evaluate("diffusivity", t, purpose="reference", policy="clamp")
    np.testing.assert_array_equal(trace.clamped, (t < lo) | (t > hi))
    np.testing.assert_allclose(trace.value, expected, rtol=2e-15)


def test_integrated_strain_composes_by_length_ratio_in_any_order():
    strain = sample().eps_th
    rng = np.random.default_rng(7801)
    t = rng.uniform(200, 900, 32)
    t[:4] = [200, 400, 650, 900]
    t = t[rng.permutation(t.size)].reshape(4, 8)[:, ::-1]

    def primitive(x):
        return (5 * x + 0.0025 * x**2 + 1e-6 * x**3) * 1e-6

    expected = (primitive(t) - primitive(650)) / (1 + primitive(650) - primitive(400))
    actual = strain(t, T_ref=650)
    np.testing.assert_allclose(actual, expected, atol=3e-18, rtol=5e-15)
    np.testing.assert_allclose(
        actual.ravel(), [strain(x, T_ref=650) for x in t.flat], atol=3e-18, rtol=5e-15
    )
    step = strain(325, T_ref=650)
    np.testing.assert_allclose(
        actual, step + (1 + step) * strain(t, T_ref=325), atol=3e-18, rtol=5e-15
    )


@pytest.mark.parametrize("missing", ["cp", "rho", "k"])
def test_missing_operand_changes_discovery_and_refuses_even_empty_batches(missing):
    m = sample(omit=missing)
    assert m.available_properties() == sorted(
        {"k", "rho", "cp", "alpha", "eps_th"} - {missing}
    )
    with pytest.raises(KeyError):
        m.curve("diffusivity")
    for temperatures in (300, np.empty((2, 0)), [300, 400]):
        with pytest.raises(KeyError):
            m.evaluate("diffusivity", temperatures, policy="clamp", purpose="reference")


def test_discrete_support_rejects_neighbors_even_at_interior_knots():
    rng = np.random.default_rng(623)
    t = np.sort(rng.uniform(300, 800, 15)).tolist()
    spec = {
        "units": "MPa",
        "valid_T_min": t[0],
        "valid_T_max": t[-1],
        "model": {
            "type": "discrete",
            "temperatures": t,
            "values": list(range(100, 115)),
        },
    }
    m = Material.from_record(
        {"id": "test", "name": "Synthetic", "properties": {"sigma_y": spec}}, {}
    )
    curve = m.curve("sigma_y")
    shuffled = rng.permutation(len(t)).reshape(3, 5)
    points = np.asarray(t)[shuffled]
    assert curve.supports(points)
    np.testing.assert_array_equal(curve(points, units="Pa"), (100 + shuffled) * 1e6)
    for direction in (-np.inf, np.inf):
        mixed = points.copy()
        mixed[1, 2] = np.nextafter(t[7], direction)
        assert not curve.supports(mixed)
        for policy in ("raise", "clamp", "extrapolate"):
            with pytest.raises(ValueError, match=r"\(1, 2\)"):
                curve(mixed, policy=policy)
