"""NASA fit domains, source selection, conversions and discontinuity controls."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

# Keep the retired recipe behavior under direct regression tests for migration.
import opensolids as osl
from opensolids import _profiles as historical
from opensolids._profiles import _handbook
from opensolids.units import UREG


def test_handbook_fills_gaps_only_in_its_own_grade():
    printed = historical.get("Inconel 718 AM")
    stock = historical.get("718")
    assert not printed.estimate("cp", 500).proxy
    assert printed.estimate("k", 500).source.route == "LPBF"
    assert stock.estimate("k", 100).method == "equation"
    for key in ("E", "nu", "k", "rho"):
        x = printed.estimate(key, 1300)
        assert x.source.identifier == "snp-718" and x.method == "handbook"
        assert x.proxy and not x.row_ids and not x.material_ids
        assert x.input_basis == ("published_fit",)
        assert x.source.route == "unspecified"
        assert x.basis_K == (1300,)
        assert x.value == stock.estimate(key, 1300).value
    assert stock.estimate("cp", 1100, units="J/(g*K)").value == pytest.approx(
        0.657003, abs=1e-6
    )
    assert (
        stock.estimate("cp", math.nextafter(1100, math.inf)).source.identifier
        == "failla-718"
    )
    assert printed.estimate("cp", 1150).method == "linear"
    assert not historical.get("IN718 as-deposited").at(1300)
    assert stock.estimate("E", 100, units="GPa").value == pytest.approx(
        215.19, abs=0.005
    )
    with pytest.raises(osl.NoEstimateError):
        stock.estimate("E", 84)
    with pytest.raises(osl.NoEstimateError):
        stock.estimate("nu", math.nextafter(1367, math.inf))
    with pytest.warns(osl.EstimateWarning, match="handbook"):
        a = printed.E(np.array([[100, 800], [1150, 1367]]), units="GPa")
    np.testing.assert_allclose(
        a, [[215.19, 175.03], [138.71, 99.91]], atol=0.005, rtol=0
    )

    gr = historical.get("GRCop-84")
    assert gr.estimate("k", 80).value == pytest.approx(340.53, abs=0.005)
    assert gr.estimate("cp", 500).source.identifier == "chen-84"
    assert gr.estimate("cp", 1000).source.identifier == "snp-84"
    assert gr.estimate("rho", 900).value == pytest.approx(8345, abs=0.5)
    assert gr.estimate("rho", 900).proxy
    with pytest.raises(osl.NoEstimateError):
        historical.get("GRCop-42").estimate("rho", 900)
    with pytest.raises(osl.NoEstimateError):
        gr.estimate("k", math.nextafter(80, 0))
    with pytest.raises(osl.NoEstimateError):
        gr.estimate("cp", math.nextafter(1173, math.inf))
    with pytest.warns(osl.EstimateWarning, match="source changes"):
        values = gr.k([80, 298.15, 1173])
    np.testing.assert_allclose(values, [340.53, 299.95, 275.65], atol=0.005, rtol=0)


def test_density_switch_preserves_the_exact_side_under_unit_conversion():
    metal = osl.get("table:snp-718")
    at = metal.estimate("rho", 294)
    above = metal.estimate("rho", math.nextafter(294, math.inf))
    assert at.value == pytest.approx(8220.353779245508, abs=2e-11, rel=0)
    assert above.value == pytest.approx(8220.268884969922, abs=2e-11, rel=0)
    assert metal.estimate("rho", UREG.Quantity(20.85, "degC")).value == at.value
    c = math.nextafter(20.85, math.inf)
    assert metal.estimate("rho", UREG.Quantity(c, "degC")).value == above.value
    assert metal.estimate("rho", UREG.Quantity(69.53, "degF")).value == at.value
    f = math.nextafter(69.53, math.inf)
    assert metal.estimate("rho", UREG.Quantity(f, "degF")).value == above.value


def test_only_reviewed_coefficients_support_and_domains():
    for grade in ("IN718", "GRCop-84"):
        for s in _handbook.series(grade):
            lo, hi = s.temperatures
            with pytest.raises(osl.DataIntegrityError, match="Invalid handbook"):
                _handbook.evaluate(s, np.array([lo, hi, np.nan]))
            with pytest.raises(osl.DataIntegrityError, match="Invalid handbook"):
                _handbook.evaluate(s, np.array([lo, math.nextafter(hi, math.inf)]))
            with pytest.raises(osl.DataIntegrityError, match="Unrecognized handbook"):
                replace(s, temperatures=(lo - 1, hi))
            with pytest.raises(osl.DataIntegrityError, match="Unrecognized handbook"):
                replace(s, coefficients=s.coefficients[::-1])
            with pytest.raises(osl.DataIntegrityError, match="Unrecognized handbook"):
                replace(s, source=replace(s.source, route="LPBF"))
            with pytest.raises(osl.DataIntegrityError, match="Unrecognized handbook"):
                replace(s, room=True)


@pytest.mark.parametrize("name", ("718", "718 AM", "table:snp-718"))
def test_solid_density_stops_before_the_melting_range(name):
    m = osl.get(name) if name.startswith("table:") else historical.get(name)
    assert m.estimate("rho", 1500).value == pytest.approx(7699, abs=0.5)
    for t in (math.nextafter(1500, math.inf), 1533, 1560, 1588):
        assert "rho" not in m.at(t)
        with pytest.raises(osl.NoEstimateError):
            m.estimate("rho", t, source="snp-718")
