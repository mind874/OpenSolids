"""Independent spot checks for preliminary profiles, including deliberately missing answers."""

from __future__ import annotations

import json
import math
import warnings
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction

import numpy as np
import pytest

# Keep the retired recipe behavior under direct regression tests for migration.
import opensolids as osl
from opensolids import _profiles as library
from opensolids import registry
from opensolids._profiles import _revisions
from opensolids._profiles._series import Series, observed, proxy
from opensolids.cli.main import main
from opensolids.units import UREG

Q = UREG.Quantity


@pytest.mark.parametrize(
    ("request_name", "expected"),
    [
        ("printed Copper Chromium Zirconium", "CuCrZr AM"),
        ("AM IN-718", "Inconel 718 AM"),
        ("Al 6061 3D printed", "6061 AM"),
        ("6061", "6061-T6"),
        ("aluminium 6061 t6", "6061-T6"),
        ("AA-6061–T6511", "6061-T6511"),
        ("Al 6061 RAM 2", "A6061-RAM2"),
        ("Aluminium 6061 RAM2", "A6061-RAM2"),
        ("Aluminum 6061-RAM2 HIP + T62", "A6061-RAM2 HIP T62"),
        ("Elementum RAM2 T6", "A6061-RAM2 T6"),
        ("RAM 2 HIP T62", "A6061-RAM2 HIP T62"),
        ("RAM2 as built", "A6061-RAM2 as-built"),
        ("Inconel718 as deposited", "Inconel 718 as-deposited"),
        ("grcop 42", "GRCop-42 AM"),
        ("Gr-Cop-84", "GRCop-84 AM"),
        ("Al Si 10 Mg", "AlSi10Mg AM"),
        ("SS 316L AM", "SS316L AM"),
        ("AISI 316", "SS316"),
        ("UNS S31603", "SS316L"),
        ("machined copper", "C11000"),
        ("C101", "C10100"),
        ("C110", "C11000"),
        ("3D printed inconel 625", "Inconel 625 AM"),
    ],
)
def test_lookup_aliases(request_name, expected):
    assert library.get(request_name) is library.get(expected)
    assert library.get(request_name).name == expected


def test_inventory_and_route_do_not_modify_reference_registry():
    before = osl.list_material_ids()
    additive = library.profiles(process="AM")
    stock = library.profiles(process="machined")
    assert set(additive).isdisjoint(stock)
    assert sorted(additive + stock) == sorted(library.profiles())
    assert len(additive) == 18 and len(stock) == 9
    for p in library.ENTRIES:
        item = library.get(p.name)
        assert isinstance(item, library.Profile)
        assert item.process == p.process
        assert all(library.get(alias, process=p.process) == item for alias in p.aliases)
        assert item.revision == _revisions.REVISIONS[p.name]
        assert "estimate" in repr(item)
        assert item.describe()["purpose"] == "estimate"
    assert library.get("6061", process="additive").name == "6061 AM"
    assert library.get("316L").name == "SS316L"
    assert library.get("IN718", process="machined").name == "Inconel 718"
    assert osl.list_material_ids() == before
    for name in ("6061 AM", "316L AM", "6061-T6511", "CuCrZr", "IN718"):
        with pytest.raises(osl.MaterialUnavailableError):
            osl.material(name)


def test_ambiguous_unknown_and_conflicting_filters():
    for name in ("T6511", "T6"):
        with pytest.raises(osl.AmbiguousMaterialError, match="Specify the alloy"):
            library.get(name)
    for name in ("GRCop", "GRCop AM", "AM GRCop"):
        with pytest.raises(osl.AmbiguousMaterialError, match="GRCop-42 or GRCop-84"):
            library.get(name)
    for name in ("17-4", "15-5, H1150"):
        with pytest.raises(osl.MaterialUnavailableError, match="search"):
            library.get(name)
        assert osl.search(name)
    for name in ("-316", "AM -316L", "3-16L", "c1 01", "606-1", "6061 T6-511"):
        with pytest.raises(ValueError, match="numeric material"):
            library.get(name)
    with pytest.raises(ValueError, match="process"):
        library.get("6061", process="casting")
    with pytest.raises(TypeError):
        library.get(6061)
    with pytest.raises(TypeError):
        library.get("  ")
    for name, route in (
        ("316", "AM"),
        ("316L AM", "stock"),
        ("RAM2", "stock"),
        ("6061 T651", "stock"),
        ("unknown", None),
        ("316/316L", None),
        ("C110", "AM"),
        ("Al6061-T6511", "AM"),
    ):
        with pytest.raises(osl.MaterialUnavailableError) as error:
            library.get(name, process=route)
        assert set(error.value.candidates) == set(library.profiles(process=route))


def test_plain_6061_identifies_each_donor_and_never_imports_ram2():
    am = library.get("6061 AM")
    nominal = am.at()
    assert "alpha" not in nominal and "sigma_y" not in nominal
    density = nominal["rho"]
    assert density.value == pytest.approx(2600)
    assert density.source.route == "LPBF" and not density.proxy
    assert density.basis_K == () and density.method == "nominal"
    assert all(
        x.temperature_K == 298.15 and x.purpose == "estimate" for x in nominal.values()
    )
    assert all(x.proxy for key, x in nominal.items() if key != "rho")
    assert all("RAM" not in s.source.material for s in am._series)
    nist = am.estimate("k", 300)
    assert (
        nist.proxy
        and nist.method == "equation"
        and nist.input_basis == ("published_fit",)
    )
    assert nist.value == osl.evaluate("al-6061-t6", "k", 300, purpose="reference").value
    assert nist.material_ids == ("al-6061-t6",)
    assert nist.source.material == "Al6061-T6"
    hot = am.estimate("k", math.nextafter(300, math.inf))
    assert hot.proxy and hot.source.identifier == "rong-6061" and hot.method == "linear"
    assert hot.basis_K == (293.15, 366.45)
    assert hot.value == pytest.approx(162 + 15 * (300 - 293.15) / 73.3)
    assert am.estimate("rho", 500).source.identifier == "rong-6061"
    assert am.estimate("E", 373.15, units="GPa").value == pytest.approx(60.8)
    assert am.estimate("alpha_model", 373.15, units="ppm/K").value == pytest.approx(
        22.8
    )
    mean = am.estimate("alpha_mean", 373.15)
    assert mean.reference_K == 293.15 and mean.value == pytest.approx(23.6e-6)
    assert (
        nist.source.identifier
        == library.get("6061-T6").estimate("k", 300).source.identifier
    )
    assert not library.get("6061-T6").estimate("k", 300).proxy
    t6511 = library.get("6061-T6511")
    assert t6511.estimate("E", units="GPa").value == pytest.approx(66.8)
    assert t6511.estimate("E").origin == "compression"
    assert t6511.estimate("k", 300).proxy
    assert not any(
        s.material_ids or s.source.material.endswith("-T6") for s in t6511._series
    )


def test_ram2_conditions_never_leak_into_one_another():
    ram = library.get("RAM2")
    hip = library.get("RAM2 HIP T62")
    t6 = library.get("RAM2 T6")
    bare = library.get("RAM2 as built")
    assert hip.k() == 188 and hip.cp() == pytest.approx(1050)
    assert hip.diffusivity() == pytest.approx(66.2e-6)
    assert hip.k(Q(180, "degC")) == 218
    assert ram.k(Q(77, "degF")) == 188
    assert ram.estimate("k", Q(20, "degC")).source.identifier == "e3d-ram2-t6"
    assert ram.estimate("k", Q(25, "degC")).source.identifier == "wsu-ram2-t62"
    assert t6.estimate("k").value == 162
    assert ram.estimate("k").origin == "secondary"
    assert ram.estimate("E_dynamic", units="GPa").value == 76
    assert ram.estimate("E", units="GPa").value == 73
    assert "635" in bare.estimate("E").source.notes
    assert set(t6.at()) == {"k", "E_dynamic", "alpha_model"}
    assert set(bare.at()) == {"E", "rho"}
    t6_alpha = t6.estimate("alpha_model")
    assert t6_alpha.value == pytest.approx(22.4e-6)
    assert t6_alpha.proxy and t6_alpha.reference_K is None and not t6_alpha.basis_K
    assert ram.estimate("alpha_model").revision == t6_alpha.revision
    assert "alpha_mean" not in ram.at() and "alpha" not in ram.at()
    density = bare.estimate("rho")
    assert density.method == "nominal" and density.proxy and not density.basis_K
    assert density.source.test_method == "pycnometry"
    assert density.value == pytest.approx(2707) and density.input_basis == (
        "digitized",
    )
    assert "Fig. 4" in density.source.locator and "0.001" in density.source.notes
    assert ram.estimate("rho").revision == density.revision
    for p in (hip, t6):
        assert "rho" not in p.at()
    assert not {"rho", "alpha_model"} & ram.at(313.15).keys()
    assert set(hip.at()) == {"k", "cp", "diffusivity"}
    for item, k, t in [
        (hip, "k", 293.15),
        (hip, "k", math.nextafter(453.15, math.inf)),
        (t6, "cp", 298.15),
        (t6, "k", 373.15),
        (bare, "k", 298.15),
        (ram, "E", 77),
    ]:
        with pytest.raises(osl.NoEstimateError):
            item.estimate(k, t)


@pytest.mark.parametrize(
    ("name", "young", "strain"),
    [("RAM2", 76.12, -0.00475), ("AlSi10Mg", 73.52, -0.00407)],
)
def test_printed_cryogenic_observations_are_points_only(name, young, strain):
    m = library.get(name)
    e = m.estimate("E", 20, units="GPa")
    assert e.value == pytest.approx(young) and len(set(e.row_ids)) == 5
    assert e.source.route == "unknown" and e.proxy and e.method == "point"
    data = osl.observations.cryogenic()
    assert {data.get(uid).condition.orientation for uid in e.row_ids} == {"XY in layer"}
    contracted = m.estimate("eps_th", 77)
    assert contracted.reference_K == 293 and contracted.value == strain
    assert contracted.source.identifier == "aa-shenton" and contracted.proxy
    for key, t in (
        ("E", 21),
        ("eps_th", math.nextafter(77, 0)),
        ("eps_th", 80),
        ("k", 20),
        ("k", 80),
    ):
        with pytest.raises(osl.NoEstimateError):
            m.estimate(key, t)


def test_718_printed_priority_overlap_and_unresolved_boundary():
    m = library.get("718 AM")
    assert m.estimate("eps_th", 293).source.identifier == "lt-weiss"
    for trace in (
        m.estimate("eps_th", 293, source="nist-cryo-src:inconel-718"),
        library.get("UNS N07718").estimate("k", 100),
    ):
        assert "N07718" in trace.source.notes and "N107718" in trace.source.notes
    single = library.get("IN718 as-deposited")
    before = m.estimate("k", math.nextafter(323.15, 0))
    first = m.estimate("k", Q(50, "degC"))
    assert before.material_ids == ("in718-lpbf-bhandari",)
    assert first.material_ids == ("in718-lpbf-as-deposited",)
    assert (
        first.value == 11.666 and not first.proxy and first.input_basis == ("derived",)
    )
    assert first.value == single.k(323.15)
    assert m.estimate("cp", 323.15).input_basis == ("measured",)
    assert m.estimate("k", 348.15).value == pytest.approx((11.666 + 12.178) / 2)
    assert m.estimate("k", 1273.15).material_ids == before.material_ids
    with pytest.raises(osl.NoEstimateError):
        single.k(1273.15)
    room = m.at()
    assert room["k"].value == 10.3
    assert room["rho"].value == pytest.approx(8237) and room["rho"].method == "ambient"
    assert not room["E_dynamic"].proxy and room["E"].proxy
    assert m.estimate("E_dynamic", Q(400, "degC"), units="GPa").value == pytest.approx(
        171.5
    )
    assert m.estimate("sigma_y", 923.15, units="MPa").value == pytest.approx(947.3)
    assert "offset unspecified" in m.estimate("sigma_y", 923.15).source.test_method


def test_cucrzr_physical_inputs_keep_methods_and_temperature_grids():
    m = library.get("CuCrZr AM")
    assert m.k() == 271.2
    with pytest.warns(osl.EstimateWarning, match="chart"):
        assert m.diffusivity(units="mm^2/s") == pytest.approx(99)
    assert m.estimate("cp").source.identifier == "aurubis-c18150"
    assert m.estimate("cp", 310).source.identifier == "ferraiuolo-c18150"
    assert m.estimate("k", 600).source.identifier == "curated-public-src:bhandari"
    interp = m.estimate("cp", 473.15)
    assert interp.source.identifier == "lc-xie" and not interp.proxy
    assert interp.source.test_method == "differential_scanning_calorimetry"
    assert interp.value == pytest.approx(385)
    assert interp.input_basis == ("measured", "digitized")
    assert interp.basis_K == (373.15, 573.15) and len(interp.row_ids) == 2
    assert m.estimate("E", 600, units="GPa").value == pytest.approx((106 + 87) / 2)
    assert m.estimate("E", 600).basis_K == (500, 700)
    assert m.estimate("E", 600).proxy and m.estimate("nu", 600).value == 0.30
    assert m.estimate("alpha_model", 600).reference_K is None
    assert m.estimate("alpha_mean", 573.15).reference_K == 293.15
    with pytest.raises(osl.NoEstimateError):
        m.nu(298.15)
    with pytest.raises(osl.NoEstimateError):
        m.estimate("E", math.nextafter(900, math.inf))
    stock = library.get("C18150")
    assert stock.estimate("k").value == 323
    assert stock.estimate("k", 600).value == 290 and stock.estimate("k", 600).proxy


@pytest.mark.parametrize(("grade", "count", "samples"), [(42, 7, 4), (84, 2, 2)])
def test_grcop_fixed_panels_and_local_slope_holds(grade, count, samples):
    m = library.get(f"GRCop{grade}")
    a = m.estimate("k")
    assert len(a.material_ids) == count == len(a.row_ids)
    assert a.origin == "reference_mean" and not a.proxy
    group = [osl.point(r, purpose="reference").value for r in a.row_ids]
    assert math.fsum(group) / count == a.value
    assert all(f"grcop-{grade}-" in uid for uid in a.material_ids)
    b = m.estimate("k", 330)
    assert b.basis_K == (298.15, 373.15)
    assert len(set(b.row_ids)) == 2 * count
    assert b.row_ids[:count] == a.row_ids
    heat = m.estimate("cp", 373.15)
    assert heat.value == pytest.approx(394 if grade == 42 else 393)
    assert heat.proxy and heat.origin == "calculated"
    expansion = m.estimate("alpha_mean", Q(100, "degC"))
    assert expansion.reference_K == 293.15 and len(expansion.row_ids) == samples
    assert all(
        not osl.observations.expansion().get(uid).held for uid in expansion.row_ids
    )
    with pytest.raises(osl.NoEstimateError):
        m.alpha(373.15)
    if grade == 42:
        assert a.value == pytest.approx(326.85714285714283)
        assert m.k(200) > 0
        with pytest.raises(osl.NoEstimateError):
            m.k(250)


def test_copper_codes_and_units_are_independent():
    pure = library.get("C101")
    etp = library.get("C110")
    for m, lbs in [(pure, 0.323), (etp, 0.322)]:
        assert m.estimate("k", 293.15).source.material == m.name
        assert m.k(293.15) == pytest.approx(
            226 * 1055.05585262 / (0.3048 * 3600 * 5 / 9), rel=5e-15
        )
        assert m.cp(293.15) == pytest.approx(
            0.092 * 1055.05585262 / (0.45359237 * 5 / 9), rel=5e-15
        )
        assert m.rho(293.15) == pytest.approx(lbs * 0.45359237 / 0.0254**3, rel=5e-15)
        assert m.estimate("nu").proxy
        assert m.estimate("nu").value == (0.33 if m is pure else 0.35)
        assert m.estimate("alpha_mean", 373.15, units="ppm/K").value == pytest.approx(
            9.4 * 1.8
        )
    assert etp.estimate("k", 373.15).value == 382
    assert etp.estimate("cp", 573.15).value == 410
    assert etp.estimate("E", 823.15, units="GPa").value == pytest.approx(88.5)
    assert etp.estimate("alpha_model", 873.15).value == pytest.approx(18.1e-6)
    assert etp.estimate("rho", 873.15).value == 8969
    for key in ("cp", "rho", "E", "k", "nu", "alpha_model"):
        value = etp.estimate(key, 500)
        assert value.proxy and value.source.material == "Cu-ETP"
        assert value.origin.endswith("model")
        assert value.source.identifier == "su-etp"
        with pytest.raises(osl.NoEstimateError):
            etp.estimate(key, math.nextafter(873.15, math.inf))
    assert "sigma_y" not in etp.available_properties()
    assert not any(s.source.identifier == "su-etp" for s in pure._series)
    with pytest.warns(osl.EstimateWarning, match="proxy"):
        etp.k(373.15)
    assert pure.k(300) == 397 and pure.k(873) == 350
    assert pure.estimate("k", 586.5).value == pytest.approx(373.5)
    assert pure.estimate("rho").value > etp.estimate("rho").value
    assert "eps_th" not in etp.available_properties()
    heat_capacity = pure.estimate("cp", 77)
    assert (
        heat_capacity.value == osl.evaluate("ofhc", "cp", 77, purpose="reference").value
    )
    assert heat_capacity.material_ids == ("ofhc",) and "C10200" in heat_capacity.proxy
    assert "-18.99640" in heat_capacity.source.notes
    assert pure.estimate("cp", 298.15).source.material == "C10100"
    for metal in (pure, etp):
        with pytest.raises(osl.NoEstimateError):
            metal.k(77)
    with pytest.raises(osl.NoEstimateError):
        etp.cp(77)
    assert pure.estimate("eps_th", 293).value == 0
    assert pure.estimate("eps_th", 20, units="ppm").value == pytest.approx(-3250)
    assert pure.estimate("eps_th", 800, units="ppm").value == pytest.approx(9420)
    tangent = pure.estimate("alpha", 293, units="ppm/K")
    assert tangent.proxy and tangent.source.material == "SRM 736"
    assert tangent.reference_K == 293 and tangent.value == pytest.approx(16.64)
    # Independent rounded certificate columns should agree to printing precision.
    strain = next(s for s in pure._series if s.key == "eps_th")
    slope = next(s for s in pure._series if s.key == "alpha")
    values = np.asarray(slope.values)
    residual = (
        np.diff(strain.values)
        - np.diff(strain.temperatures) * (values[1:] + values[:-1]) / 2
    )
    assert max(abs(residual)) < 1.7
    assert max(abs(residual[-26:])) <= 0.901


def test_316_bar_preserves_exact_fahrenheit_knots_and_boundaries():
    m = library.get("SS316")
    data = osl.observations.steel()
    for observation in data.find(condition_id="ss-nasa-3a", property="k"):
        f = int(observation.original["temperature"])
        # In the overlap with the NIST equation that fit is first in the recipe.
        if f == 33:
            assert m.estimate("k", Q(f, "degF")).method == "equation"
            continue
        r = m.estimate("k", Q(f, "degF"))
        assert r.method == "point" and r.row_ids == (observation.row_id,)
        assert r.value == pytest.approx(observation.value_SI, rel=5e-15)
    ref = Fraction(1675 * 100 + 45967, 100) * 5 / 9
    for v, u in (
        (1675.0, "degF"),
        (float(ref), "K"),
        (float(ref - Fraction("273.15")), "degC"),
    ):
        a, b, c = [
            m.estimate("k", Q(temp, u))
            for temp in (math.nextafter(v, 0), v, math.nextafter(v, math.inf))
        ]
        assert [a.method, b.method, c.method] == ["linear", "point", "polynomial"]
        assert b.temperature_K == float(ref)
        assert b.source.identifier == a.source.identifier == "ss-nasa65" and not b.proxy
        assert c.proxy and c.source.identifier == "moose-316"
    assert m.estimate("cp", 750).value == pytest.approx(0.1816 * 750 + 428.46)
    assert m.estimate("rho", 750).value == pytest.approx(
        8089.4 - 0.4297 * 750 - 4.454e-5 * 750**2
    )
    assert m.estimate("k", 1573.15).value == pytest.approx(
        6.308 + 0.02716 * 1573.15 - 7.301e-6 * 1573.15**2
    )
    with pytest.raises(osl.NoEstimateError):
        m.estimate("cp", math.nextafter(1573.15, math.inf))


def test_low_carbon_and_am_do_not_collapse_into_type_316():
    stock = library.get("316L")
    printed = library.get("stainless steel 316L AM")
    for m in (stock, printed):
        assert all(s.source.material == "SS316L" for s in m._series)
        assert "eps_th" not in m.available_properties()
        with pytest.raises(osl.NoEstimateError):
            m.k(77)
    assert stock.k(323.15) == 16
    assert printed.estimate("k", 323.15).source.route == "DED"
    assert printed.k() == 13.3
    assert stock.estimate("E_dynamic", 297.15, units="GPa").value == pytest.approx(196)
    assert printed.estimate("E_dynamic", 297.15, units="GPa").value == pytest.approx(
        197
    )
    assert stock.estimate("E_dynamic", 1073.15, units="GPa").value == pytest.approx(132)
    assert printed.estimate("E_dynamic", 1073.15, units="GPa").value == pytest.approx(
        135
    )
    assert printed.estimate("E", 1073.15).proxy
    assert stock.estimate("rho", 297.15).value == pytest.approx(7958)
    assert printed.estimate("rho", 297.15).value == pytest.approx(7936)
    assert printed.estimate("rho", 1073.15).value == pytest.approx(7587)
    assert stock.estimate("rho", 1073.15).proxy
    assert printed.estimate("nu").value == 0.261


def test_625_and_alsi_averages_and_interpolation_flags():
    inc = library.get("IN625 AM")
    young = inc.estimate("E", units="GPa")
    assert len(set(young.row_ids)) == 12 and young.value == pytest.approx(149.451875)
    assert (
        young.source.test_method == "uniaxial_tensile"
        and young.origin == "observation_mean"
    )
    assert inc.estimate("E", 310).proxy and not inc.estimate("k", 310).proxy
    alsi = library.get("AlSi10Mg")
    assert alsi.estimate("k").value == 100 and alsi.estimate("k").method == "nominal"
    assert alsi.estimate("k", 330).source.identifier == "wu-alsi10mg"
    assert alsi.estimate("k", 373.15).input_basis == ("digitized",)
    assert alsi.estimate("k", 423.15).value == pytest.approx((118 + 144) / 2)
    assert alsi.estimate("sigma_y", 398.15, units="MPa").value == pytest.approx(154.98)
    with pytest.raises(osl.NoEstimateError):
        alsi.sigma_y(450)
    with pytest.raises(osl.NoEstimateError):
        alsi.sigma_y(Q(math.nextafter(125, 0), "degC"))
    assert alsi.estimate("alpha_mean", 373.15).reference_K == 298.15
    assert alsi.estimate("alpha_model", 373.15).reference_K is None


def test_room_assumption_is_bounded_and_always_explained():
    m = library.get("RAM2 T6")
    for temperature in [293.15, Q(30, "degC"), Q(68, "degF"), Q(86, "degF")]:
        trace = m.estimate("k", temperature)
        assert trace.method == "nominal" and trace.basis_K == () and trace.value == 162
    for temperature in [
        math.nextafter(293.15, 0),
        math.nextafter(303.15, math.inf),
        Q(math.nextafter(30, math.inf), "degC"),
        Q(math.nextafter(68, 0), "degF"),
    ]:
        with pytest.raises(osl.NoEstimateError):
            m.k(temperature)
        assert m.at(temperature) == {}
    c110 = library.get("C110")
    assert c110.estimate("cp", 298.15).basis_K == (293.15,)
    assert c110.estimate("cp", 298.15).method == "ambient"
    assert c110.estimate("cp", 293.15).method == "point"


def test_array_shape_units_source_switch_and_unsupported_part():
    m = library.get("718 AM")
    samples = [[298.15, 323.15, 398.15], [573.15, 298.15, 573.15]]
    with pytest.warns(osl.EstimateWarning, match="source changes") as warns:
        result = m.k(samples)
    assert (
        len(warns) == 1
        and isinstance(result, np.ndarray)
        and not result.flags.writeable
    )
    assert result.shape == (2, 3)
    np.testing.assert_allclose(
        result, [[m.estimate("k", t).value for t in row] for row in samples]
    )
    with pytest.raises(ValueError):
        result.setflags(write=True)
    with pytest.warns(osl.EstimateWarning, match="proxy"):
        values = library.get("6061 AM").E(Q([20, 100, 200], "degC"), units="GPa")
    np.testing.assert_allclose(values[1:], [60.8, 54.4])
    with pytest.warns(osl.EstimateWarning, match="room-temperature"):
        library.get("RAM2 T6").k()
    with pytest.warns(osl.EstimateWarning, match="simulation"):
        library.get("6061-T6").cp(450)
    with pytest.raises(osl.NoEstimateError, match=r"\(1, 0\)"):
        m.k([[375, 555], [5000, 301]])
    with pytest.raises(ValueError, match="one temperature"):
        m.estimate("k", [300])
    with pytest.raises(ValueError, match="one temperature"):
        m.at([300])
    with pytest.raises(ValueError, match="at least one"):
        m.k([])
    with pytest.raises(ValueError, match="Unknown property"):
        m.estimate("thermal magic", 300)


@pytest.mark.parametrize(
    "bad",
    [
        True,
        False,
        -1,
        math.inf,
        math.nan,
        complex(300),
        None,
        "300",
        Q(25, "delta_degC"),
        Q(300, "J"),
        [300, True],
        [300, "301"],
        np.ma.masked_array([300], mask=[True]),
        [300, math.nan],
        np.timedelta64(1, "s"),
    ],
)
def test_invalid_temperatures_are_never_coerced_or_treated_as_gaps(bad):
    m = library.get("6061 AM")
    for call in (m.at, m.k):
        with pytest.raises(ValueError) as err:
            call(bad)
        assert not isinstance(err.value, osl.NoEstimateError)


@pytest.mark.parametrize("units", ["", " ", "K", "s", "2*W/(m*K)", True, []])
def test_invalid_units_rejected_on_equation_and_linear_table(units):
    m = library.get("6061 AM")
    for t in (298.15, 320):
        with pytest.raises(ValueError):
            m.estimate("k", t, units=units)


def test_handles_and_traces_are_immutable_and_json_is_detached():
    p = library.get("6061 AM")
    original = p.at()["k"]
    for obj, field in [(p, "name"), (original, "value"), (original.source, "route")]:
        with pytest.raises(FrozenInstanceError):
            setattr(obj, field, "forged")
    detached = p.describe()
    detached["series"][0]["source"]["material"] = "unknown"
    assert p.estimate("rho").source.material == "6061-T6"
    assert original.profile_revision == p.revision
    assert original.code_version == osl.__version__
    assert (
        json.loads(json.dumps(original.as_dict(), allow_nan=False))["source"][
            "material"
        ]
        == "Al6061-T6"
    )
    assert "proxy" in repr(original) and "estimate" in repr(p)
    props = p.available_properties()
    props.clear()
    assert set(p.available_properties(300)) == set(p.at(300))
    assert p.available_properties(5000) == [] and p.available_properties()


def test_cached_handles_respect_withdrawals_without_silent_substitution(monkeypatch):
    reg = registry.bundled_registry()
    monkeypatch.setattr(registry, "_DEFAULT_REGISTRY", reg)
    m = library.get("IN718 AM")
    assert m.k(400) > 0
    reg.withdraw("in718-lpbf-as-deposited", reason="external review")
    for action in (
        lambda: m.estimate("k", 400),
        lambda: m.k(400),
        lambda: m.at(400),
        m.describe,
    ):
        with pytest.raises(osl.WithdrawnError):
            action()
    assert m.k(298.15) > 0
    assert osl.verify_installation()["historical_profiles"][m.name] == m.revision


def test_invalid_series_and_review_changes_fail_closed(monkeypatch):
    m = library.get("6061 AM")
    s = m._series[0]
    for changes in (
        {"temperatures": (295, 295), "values": (1, 2)},
        {"room": False},
        {"source": replace(s.source, url="javascript:alert(1)")},
        {"values": (float("nan"),)},
        {"values": (False,)},
        {"values": (-1,)},
        {"row_ids": (("1" * 24,) * 2,)},
        {"row_ids": (("invalid",),)},
        {"input_basis": ("bad", "extra")},
        {"revision": "unknown"},
        {"material_ids": []},
        {"reference_K": 293.15},
    ):
        with pytest.raises(osl.DataIntegrityError):
            replace(s, **changes)
    for series in (
        replace(s, source=replace(s.source, material="SS316")),
        replace(s, source=replace(s.source, route="stock")),
    ):
        with pytest.raises(osl.DataIntegrityError):
            library._build(
                replace(library._NAMES["6061 AM"], recipe=lambda s=series: (s,))
            )
    wrong = library.get("6061-T6511")._series[0]
    with pytest.raises(osl.DataIntegrityError, match="Cross-grade"):
        library._build(replace(library._NAMES["6061-T6"], recipe=lambda: (wrong,)))
    strength = next(s for s in library.get("AlSi10Mg")._series if s.key == "sigma_y")
    with pytest.raises(osl.DataIntegrityError):
        proxy("Other treatment", strength)
    with pytest.raises(osl.DataIntegrityError):
        Series(s.source, "nu", "1", (), (0.5,), "model", room=True)
    with pytest.raises(osl.DataIntegrityError, match="Held"):
        observed(
            osl.observations.cryogenic,
            ("aa-shenton-ram-z",),
            "k",
            (20.0,),
            "printed",
            "ambiguous",
        )
    monkeypatch.setitem(_revisions.REVISIONS, "6061 AM", "0" * 64)
    with pytest.raises(osl.DataIntegrityError, match="changed since review"):
        library._checked(library._NAMES["6061 AM"])


def test_every_profile_snapshots_all_knots_and_numeric_methods_agree():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", osl.EstimateWarning)
        for name in library.profiles():
            m = library.get(name)
            for k in m.available_properties():
                ts = sorted(
                    {t for s in m._series if s.key == k for t in s.temperatures}
                )
                if k in m.available_properties(298.15):
                    ts.append(298.15)
                assert ts, (name, k)
                values = getattr(m, k)(ts)
                assert np.isfinite(values).all()
                results = [m.estimate(k, t) for t in ts]
                np.testing.assert_allclose(
                    values, [r.value for r in results], rtol=5e-14
                )
                for trace in results:
                    assert trace.profile_revision == m.revision
                    if trace.method in ("ambient", "nominal"):
                        assert 293.15 <= trace.temperature_K <= 303.15
                    if trace.method == "linear":
                        a, b = trace.basis_K
                        assert a < trace.temperature_K < b
                    if k in ("sigma_y", "sigma_uts"):
                        assert trace.method == "point" and not trace.proxy


def test_preliminary_cli_is_machine_readable(capsys):
    def data(*args):
        assert main(list(args)) == 0
        io = capsys.readouterr()
        assert not io.err
        return json.loads(io.out)

    assert data("profiles", "--process", "AM") == osl.profiles(process="AM")
    item = data(
        "get",
        "CuCrZr",
        "--process",
        "LPBF",
        "--condition",
        "direct_aged",
        "--source",
        "lt-kim",
        "--temperature",
        "-196.15",
        "--temperature-unit",
        "degC",
    )
    assert (
        item["condition_id"] == "obs:lt-cucrzr-lpbf-da"
        and item["purpose"] == "estimate"
    )
    assert item["temperature_K"] == 77 and not item["properties"]["k"]["proxy"]
    assert set(item["properties"]) == {"sigma_uts", "sigma_y", "k"}
    trace = data(
        "get",
        "obs:aa-adams-ram-zx",
        "--property",
        "E",
        "--temperature",
        "20",
        "--units",
        "GPa",
    )
    assert trace["value"] == pytest.approx(77.82) and trace["method"] == "point"
    assert trace["source"]["identifier"] == "aa-adams"
    assert (
        data("get", "ref:al-6061-t6", "--describe")["series"][0]["output_unit"] == "Pa"
    )
    assert (
        data("get", "study:hydro19-6061-t6511", "--temperature", "2045")["properties"]
        == {}
    )
    assert data("migration", "6061 AM")["legacy_profile"] == "6061 AM"


@pytest.mark.parametrize(
    "args",
    [
        ["get", "316 AM"],
        ["get", "T6511"],
        ["get", "6061", "--temperature", "RT"],
        ["get", "6061", "--temperature", "unknown"],
        ["get", "6061", "--temperature-unit", "degC"],
        ["get", "6061", "--temperature", "298.1500000000000001"],
        ["get", "RAM2", "--property", "k", "--temperature", "900"],
        ["get", "6061", "--describe", "--property", "k"],
        ["get", "6061", "--units", "GPa"],
        ["profiles", "--process", "unknown route"],
    ],
)
def test_cli_reports_structured_errors(args, capsys):
    assert main(args) == 2
    io = capsys.readouterr()
    error = json.loads(io.err)
    assert not io.out and error["error"] and error["message"]


def test_trace_retains_profile_selection_and_actual_inputs():
    part = library.get("Al 6061 RAM 2 HIP + T62")
    assert part.variant_of == "A6061-RAM2"
    assert part.family == "Al6061-modified"
    assert part is library.get("RAM2 HIP T62", process="additive manufacturing")
    for name in library.profiles():
        item = library.get(name)
        doc = item.describe()
        assert doc["family"] == item.family and doc["process"] == item.process
        assert doc["properties"] == item.available_properties()
        for sample in item.at().values():
            assert sample.family == item.family and sample.process == item.process
            assert sample.profile == item.name
            s = doc["series"][sample.series_number - 1]
            assert sample.input_unit == s["unit"]
            assert sample.source.identifier == s["source"]["identifier"]
            if sample.method in ("polynomial", "equation", "handbook"):
                assert not sample.input_values
            elif sample.method == "nominal":
                assert not sample.basis_K and len(sample.input_values) == 1
            else:
                assert sample.input_values == tuple(
                    s["values"][s["temperatures"].index(t)] for t in sample.basis_K
                )
    example = part.estimate("k", 300)
    assert example.basis_K == (298.15, 313.15) and example.input_values == (188, 204)
    assert example.records() == ()


def test_records_follow_each_interpolation_endpoint_and_guard_revisions():
    hot = library.get("GRCop-42").estimate("k", 500)
    rows = hot.records()
    assert len(rows) == 14
    assert [r.row_ids[0] for r in rows] == list(hot.row_ids)
    for t, value in zip(hot.basis_K, hot.input_values, strict=True):
        group = [r.value for r in rows if r.temperature_K == t]
        assert len(group) == 7 and math.fsum(group) / len(group) == pytest.approx(value)
    cp = library.get("CuCrZr AM").estimate("cp", 473.15)
    assert cp.input_unit == "J/(g*K)" and cp.units == "J/(kg*K)"
    observations = cp.records()
    assert tuple(row.basis for row in observations) == cp.input_basis
    assert tuple(row.value for row in observations) == cp.input_values
    assert all(not row.held for row in observations)
    assert library.get("6061 AM").estimate("k", 280).records() == ()
    for trace in (cp, hot):
        with pytest.raises(osl.DataIntegrityError):
            replace(trace, revision="a" * 64).records()


def test_316_tensile_compilation_uses_original_imperial_column_and_grid():
    m = library.get("316")
    psi = Fraction("0.45359237") * Fraction("9.80665") / Fraction("0.0254") ** 2
    for f, mpsi in [(75, "28.3"), (400, "26.9"), (1100, "22.2"), (1500, "19.1")]:
        trace = m.estimate("E", Q(f, "degF"))
        assert trace.source.identifier == "inco-2980-316"
        assert trace.input_unit == "Mpsi" and trace.input_values == (float(mpsi),)
        assert trace.method == "point" and trace.units == "Pa"
        assert trace.temperature_K == float((f + Fraction("459.67")) * 5 / 9)
        assert trace.value == pytest.approx(
            float(Fraction(mpsi) * 10**6 * psi), rel=2e-15
        )
    assert m.estimate("E", Q(24, "degC")).method == "linear"
    assert m.estimate("E", 290).source.identifier.startswith("nist")
    assert m.estimate("nu", Q(75, "degF")).value == 0.25
    assert m.estimate("nu", Q(700, "degF")).value == 0.34
    assert m.estimate("nu", Q(800, "degF")).value == pytest.approx(0.32)
    assert m.estimate("nu", Q(1500, "degF")).source.identifier == "inco-2978-316"
    for key in ("nu", "E"):
        with pytest.raises(osl.NoEstimateError):
            m.estimate(key, Q(math.nextafter(1500, math.inf), "degF"))


@pytest.mark.parametrize(
    ("name", "designation", "borrowed"),
    [
        ("SS316", "S31600", False),
        ("SS316L", "S31603", False),
        ("SS316L AM", "S31603", True),
    ],
)
def test_annealed_expansion_uses_distinct_alloy_rows(name, designation, borrowed):
    m = library.get(name)
    for deg, value in [(100, 16), (200, 16.5), (300, 17), (500, 18)]:
        r = m.estimate("alpha_mean", Q(deg, "degC"), units="ppm/K")
        assert r.reference_K == 293.15 and r.value == pytest.approx(value)
        assert designation in r.source.condition and r.source.route == "stock"
        assert r.source.identifier == "assda-" + name.split()[0].lower()
        assert bool(r.proxy) is borrowed
    with pytest.raises(osl.NoEstimateError):
        m.estimate("alpha_mean", Q(math.nextafter(500, math.inf), "degC"))


def test_lock_an_estimate_to_one_dataset_without_silent_substitution():
    p = library.get("6061 AM")
    default = p.estimate("k", 300)
    other = p.estimate("k", 300, source="rong-6061")
    assert default.source.identifier == "nist-cryo-src:aluminum-6061-t6"
    assert other.source.identifier == "rong-6061"
    assert other.proxy and other.method == "linear"
    assert other.value == pytest.approx(162 + 15 * (300 - 293.15) / (366.45 - 293.15))
    assert p.estimate("k", 300, source=default.source.identifier) == default
    with pytest.warns(osl.EstimateWarning, match="proxy") as warnings_seen:
        a = p.k([300, 500], source="rong-6061")
    assert all("source changes" not in str(w.message) for w in warnings_seen)
    np.testing.assert_allclose(a, [other.value, p.estimate("k", 500).value], rtol=1e-14)
    with pytest.raises(osl.NoEstimateError, match="500.*nist-cryo-src"):
        p.k([300, 500], source=default.source.identifier)
    with pytest.raises(osl.NoEstimateError, match="rong-6061"):
        p.estimate("k", 150, source="rong-6061")
    for wrong in ("nist", "RONG-6061", " rong-6061", "yilmaz-6061", "snp-718"):
        with pytest.raises(osl.NoEstimateError, match="Available sources"):
            p.estimate("k", 300, source=wrong)
    for invalid in ("", True, 1, [], default.source):
        with pytest.raises(TypeError, match="source identifier"):
            p.estimate("k", 300, source=invalid)


def test_source_constraint_works_for_every_series_and_property():
    seen = 0
    for name in library.profiles():
        m = library.get(name)
        for number, s in enumerate(m._series, 1):
            selector = s.source.identifier
            at = s.temperatures[0] if s.temperatures else 298.15
            result = m.estimate(s.key, at, source=selector)
            assert result.source == s.source and result.series_number == number
            assert result.proxy == s.proxy and result.revision == s.revision
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", osl.EstimateWarning)
                y = getattr(m, s.key)([at], source=selector)
            assert y[0] == pytest.approx(result.value, rel=5e-14, abs=0)
            seen += 1
    assert seen == 270


@pytest.mark.parametrize(
    ("metal", "mid", "key", "unit", "magnitude", "cut"),
    (
        ("SS316", "ss316", "cp", "yottakelvin", 5e-23, 50),
        ("SS316", "ss316", "E", "yottakelvin", 5e-23, 50),
        ("6061-T6", "al-6061-t6", "eps_th", "yoctokelvin", 1.8e25, 18),
        ("Inconel 718", "in718-nist", "eps_th", "yoctokelvin", 2e25, 20),
        ("SS316", "ss316", "eps_th", "yoctokelvin", 2.3e25, 23),
    ),
)
def test_profile_preserves_nist_branch_neighbors(metal, mid, key, unit, magnitude, cut):
    profile = library.get(metal)
    s = next(s for s in profile._series if s.key == key and s.material_ids == (mid,))
    assert s.breakpoints_K == (cut,)
    temperatures = UREG.Quantity(
        [math.nextafter(magnitude, 0), magnitude, math.nextafter(magnitude, math.inf)],
        unit,
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        values = getattr(profile, key)(temperatures, source=s.source.identifier)
    exact = osl.evaluate(mid, key, temperatures, purpose="reference")
    np.testing.assert_array_equal(values, exact.value)
    for t, expected in zip(temperatures, exact.value, strict=True):
        assert profile.estimate(key, t).value == pytest.approx(
            expected, rel=3e-14, abs=0
        )
