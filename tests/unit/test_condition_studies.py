"""Independent readings from diagrams and tables, in printed coordinates."""

import json
import math
import os
import statistics
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

import opensolids as osl
from opensolids.units import UREG


def test_optional_originals():
    raw = os.environ.get("OPENSOLIDS_STUDY_ORIGINALS")
    if not raw:
        pytest.skip(
            "Set OPENSOLIDS_STUDY_ORIGINALS to the hash-named original documents"
        )
    # Keep the optional native PDF engine out of the runtime and test process.
    tool = Path(__file__).resolve().parents[2] / "tools" / "verify_studies.py"
    result = subprocess.run(
        [sys.executable, "-W", "default", str(tool), "--originals", raw],
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout.splitlines()[-1]) == {
        "files": 89,
        "fit_checks": 134,
        "chart_readings": 1027,
        "table_checks": 3646,
        "normalized_table_checks": 28,
    }


@pytest.mark.parametrize(
    "grade,values", [(42, (178, 166, 141, 105, 51)), (84, (209, 192, 164, 110, 45))]
)
def test_iac_fig9_yield_is_not_hip_or_an_allowable(grade, values):
    m = osl.get(f"study:gradl-iac19-{grade}-tensile")
    assert m.identity.treatment == "unspecified"
    traces = m.sweep(
        "sigma_y", UREG.Quantity([20, 200, 400, 600, 800], "degC"), units="MPa"
    )
    assert tuple(x.value for x in traces) == pytest.approx(values)
    for x in traces:
        assert x.input_basis == ("digitized",)
        assert x.evidence[0].yield_definition == "0.2% offset"
        assert "Fig. 9" in x.source.locator
        assert x.evidence[0].uncertainty_SI is None
        assert x.evidence[0].reading_allowance
        assert not x.proxy
    assert not osl.conditions(m.id, condition="hip")
    assert not m.check_coverage((293.15, 1073.15), ["sigma_y"])["supported"]
    assert "k" not in m.available_properties()
    with pytest.raises(osl.NoEstimateError):
        m.sigma_y(500)
    k = osl.get(f"study:gradl-iac19-{grade}-thermal")
    assert k.estimate("k", 978.15).value == {42: 258, 84: 175}[grade]
    assert k.identity != m.identity


def test_aiaa_distinct_machines_and_exact_fahrenheit():
    x = osl.get("study:gradl-aiaa19-42-m400")
    y = osl.get("study:gradl-aiaa19-42-m2")
    original = UREG.Quantity(70, "degF")
    assert x.sigma_uts(original, units="ksi") == 51.5
    assert x.sigma_y(original) == pytest.approx(25 * 6894757.293168)
    assert y.sigma_y(original, units="ksi") == 25.1
    with pytest.raises(osl.NoEstimateError):
        x.sigma_y(294.26)
    assert x.identity.treatment == y.identity.treatment == "hip"
    assert x.id != y.id


@pytest.mark.parametrize(
    "code,k,err,e",
    [
        ("ab", 124, 2, 67.7),
        ("da", 153, 5, None),
        ("sr", 168, 4, 71.1),
        ("ph", 183, 3, None),
    ],
)
def test_van_cauwenbergh_table2_is_unlocated_and_derived(code, k, err, e):
    m = osl.get("study:van-cauwenbergh21-" + code)
    assert m.at(293.15) == {}
    x = m.nominal("k")
    assert x["value"] == k and x["temperature_K"] is None
    assert x["basis"] == ["derived"] and x["evidence"][0]["uncertainty_SI"] == err
    with pytest.raises(osl.NoEstimateError):
        m.k(298.15)
    assert m.check_coverage((298.15, 298.15), ["k"])["properties"]["k"]["reasons"] == [
        "nominal_only"
    ]
    if e is None:
        with pytest.raises(osl.NoEstimateError):
            m.nominal("E_dynamic")
    else:
        assert m.nominal("E_dynamic", units="GPa")["value"] == e
    assert "E" not in m.identity.nominal_properties


def test_cycle_details_and_directions():
    sr = osl.get("study:van-cauwenbergh21-sr")
    assert sr.identity.steps[0].temperature_K == 543.15
    assert sr.identity.steps != osl.get("ref:alsi10mg-lpbf-sr-0deg").identity.steps
    cast = osl.get("study:van-cauwenbergh21-ac-unknown")
    assert cast.process == "conventional"
    assert [s.temperature_K for s in cast.identity.steps] == [813.15, 433.15]
    assert cast.identity.temper == "T6"
    assert cast.nominal("sigma_y", units="MPa")["value"] == 180
    assert (
        osl.get("study:van-cauwenbergh21-da-xy").nominal("elongation", units="%")[
            "value"
        ]
        == 6.4
    )


def test_thiede_table41_keeps_only_regression_domain():
    m = osl.get("CuCrZr", process="wrought", source="thiede19")
    assert m.identity.manufacturer == "KME"
    assert m.k(700) == pytest.approx(295.16, abs=0.005)
    assert m.rho(1000) == pytest.approx(8474.24, abs=0.005)
    assert m.estimate("cp", 800).value == pytest.approx(410.54, abs=0.005)
    with pytest.warns(osl.EstimateWarning, match="0.14"):
        assert m.cp(600) == pytest.approx(416.04, abs=0.005)
    assert m.alpha_mean(500) == pytest.approx(17.147e-6, abs=5.1e-11)
    assert m.eps_th(500) == pytest.approx((500 - 293.15) * m.alpha_mean(500))
    for t in (160, math.nextafter(300, 0), math.nextafter(1000, math.inf), 1300):
        assert not m.at(t)
    assert m.check_coverage((300, 1000), ["k", "cp", "rho"])["analyses"][
        "transient_thermal"
    ]["supported"]
    assert not m.check_coverage((80, 900), ["k", "cp", "rho"])["supported"]
    with pytest.raises(osl.DataIntegrityError):
        replace(m.datasets[0], temperatures=(160.0, 1300.0))


def test_published_direction_and_model_limits_are_explicit():
    h = osl.get("study:biffi24-cucrzr-ht-h")
    v = osl.get("study:biffi24-cucrzr-ht-v")
    assert h.estimate("k", 573.15).value == 354
    assert v.estimate("k", 573.15).value == 303
    assert "unresolved" in h.identity.orientation
    assert not osl.conditions(h.id, orientation="vertical")
    assert not osl.get("study:biffi24-cucrzr-ab-h").at(350)
    probe = osl.get("study:oschwald-cucrzr-probe1")
    assert probe.estimate("k", 20).value == 126
    assert not probe.at(4)
    assert probe.available_properties() == ["k"]


def test_li_tables3_4_both_endpoints_no_interpolating_strength():
    for label, a, b in (("ab", 638, 567), ("st", 570, 507), ("stda", 1229, 1025)):
        m = osl.get(f"study:li24-in718-{label}")
        assert list(m.sigma_y([298.15, 923.15], units="MPa")) == pytest.approx([a, b])
        assert not m.at(600)
        s = m.statistics("sigma_y", 923.15, units="MPa")
        assert s["n"] == 3 and s["sample_sd"] is None and s["uncertainty"] > 0
    assert m.identity.steps[-1].duration_s is None


def test_sadek_ht3_gap_and_lim_unit_conflict():
    a = osl.get("study:sadek26-in625-ht3-xy")
    assert a.estimate("sigma_uts", 973.15, units="MPa").value == 480
    assert not a.at(773.15) and not a.at(813.15)
    assert [s.operation for s in a.identity.steps] == ["stress relief", "HIP"]
    b = osl.get("study:lim25-316l-sr-45")
    assert b.nominal("sigma_uts", units="MPa")["value"] == 579
    assert b.identity.held == 1 and not b.at(873.15)
    with pytest.raises(osl.NoEstimateError):
        b.nominal("sigma_y")


def test_6061_supplier_typicals_limits_and_certificate_values():
    x = osl.get("6061-T6", process="extruded", manufacturer="Hydro")
    stretch = osl.get("6061-T6511", manufacturer="Hydro")
    assert x.id != stretch.id and x.k(298.15) == stretch.k(298.15) == 167
    assert x.identity.steps != stretch.identity.steps
    annealed = osl.get("6061-O", process="extruded")
    assert annealed.k(298.15) == 180 and annealed.identity.limits[0].side == "maximum"
    assert annealed.identity.limits[0].value == 110
    assert "sigma_y" not in annealed.identity.nominal_properties
    assert osl.get("6061-T4", manufacturer="Hydro").k(298.15) == 155
    sheet = osl.get("study:kaiser-sheet-6061")
    assert sheet.rho(293.15) == 2700
    assert sheet.cp(373.15) == 896
    assert sheet.identity.transitions[0].minimum_K == 855.15
    assert not sheet.at(310)
    for t in ("T6", "T651"):
        m = osl.get("6061-" + t, process="rolled", manufacturer="Kaiser Aluminum")
        assert m.nominal("shear_strength", units="MPa")["value"] == 207
        assert m.nominal("brinell_hardness")["value"] == 95
    for src, number, uts, ys, elong in (
        ("sapa", 62780, 43, 40, 11.7),
        ("sapa", 68163, 43.5, 40.6, 16.6),
        ("alcoa", 69051, 59.1, 54.8, 10.5),
    ):
        m = osl.get(f"study:{src}-6061-t6511-{number}")
        assert not m.at(298.15)
        for k, value, unit in (
            ("sigma_uts", uts, "ksi"),
            ("sigma_y", ys, "ksi"),
            ("elongation", elong, "%"),
        ):
            assert m.nominal(k, units=unit)["value"] == pytest.approx(value)


def test_replicates_preserve_inputs_not_inferred_populations():
    m = osl.get("obs:ht-hr-tension")
    s = m.statistics("sigma_y", 873.15, units="MPa")
    values = [r.value for r in m.estimate("sigma_y", 873.15).records()]
    assert s["n"] == len(values) == 3
    assert s["mean"] == statistics.mean(values) and s["minimum"] == min(values)
    assert s["sample_sd"] == pytest.approx(statistics.stdev(values))
    assert s["confidence_interval"] is None
    assert m.statistics("sigma_y", 923.15)["n"] == 1
    assert m.statistics("sigma_y", 923.15)["sample_sd"] is None
    assert osl.get("obs:aa-adams-ram-zx").statistics("E", 20)["n"] == 5
    ring = osl.get("obs:cv-ring")
    assert ring.sigma_uts(UREG.Quantity(-423, "degF")) > 0
    with pytest.raises(osl.NoEstimateError):
        ring.sigma_y(UREG.Quantity(-423, "degF"))
    assert not any(r.held for r in ring.observations())


def test_compression_and_dynamic_modulus_are_separate_keys():
    bd = osl.get("obs:ni-625-b3-bd")
    assert bd.compressive_yield(298, units="MPa") == 750
    with pytest.raises(osl.NoEstimateError):
        bd.sigma_y(298)
    dynamic = osl.get("obs:lt-in718-hot-rolled")
    assert {"E_dynamic", "G_dynamic", "M_dynamic", "nu_dynamic"} <= set(
        dynamic.available_properties()
    )
    assert not {"E", "G", "nu"} & set(dynamic.available_properties())


def test_pintsuk_low_temperature_extension_and_interlaboratory_averages():
    arcs = osl.get("study:pintsuk10-arcs")
    ic = osl.get("study:pintsuk10-ic")
    assert arcs.identity.steps == ic.identity.steps
    assert [s.duration_s for s in ic.identity.steps] == [1200, 7200]
    assert ic.identity.manufacturer == "Zollern/Laucherthal"
    with pytest.raises(osl.NoEstimateError):
        arcs.estimate("alpha_mean", math.nextafter(93.15, 0))
    for t, cte in ((-180, 14.1), (-150, 14.9), (-100, 15.4), (-50, 15.9), (0, 16.4)):
        r = arcs.estimate("eps_th", UREG.Quantity(t, "degC"), units="ppm")
        assert r.value == pytest.approx(cte * (t - 20))
        assert r.reference_K == 293.15 and r.input_basis == ("derived",)
    for m in (ic, arcs):
        with pytest.raises(osl.NoEstimateError):
            m.estimate("eps_th", 293.15)
        assert not m.check_coverage((93.15, 723.15), ["eps_th"])["supported"]
    for t, m in ((109.4, arcs), (415.2, ic)):
        r = m.estimate("eps_th", t)
        assert r.method == "secant"
        assert r.value == pytest.approx(
            m.estimate("alpha_mean", t).value * (t - 293.15)
        )
    assert ic.estimate("k", 373.15).value == 362
    assert ic.estimate("cp", 773.15).value == 441
    assert ic.estimate("rho", 373.15).value == pytest.approx(8856)
    assert ic.estimate("diffusivity", 773.15, units="mm^2/s").value == pytest.approx(
        92.4
    )
    s = ic.statistics("alpha_mean", 373.15, units="ppm/K")
    assert s["uncertainty"] == pytest.approx(0.9)
    assert "standard deviation" in s["uncertainty_kind"]
    assert not ic.check_coverage((373.15, 773.15), ["alpha_mean"])["supported"]
    result = ic.check_coverage((373.15, 773.15), ["k", "rho", "cp", "diffusivity"])
    assert result["supported"] and result["analyses"]["transient_thermal"]["supported"]
    for t in (373.15, 473.15, 573.15, 673.15, 773.15):
        # Fig. 9a is the authors' aggregate, not a new product of rounded panel readings.
        assert ic.estimate("k", t).value == pytest.approx(
            math.prod(ic.estimate(k, t).value for k in ("cp", "rho", "diffusivity")),
            rel=0.01,
        )


def test_georgia_tech_625_does_not_create_a_density_curve():
    m = osl.get("study:gen3csp-in625")
    assert m.identity.route == m.identity.treatment == "unspecified"
    assert m.estimate("cp", 533.15).value == pytest.approx(452.253347195962)
    q = m.statistics("cp", 533.15)
    assert q["uncertainty"] == pytest.approx(27.6964726249)
    assert q["confidence_interval"] is None and "95%" in q["uncertainty_kind"]
    assert m.estimate("k", 1273.15).value == pytest.approx(28.0484737351)
    with pytest.raises(osl.NoEstimateError):
        m.estimate("rho", 533.15)
    with pytest.raises(osl.NoEstimateError):
        m.estimate("k", 873.15)
    result = m.check_coverage((533.15, 1273.15), ["k", "cp", "diffusivity"])
    assert len(result["common"]["points_K"]) == 20
    assert not result["supported"]
    for t in result["common"]["points_K"]:
        assert m.k(t) == pytest.approx(m.cp(t) * m.diffusivity(t) * 8440, rel=1e-13)


def test_hip_exclusion_and_figure_cell_order_in_process_trial():
    omitted = osl.get("study:cooper18-42-nw1-1")
    assert omitted.identity.treatment == "no_hip" and not osl.conditions(
        omitted.id, condition="hip"
    )
    assert omitted.nominal("sigma_uts", units="ksi")["value"] == pytest.approx(66.7)
    assert not omitted.available_properties()
    northeast = osl.get("study:cooper18-42-ne1-2")
    assert northeast.nominal("elongation", units="%")["value"] == pytest.approx(15.3)
    assert "speed_mm_s" not in dict(northeast.identity.parameters)
    assert not osl.conditions(northeast.id, parameters={"speed_mm_s": "925"})
    assert osl.get("study:cooper18-42-ne2-2").nominal("elongation")[
        "value"
    ] == pytest.approx(0.214)
    assert osl.get("study:cooper18-42-e-1").nominal("elongation")["value"] == 0
    with pytest.raises(osl.NoEstimateError):
        osl.get("study:cooper18-42-se2-1").nominal("elongation")
    assert len(osl.conditions(source="cooper18", condition="hip")) == 24


def test_hip_ded_extensometer_exclusion_and_orientation():
    x = osl.get("study:landes20-42-x")
    z = osl.get("study:landes20-42-z")
    assert x.identity.route == z.identity.route == "DED"
    assert x.nominal("E")["evidence"][0]["n"] == 3
    assert x.nominal("sigma_uts")["evidence"][0]["n"] == 5
    assert z.nominal("E")["evidence"][0]["n"] == 5
    assert x.nominal("E")["value"] == pytest.approx(121.07e9)
    assert z.nominal("E")["value"] == pytest.approx(129.98e9)
    assert z.nominal("E")["evidence"][0]["uncertainty_SI"] == pytest.approx(17.58e9)
    assert not z.check_coverage((298.15, 298.15), ["E"])["supported"]


def test_published_fatigue_endpoints_are_separate_from_life_models():
    m = osl.get("study:demeneghi24-42-lcf-0p7")
    label = "fatigue_cycles"
    assert dict(m.identity.parameters)["strain_label"] == "0.7%"
    assert "unresolved" in dict(m.identity.parameters)["strain_convention"]
    a = m.statistics(label, UREG.Quantity(-195, "degC"))
    assert a["value"] == m.value(label, 78.15) == 7442
    assert a["uncertainty"] == 3471 and a["n"] == 3 and a["sample_sd"] is None
    assert m.estimate(label, 1073.15).value == 1793
    for t in (math.nextafter(78.15, 0), math.nextafter(78.15, 100), 294.15):
        with pytest.raises(osl.NoEstimateError):
            m.value(label, t)
    r = m.check_coverage((78.15, 78.15), [label])
    assert r["supported"] and not r["analyses"]["fatigue"]["supported"]
    assert not m.fatigue_tests()  # The source is a group summary, not 54 specimen rows.
    other = osl.get("study:demeneghi24-42-lcf-2p0")
    assert other.estimate(label, 78.15).value == 280
    assert other.id != m.id and other.revision != m.revision
    with pytest.raises(ValueError):
        osl.table(label, [300, 400], [1000, 100], method="linear")
    reuse = osl.get("study:barnes22-42-lcf-9")
    assert reuse.nominal(label)["value"] == 2389
    assert not reuse.available_properties() and not osl.conditions(
        "study:barnes22-42-lcf-10"
    )


def test_welds_are_specific_and_do_not_supply_a_proof_strength():
    weld = osl.get("study:weeks22-316l-w1")
    assert weld.identity.route == "welded"
    assert weld.value("stress_at_005", 4, units="MPa") == 663
    assert weld.value("elongation", 4, units="%") == pytest.approx(16.7)
    assert weld.E(4, units="GPa") == pytest.approx(187)
    stats = weld.statistics(
        "E", 4, units="GPa", confidence=0.95, assume_iid_normal=True
    )
    assert stats["n"] == 2 and stats["specimen_ids"] == ["W1T5", "W1T6"]
    assert stats["mean"] == pytest.approx(186.5) and stats["value"] == pytest.approx(
        187
    )
    assert stats["sample_sd"] == pytest.approx(statistics.stdev((185, 188)))
    assert stats["uncertainty"] is None
    assert weld.statistics("sigma_uts", 77, units="MPa")["minimum"] == pytest.approx(
        1067
    )
    assert (
        osl.get("study:weeks22-316l-w2").value("stress_at_005", 4, units="MPa") == 646
    )
    for key in ("sigma_y", "sigma_y_02"):
        with pytest.raises(osl.NoEstimateError):
            weld.value(key, 77)
    with pytest.raises(osl.NoEstimateError):
        weld.E(4.2)
    assert len(osl.conditions("SS316L", process="welded", source="weeks22")) == 4


def test_316l_treatment_and_total_vs_uniform_elongation():
    ab = osl.get("study:bidulsky20-316l-ab")
    sr = osl.get("study:bidulsky20-316l-sr")
    assert sr.identity.steps[0].temperature_K == 673.15
    assert ab.value("uniform_elongation", 298) == pytest.approx(0.04)
    assert ab.value("elongation", 298) == pytest.approx(0.35)
    assert sr.value("elongation", 298) == pytest.approx(0.18)
    assert sr.sigma_y(4.2, units="MPa") == 805 and ab.sigma_y(4.2, units="MPa") == 802
    assert sr.statistics("sigma_uts", 77, units="MPa")["uncertainty"] == pytest.approx(
        29.3
    )
    assert sr.statistics("sigma_y", 77)["n"] is None
    assert not sr.check_coverage((4.2, 298), ["sigma_y"])["supported"]
    for t in (4, 78, 298.15):
        with pytest.raises(osl.NoEstimateError):
            sr.sigma_y(t)
    with pytest.raises(osl.NoEstimateError, match="0.2%"):
        sr.sigma_y_02(77)
    assert not osl.conditions("SS316L", source="bidulsky20", property="sigma_y_02")
    r = sr.check_coverage((77, 77), ["sigma_y", "sigma_y_02"])
    assert r["properties"]["sigma_y_02"]["reasons"] == ["offset_not_confirmed"]
    assert not r["analyses"]["yield_02"]["supported"]


@pytest.mark.filterwarnings(
    "ignore:.*approximate chart readings.*:opensolids.EstimateWarning"
)
def test_confirmed_offset_view_does_not_create_new_yield_data():
    m = osl.get("obs:lt-in718-ams5663-20k")
    assert m.sigma_y_02(20, units="MPa") == pytest.approx(1432)
    assert (
        m.estimate("sigma_y", 20).dataset_hash
        == m.estimate("sigma_y_02", 20).dataset_hash
    )
    assert m.observations("sigma_y_02") == m.observations("sigma_y")
    assert m.check_coverage((20, 20), ["sigma_y_02"])["analyses"]["yield_02"][
        "supported"
    ]
    assert m.identity in osl.conditions("IN718", property="sigma_y_02")
    for c in osl.conditions(property="sigma_y_02"):
        m = osl.get(c.id)
        for d in m.datasets:
            if "sigma_y_02" in d.selection_keys:
                assert d.key == "sigma_y"
                for t in d.temperatures:
                    assert m.sigma_y_02(t) == m.sigma_y(t)
                    assert m.curve("sigma_y_02")(t) == m.sigma_y(t)


def test_625_rod_scope_and_missing_927_celsius_transport():
    rod = osl.get("table:special-metals-625")
    other = osl.get("study:special-metals-625-rod-annealed")
    assert rod.value("nu_dynamic", 294.15) == 0.312
    assert other.value("nu_dynamic", 294.15) == 0.278
    assert rod.value("G_dynamic", 589.15, units="GPa") == pytest.approx(71.7)
    assert not rod.check_coverage((300, 500), ["E_dynamic", "nu_dynamic"])["analyses"][
        "linear_elastic"
    ]["supported"]
    with pytest.raises(osl.NoEstimateError):
        rod.E(294.15)
    m = osl.get("study:special-metals-625-anneal2100")
    assert m.k(116.15) == 7.2 and m.k(1255.15) == 25.2
    for t in [1144.16, 1200.15, 1255.14]:
        with pytest.raises(osl.NoEstimateError):
            m.k(t)
        with pytest.raises(osl.NoEstimateError):
            m.value("electrical_resistivity", t)
    with pytest.raises(osl.NoEstimateError):
        m.conductivity_integral(1100, 1255.15)
    assert m.check_coverage((116.15, 1255.15), ["k"])["common"]["points_K"] == [1255.15]
    assert m.k(UREG.Quantity(-157, "degC")) == 7.2
    with pytest.raises(osl.NoEstimateError):
        m.cp(600)
    grade = osl.get("table:special-metals-625-nominal")
    assert grade.cp(1200.15) == pytest.approx(632.5, abs=0.2)
    assert grade.nominal("rho")["value"] == pytest.approx(8440)
    with pytest.raises(osl.NoEstimateError):
        grade.rho(298.15)


def test_nickel_supplier_expansion_and_transport_are_distinct():
    for grade in ("625", "718"):
        m = osl.get(f"study:special-metals-{grade}-expansion")
        r = m.estimate("alpha_mean", UREG.Quantity(200, "degF"), units="ppm/K")
        assert r.value == pytest.approx((7.1 if grade == "625" else 7.31) * 1.8)
        for t in (447, 469.8, 810):
            assert m.thermal_strain(t) == pytest.approx(
                m.value("alpha_mean", t) * (t - 294.2611111111111), rel=2e-14
            )
        with pytest.raises(osl.NoEstimateError):
            m.k(450)
        with pytest.raises(osl.NoEstimateError):
            m.thermal_strain(UREG.Quantity(-320, "degF"))
    a = osl.get("study:special-metals-718-ann1800")
    b = osl.get("study:special-metals-718-aged1800")
    t = UREG.Quantity(70, "degF")
    assert a.k(t) == pytest.approx(77 * 0.14422790901137)
    assert b.k(t) == pytest.approx(79 * 0.14422790901137)
    assert b.identity.steps[-1].duration_s is None
    assert "18 h total" in b.identity.steps[-1].details
    with pytest.raises(osl.NoEstimateError):
        b.thermal_strain(500)
    flat = osl.get("study:special-metals-718-flat")
    assert flat.value("E_dynamic", t, units="Mpsi") == pytest.approx(29)
    sheet = osl.get("study:special-metals-718-sheet")
    for k in ("E", "E_dynamic", "G", "nu"):
        with pytest.raises(osl.NoEstimateError):
            sheet.value(k, t)
    assert sheet.value("G_unspecified", t, units="Mpsi") == pytest.approx(11.6)


def test_foreign_temperature_setpoints_and_aging_history():
    f = osl.get("study:special-metals-718-forging-1800")
    other = osl.get("study:special-metals-718-forging-1950")
    cold = UREG.Quantity(-423, "degF")
    assert f.sigma_y_02(cold, units="ksi") == pytest.approx(194.9)
    assert other.sigma_y_02(cold, units="ksi") == pytest.approx(186.8)
    assert f.identity.steps[0].duration_s == 2700
    assert f.nominal("sigma_y_02", units="ksi")["value"] == pytest.approx(165.9)
    for t in [20, 298.15, UREG.Quantity(math.nextafter(-423, -500), "degF")]:
        with pytest.raises(osl.NoEstimateError):
            f.sigma_y_02(t)
    sheet = osl.get("study:special-metals-718-reduced-a")
    exposed = osl.get("study:special-metals-718-reduced-a-exposed")
    assert exposed.identity.steps[-1].duration_s == 3600000
    assert exposed.sigma_y_02(UREG.Quantity(650, "degF"), units="ksi") == pytest.approx(
        182
    )
    assert sheet.sigma_y_02(UREG.Quantity(650, "degF"), units="ksi") == pytest.approx(
        179
    )
    with pytest.raises(osl.NoEstimateError):
        sheet.sigma_y_02(UREG.Quantity(800, "degF"))
    for direction, ksi in (("l", 269), ("t", 251)):
        m = osl.get("study:special-metals-718-h3-30-" + direction)
        assert m.sigma_y(cold, units="ksi") == pytest.approx(ksi)
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y_02(cold)
    for suffix, temp, stress in (
        ("1200", 649, 734.3),
        ("1400", 760, 544.7),
        ("1600", 871, 275.8),
    ):
        m = osl.get("study:special-metals-625-bar-" + suffix)
        assert m.sigma_y_02(UREG.Quantity(temp, "degC"), units="MPa") == pytest.approx(
            stress
        )
        assert m.identity.steps[-1].duration_s == 7200000
        assert (
            len(m.check_coverage((298, 1200), ["sigma_y_02"])["common"]["points_K"])
            == 1
        )


def test_niu_same_batch_new_temperatures_preserve_original_rows():
    for suffix, gpa, elong, iacs in (("l", 123, 0.09, 322.8), ("s", 129, 0.106, 306)):
        m = osl.get("obs:lt-cucrzr-ccz" + suffix)
        assert m.E(295, units="GPa") == pytest.approx(gpa)
        assert m.estimate("E", 77).records()[0].condition_id == m.id[4:]
        assert not m.estimate("E", 295).records()
        assert m.estimate("E", 295).evidence[0].locator.endswith("295 K")
        assert m.value("elongation", 295) == pytest.approx(elong)
        assert m.value("electrical_conductivity", 77) == pytest.approx(iacs * 580000)
        assert (
            m.estimate("electrical_conductivity", 77).evidence[0].original_unit
            == "% IACS"
        )
        assert not m.check_coverage((77, 295), ["E"])["supported"]
        with pytest.raises(osl.NoEstimateError):
            m.E(145)
        with pytest.raises(osl.NoEstimateError):
            m.k(77)


def test_srm1155a_is_not_a_316_or_316l_alias():
    items = osl.conditions("NIST 1155a")
    assert len(items) == 3 and all(r.family == "Steel" for r in items)
    assert not set(items).intersection(osl.conditions("SS316L"))
    assert not set(items).intersection(osl.conditions("SS316"))
    pulse = osl.get("study:pichler20-srm1155a-pulse")
    r = pulse.check_coverage((1400, 2250), ["enthalpy", "cp", "electrical_resistivity"])
    assert r["common"]["intervals_K"] == [[1400, 1675], [1708, 2250]]
    assert not r["supported"]
    assert pulse.nominal("latent_heat")["value"] == 290000
    for t in (math.nextafter(1675, 1700), 1700, math.nextafter(1708, 1700)):
        assert not pulse.at(t)
    for key in ("rho", "latent_heat", "enthalpy"):
        with pytest.raises(osl.NoEstimateError):
            pulse.value(key, 1700)
    with pytest.raises(osl.NoEstimateError):
        pulse.enthalpy(1800, reference_K=1600)
    with pytest.raises(osl.NoEstimateError):
        pulse.rho(1800)
    assert pulse.identity.held == 1 and "liquid" in pulse.identity.details.lower()
    for t, slope in [(1470, 714), (1850, 847)]:
        assert pulse.cp(t) == pytest.approx(slope)
        assert pulse.derivative("enthalpy", t) == pytest.approx(slope)
        assert pulse.enthalpy(t + 40, reference_K=t) == pytest.approx(40 * slope)
        assert pulse.estimate("enthalpy", t).reference_K == 298
    assert pulse.rho(500) == 7770
    stats = pulse.statistics("rho", 500, units="g/cm^3")
    assert stats["uncertainty"] == pytest.approx(7.770 * 0.025)
    assert stats["relative_uncertainty"] == 0.025 and "k=2" in stats["uncertainty_kind"]
    with pytest.raises(osl.NoEstimateError):
        pulse.statistics("rho", 500, confidence=0.95, assume_iid_normal=True)
    assert r["properties"]["enthalpy"]["has_reported_uncertainty"]
    dsc = osl.get("study:pichler20-srm1155a-dsc")
    assert dsc.cp(473) == 528 and dsc.cp(1253) == 624
    assert dsc.statistics("cp", 473)["uncertainty"] == 11
    assert dsc.statistics("cp", 500)["uncertainty"] is None
    assert dsc.value("enthalpy", 1000) == pytest.approx(391600)
    assert dsc.enthalpy(493, reference_K=473) == pytest.approx(10570)
    with pytest.raises(osl.NoEstimateError):
        dsc.value("enthalpy", 473)


def test_alsi10mg_hip_in_situ_and_screening_use_distinct_protocols():
    screen = osl.get("study:naeem25-hip-3")
    m = osl.get("study:naeem25-hip-insitu")
    assert m.identity.steps == screen.identity.steps
    assert screen.nominal("sigma_uts", units="MPa")["value"] == 179
    assert not screen.available_properties()
    assert m.sigma_uts(293, units="MPa") == 160 and m.sigma_uts(15, units="MPa") == 395
    assert m.E(15, units="GPa") == pytest.approx(89)
    assert (
        m.value("uniform_elongation", 15) == 0.25 and m.value("elongation", 15) == 0.254
    )
    assert not m.check_coverage((15, 293), ["sigma_y", "E"])["supported"]
    assert not m.at(77) and not m.at(293.15)
    with pytest.raises(osl.NoEstimateError):
        m.sigma_y_02(15)
    with pytest.raises(osl.AmbiguousMaterialError):
        osl.get(
            "AlSi10Mg", process="LPBF", condition="hip", parameters={"power_W": "275"}
        )
    assert len(osl.conditions("Al10SiMg")) == 5


def test_alsi10mg_cooling_and_hardness_load_are_retained():
    ab = osl.get("study:ruzickova22-alsi-ab")
    fc = osl.get("study:ruzickova22-alsi-p")
    wq = osl.get("study:ruzickova22-alsi-e")
    assert (
        ab.identity.held == 1
        and not ab.identity.steps
        and "machined" in ab.identity.surface
    )
    with pytest.raises(osl.NoEstimateError):
        ab.nominal("sigma_uts")
    assert (
        fc.identity.steps[0].temperature_K
        == wq.identity.steps[0].temperature_K
        == 573.15
    )
    assert fc.identity.steps[0].cooling != wq.identity.steps[0].cooling
    assert (
        fc.nominal("sigma_uts")["value"] == 296e6
        and wq.nominal("sigma_uts")["value"] == 354e6
    )
    result = wq.nominal("vickers_hardness")
    assert result["value"] == pytest.approx(102 * 9.80665e6)
    assert result["evidence"][0]["original_unit"] == "HV10"
    assert not wq.at(298.15)


def test_two_emissivity_measurands_stay_separate_from_each_other_and_bulk_properties():
    # Distinct same-batch deposited surfaces and distinct cast finishes.
    cases = osl.conditions("718", source="gabirondo25", property="emissivity")
    assert len(cases) == 4
    assert len({dict(c.parameters)["Sa_um"] for c in cases}) == 4
    for c in cases:
        m = osl.get(c.id)
        assert c.treatment == "unspecified" and c.surface
        assert m.available_properties() == ["emissivity"]
        v = m.estimate("emissivity", UREG.Quantity(900, "degC"))
        assert 0 < v.value <= 1 and v.evidence[0].reading_allowance
        assert v.evidence[0].specimen_id == dict(c.parameters)["specimen"]
        with pytest.raises(osl.NoEstimateError):
            m.estimate("emissivity_ir", 1173.15)
        with pytest.raises(osl.NoEstimateError):
            m.estimate("emissivity", UREG.Quantity(850, "degC"))
        if c.route == "cast":
            with pytest.raises(osl.NoEstimateError):
                m.estimate("emissivity", 373.15)
        else:
            assert c.process == "AM" and m.estimate("emissivity", 373.15).value > 0
    mac = osl.get("study:gabirondo25-718-mac")
    assert mac.statistics("emissivity", 673.15)["uncertainty"] is None


def test_cucrzr_ir_duplicate_markers_do_not_collapse_to_a_single_value():
    all_rows = []
    for history, total, ambiguous in [
        ("beam1", 32, 558.15),
        ("beam2", 16, 429.15),
        ("plate", 8, None),
    ]:
        m = osl.get("obs:song26-cucrzr-" + history)
        assert "polished" in m.identity.surface
        assert (history == "beam2") == bool(m.identity.prior_exposure)
        assert m.identity.treatment == "unspecified"
        records = m.observations("emissivity_ir")
        assert len(records) == total
        all_rows.extend(records)
        if ambiguous:
            assert len([p for p in records if p.T_K == ambiguous]) == 2
            with pytest.raises(osl.NoEstimateError):
                m.value("emissivity_ir", ambiguous)
        for row in records:
            if row.T_K != ambiguous:
                r = m.estimate("emissivity_ir", row.T_K)
                assert r.value == row.value and r.records()[0].row_id == row.row_id
                assert row.uncertainty_SI == r.evidence[0].uncertainty_SI
                assert r.method == "point" and r.evidence[0].reading_allowance
                with pytest.raises(osl.NoEstimateError):
                    m.value("emissivity", row.T_K)
    assert len({r.row_id for r in all_rows}) == 56
    assert sum(r.history["temperature_half_bar_K"] is None for r in all_rows) == 6


def test_dlr_panel_targets_have_no_equivalent_isothermal_life():
    for name, count, flow in [("cucrzr", 645, 28), ("cu-hcp", 151, 36.5)]:
        m = osl.get("obs:kringe23-" + name)
        (case,) = m.fatigue_tests()
        assert case.cycles == count and case.event_observed and not case.right_censored
        assert (
            case.temperature_K is None
            and case.ratio is None
            and case.specimen_id is None
        )
        assert case.stress_amplitude_Pa is case.strain_amplitude is None
        assert float(case.record().loading["nominal_flow_per_channel_g_per_s"]) == flow
        assert m.nominal("tmf_cycles")["value"] == count
        assert not m.fatigue_tests(800)
        with pytest.raises(osl.NoEstimateError):
            m.value("tmf_cycles", 800)
        assert not m.check_coverage((800, 800), ["fatigue"])["supported"]


def test_kasperovich_optimized_lpbf_no_ambient_or_orientation_averaging():
    conditions = osl.conditions("IN718", process="LPBF", source="kasperovich25")
    assert len(conditions) == 18 and len({c.steps for c in conditions}) == 6
    assert len({c.orientation for c in conditions}) == 3
    for c in conditions:
        m = osl.get(c.id)
        assert not m.available_properties()
        assert m.nominal("sigma_y")["evidence"][0]["n"] == 3
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y(298.15)
    hip = osl.get("study:kasperovich25-718-hip-da-90")
    assert [s.operation for s in hip.identity.steps] == ["HIP", "age", "age"]
    assert hip.identity.orientation == "vertical"
    assert hip.nominal("sigma_y", units="MPa")["value"] == 1167
    assert hip.nominal("E", units="GPa")["value"] == pytest.approx(179)
    assert (
        osl.get("study:kasperovich25-718-h-da-90").nominal("sigma_y")["evidence"][0][
            "uncertainty_SI"
        ]
        == 0
    )


def test_riso_unirradiated_control_sets_and_temperatures():
    pa = osl.get("study:singh04-cucrzr-pa")
    one = osl.get("study:singh04-cucrzr-ht1")
    four = osl.get("study:singh04-cucrzr-ht2")
    assert [x.duration_s for x in four.identity.steps] == [10800, 10800, 14400]
    assert one.identity.steps[-1].duration_s == 3600
    assert [m.estimate("sigma_y", 323.15).value for m in (pa, one, four)] == [
        292.5e6,
        200e6,
        170e6,
    ]
    stats = pa.statistics("sigma_uts", 573.15, units="MPa")
    assert (stats["n"], stats["minimum"], stats["maximum"]) == (3, 304, 328)
    assert stats["reported_statistic"] == "recomputed mean"
    assert {e.specimen_id for e in pa.estimate("sigma_y", 573.15).evidence} == {
        "1219",
        "1220",
        "1385",
    }
    for k, t in (
        ("sigma_y", 333.15),
        ("sigma_y_02", 323.15),
        ("fracture_toughness", 323.15),
    ):
        with pytest.raises(osl.NoEstimateError):
            pa.estimate(k, t)


def test_tube_position_and_exposure_are_part_of_identity():
    tubes = osl.conditions("CuCrZr", source="zhang26")
    assert len(tubes) == 43
    sample = osl.get(
        "CuCrZr",
        source="zhang26",
        parameters={"cycles": "1000", "axial": "Top", "radial": "Outer"},
    )
    assert sample.id == "study:zhang26-cucrzr-20-1000-top-outer"
    assert sample.identity.steps[-1].duration_s == 7200
    hardness = sample.nominal("vickers_hardness", units="kgf/mm^2")
    assert hardness["value"] == pytest.approx(77.4)
    assert hardness["evidence"][0]["n"] == 10
    with pytest.raises(osl.NoEstimateError):
        sample.estimate("vickers_hardness", 273)
    with pytest.raises(osl.NoEstimateError):
        sample.nominal("sigma_uts")
    tensile = osl.get("study:zhang26-cucrzr-20-1000-top-tensile")
    assert tensile.nominal("sigma_uts")["value"] == pytest.approx(266.4e6)
    assert all(
        "sigma_y" not in c.nominal_properties for c in tubes if "-23-300-" in c.id
    )


def test_cern_coupon_conditions_are_never_bulk_or_contact_values():
    joint = osl.get("CuCrZr / SS316L")
    assert joint.id == "study:pianese21-bond-316l"
    assert joint.identity.kind == "bonded_pair"
    assert joint.estimate("joint_k", 298.15).value == 38
    assert joint.nominal("joint_uts")["value"] == 359e6
    assert "360 MPa" in joint.nominal("joint_uts")["notes"]
    for key, t in [("joint_k", 299), ("contact_conductance", 298.15), ("k", 298.15)]:
        with pytest.raises(osl.NoEstimateError):
            joint.estimate(key, t)
    with pytest.raises(TypeError):
        joint.contact(298.15)
    assert not set(osl.conditions("CuCrZr")).intersection(
        osl.conditions(kind="bonded_pair")
    )
    copper = osl.get("study:pianese21-cucrzr-ph")
    assert copper.estimate("k", 310.65).value == 364.5
    assert copper.estimate("sigma_y", 473.15).value == 206e6
    assert copper.nominal("sigma_uts")["evidence"][0]["uncertainty_SI"] == 3e6
    for suffix, elec, hb in [
        ("hip", 41.7, 45),
        ("hip-sa", 25, 60),
        ("hip-saa", 51, 108),
    ]:
        after = osl.get(f"study:pianese21-cucrzr-{suffix}")
        assert after.nominal("electrical_conductivity")["value"] == elec * 1e6
        assert after.nominal("brinell_hardness")["value"] == hb
        with pytest.raises(osl.NoEstimateError):
            after.estimate("k", 298.15)


def test_heating_history_is_never_a_room_temperature_substitution():
    original = osl.get(
        "Cu-1.5Cr-0.5Zr", orientation="horizontal", condition="first_heating"
    )
    repeat = osl.get(
        "C-18150 Zeng", orientation="horizontal", condition="repeat_heating"
    )
    assert original.id == "study:zeng21-horizontal-run1"
    assert repeat.id == "study:zeng21-horizontal-run2"
    assert repeat.identity.steps[-1].temperature_K == 1273.15
    assert not set(osl.conditions("C18150")).intersection(
        osl.conditions("CuCrZr (Zeng)")
    )
    assert original.estimate("k", 298.15).value == 102
    r = repeat.estimate("k", 298.15)
    assert r.value == 269 and "chart estimate" in repr(r)
    assert r.input_basis == ("digitized_derived",)
    assert original.nominal("rho")["value"] == pytest.approx(8940)
    with pytest.raises(osl.NoEstimateError):
        repeat.nominal("rho")
    with pytest.raises(osl.NoEstimateError):
        repeat.estimate("k", 310)
    assert not repeat.check_coverage((298.15, 323.15), ["k"])["properties"]["k"][
        "supported"
    ]
    assert len(osl.conditions(source="zeng21", parameters={"run": "2"})) == 4
    aged = osl.get("study:zeng21-575-run1")
    assert aged.identity.steps[0].duration_s == 7200
    assert aged.estimate("diffusivity", 473.15).value == pytest.approx(91.5e-6)
    with pytest.raises(osl.NoEstimateError):
        aged.estimate("diffusivity", 573.15)


def test_consistency_of_directional_thermal_markers():
    # Independent check on the plotted product. The orientation densities are
    # unlocated inputs in the paper, never general-purpose density curves.
    for m in map(
        osl.get, ("study:zeng21-horizontal-run1", "study:zeng21-horizontal-run2")
    ):
        keys = ("diffusivity", "k", "cp")
        common = set.intersection(
            *(set(d.temperatures) for d in m.datasets if d.key in keys)
        )
        assert len(common) >= 5
        for t in common:
            a, k, cp = [m.estimate(key, t).value for key in keys]
            assert k == pytest.approx(a * 8940 * cp, rel=0.05)


@pytest.mark.parametrize(
    "weld,values",
    [
        ("w2", (228.13, 243.67, 238.23, 224.73)),
        ("w3", (213.77, 189.07, 168.93, 232.10)),
    ],
)
def test_qualified_fracture_is_separate_from_provisional_j_and_stress_intensity(
    weld, values
):
    m = osl.get(f"study:benzing23-316l-{weld}-nq")
    r = m.estimate("J_Ic", 77, units="kJ/m^2")
    assert r.value == pytest.approx(statistics.mean(values))
    assert r.doi.endswith("2230-upd1")
    assert m.identity.orientation == "NQ" and m.identity.treatment == "as_welded"
    assert [e.specimen_id for e in r.evidence] == [
        weld.upper() + "-F" + str(i) for i in (8, 9, 11, 12)
    ]
    assert m.statistics("J_Ic", 77)["n"] == 4
    with pytest.raises(osl.NoEstimateError, match="random sample"):
        m.statistics("J_Ic", 77, confidence=0.95, assume_iid_normal=True)
    for key, t in (("J_Ic", 4), ("fracture_toughness", 77), ("E", 77)):
        with pytest.raises(osl.NoEstimateError):
            m.estimate(key, t)
    with pytest.raises(osl.NoEstimateError):
        osl.get(f"study:weeks22-316l-{weld}").estimate("J_Ic", 77)
    assert not osl.conditions("SS316L", property="J_Ic", temperature_range=(4, 77))


def test_lens_bimetallic_specimens_and_calibration_rods_are_unlocated():
    pair = osl.get("IN718 / GRCop-84", condition="as_built")
    cycled = osl.get("IN718 / GRCop-84", condition="thermally_cycled")
    assert (
        cycled.identity.process == "AM"
        and dict(cycled.identity.parameters)["cycles"] == "10"
    )
    assert pair.nominal("joint_shear")["value"] == 220e6
    assert cycled.nominal("joint_shear")["value"] == 231e6
    assert cycled.nominal("joint_compressive_yield")["value"] == 337e6
    assert cycled.nominal("joint_E_compression")["evidence"][0]["n"] == 3
    assert cycled.identity.steps[0].temperature_K == 773.15
    assert not cycled.identity.properties
    with pytest.raises(osl.NoEstimateError):
        cycled.estimate("joint_shear", 773.15)
    with pytest.raises(osl.NoEstimateError):
        cycled.nominal("shear_strength")
    control = osl.get("study:onuike19-lens-84")
    assert control.identity.treatment == "unspecified"
    assert control.nominal("compressive_yield")["value"] == 162e6
    with pytest.raises(osl.NoEstimateError):
        control.nominal("E")
    rod = osl.get("study:onuike19-rod-6061")
    assert rod.identity.kind == "calibration" and rod.identity.temper == "T6"
    assert rod.nominal("shear_strength")["value"] == 226e6


def test_ellis_extrusion_consolidation_cycle_and_uts_gaps():
    from scipy.stats import t as student

    extruded, hip, hot, both = (
        osl.get("study:ellis12-84-" + state)
        for state in ("extruded", "hip", "extruded-935", "hip-935")
    )
    assert extruded.identity.sources == ("ellis12", "ellis00")
    assert hot.identity.steps[-4].duration_s == 22.5 * 60
    assert hot.identity.steps[-4].temperature_K == 1208.15
    assert both.identity.steps[0].duration_s == 14400
    assert both.identity.steps[0].temperature_K == 1227.15
    assert hip.identity.steps == both.identity.steps[:1]
    for m in (hip, hot, both):
        with pytest.raises(osl.NoEstimateError):
            m.k(300)
    for m in (hip, both):
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y_02(77)
    with pytest.raises(osl.NoEstimateError):
        both.sigma_uts(475)
    assert "7b" in both.identity.details
    for m, mpa, df, se in (
        (extruded, 225.6088, 31, 10.92),
        (hip, 162.27, 19, 9.50),
        (hot, 198.9967, 31, 12.91),
        (both, 156.14, 19, 11.19),
    ):
        y = m.estimate("sigma_y_02", 300, units="MPa")
        assert y.value == pytest.approx(mpa)
        assert y.value * 1e6 == pytest.approx(m.sigma_y(300))
        assert y.lower_95 == pytest.approx(mpa - se * student.ppf(0.95, df))
        assert m.statistics("sigma_y", 300)["lower_95"] == pytest.approx(
            y.lower_95 * 1e6
        )
        assert y.relative_uncertainty is None
        assert osl.restore(m.snapshot()).datasets == m.datasets
        with pytest.raises(osl.NoEstimateError):
            m.statistics("sigma_y", 300, confidence=0.95, assume_iid_normal=True)
    for m, left, right in [(extruded, 785, 937), (hot, 770, 967)]:
        report = m.check_coverage((80, 1000), ["sigma_y_02", "sigma_uts"])
        assert not report["supported"] and report["analyses"]["yield_02"]["supported"]
        assert report["common"]["intervals_K"] == [[80, left], [right, 1000]]
        assert report["properties"]["sigma_uts"]["internal_gaps_K"]
        for t in [left, right]:
            assert m.sigma_y_02(t) < m.sigma_uts(t)
        for t in [math.nextafter(left, math.inf), 800, math.nextafter(right, 0)]:
            with pytest.raises(osl.NoEstimateError):
                m.sigma_uts(t)
            assert "sigma_uts" not in m.at(t)
        with pytest.raises(osl.NoEstimateError):
            m.curve("sigma_uts").integral(700, 1000)
        assert m.sigma_y_02(20.15) > 250e6
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y_02(20)
    assert hip.statistics("elongation", 1073)["lower_95"] < 0
    assert hip.value("elongation", 1073) > 0


def test_ellis_thermal_regressions_and_one_sided_limits():
    m = osl.get("study:ellis12-84-extruded")
    t = 500
    x = math.log(t)
    assert m.k(t) == pytest.approx(6893 - 3466 * x + 599.5 * x * x - 34.18 * x**3)
    assert m.estimate("k", t).lower_95 == pytest.approx(m.k(t) - 1.860 * 6.633)
    k = m.statistics("k", t)
    assert k["confidence_interval"] is None and not k["design_allowable"]
    assert k["uncertainty"] is None and "One-sided" in k["lower_95_kind"]
    assert m.cp(t) == pytest.approx(
        253.9 + 0.6563 * t - 0.0008903 * t * t + 4.292e-7 * t**3
    )
    err = math.hypot(3.827, 21.08 - 0.09165 * t + 0.0001433 * t**2 - 6.392e-8 * t**3)
    assert m.estimate("cp", t).lower_95 == pytest.approx(m.cp(t) - 1.86 * err)
    assert m.diffusivity(t) == pytest.approx(
        (0.8726 - 0.000191 * t + 4.153e-7 * t * t - 3.588e-10 * t**3) / 10000
    )
    assert m.estimate("diffusivity", t).lower_95 == pytest.approx(
        m.diffusivity(t)
        - 1.796 * math.hypot(0.002392, 0.006654 + 0.000002660 * t) * 1e-4
    )
    assert m.value("electrical_resistivity", 400) == pytest.approx(
        (0.00857 * 400 - 0.0717) * 1e-8
    )

    def length(k):
        return 1 + (0.0002265 * k**1.285 - 0.3287) / 100

    assert m.eps_th(293) == 0
    assert m.eps_th(t) == pytest.approx(length(t) / length(293) - 1)
    assert m.thermal_strain(750, reference_K=80) == pytest.approx(
        length(750) / length(80) - 1
    )
    assert m.estimate("eps_th", t).lower_95 is None
    for key, low, high in (
        ("eps_th", 70, 1273),
        ("k", 83, 1173),
        ("cp", 180, 1173),
        ("diffusivity", 300, 1173),
        ("electrical_resistivity", 83, 473),
    ):
        for temp in (math.nextafter(low, 0), math.nextafter(high, math.inf)):
            with pytest.raises(osl.NoEstimateError):
                m.value(key, temp)
    d = next(d for d in m.datasets if d.key == "sigma_y")
    with pytest.raises(osl.DataIntegrityError):
        replace(d, temperatures=(1.0, 1200.0))
    with pytest.raises(osl.DataIntegrityError):
        replace(d, coefficients=(1.0, 2.0, 3.0))


def test_vtt_controls_preserve_heat_and_orientation():
    m = osl.get("study:tahtinen98-cucrzr-f")
    assert m.identity.orientation == "TL"
    assert [s.temperature_K for s in m.identity.steps] == [1233.15, 733.15]
    assert m.sigma_y_02([295.15, 473.15, 623.15], units="MPa").tolist() == [
        265,
        223,
        213,
    ]
    assert m.value("elongation", 473.15) == pytest.approx(0.186)
    assert m.value("uniform_elongation", 473.15) == pytest.approx(0.175)
    with pytest.raises(osl.NoEstimateError):
        m.sigma_uts(298.15)


def test_tmf_inputs_are_explicit_and_cannot_represent_proof_stress():
    m = osl.get("study:thiede19-cucrzr-tmf")
    assert m.identity.kind == "model"
    keys = ["k", "rho", "cp", "E", "nu", "eps_th"]
    report = m.check_coverage((300, 1000), keys)
    assert report["supported"] and report["common"]["model_inputs"] == keys
    assert report["analyses"]["thermoelastic"]["model_inputs"] == ["E", "nu", "eps_th"]
    assert not report["analyses"]["yield"]["supported"]
    assert not report["analyses"]["yield_02"]["supported"]
    assert report["properties"]["nu"]["basis"] == ["constant_model"]
    assert report["properties"]["k"]["simulation_input"]
    assert m.estimate("E", 800).value == pytest.approx(96.25e9)
    assert m.estimate("eps_th", 450).value == pytest.approx(
        (16.8157 + 0.75 * (17.1470 - 16.8157)) * 1e-6 * (450 - 293.15)
    )
    assert m.estimate("sigma_y_model", 300).value == 226e6
    assert m.estimate("sigma_y_model", 800).value == 86e6
    with pytest.warns(osl.EstimateWarning, match="simulation inputs"):
        assert m.E(300) == 115e9
    for prop in ("sigma_y", "sigma_y_02"):
        with pytest.raises(osl.NoEstimateError):
            m.estimate(prop, 500)
    for temp in [160, 1300]:
        assert not m.at(temp)
    thermal = osl.get("study:thiede19-cucrzr-plate")
    assert thermal.check_coverage((300, 1000), keys)["common"]["model_inputs"] == []
    with pytest.raises(osl.NoEstimateError):
        thermal.estimate("nu", 900)


def test_waam_718_rate_direction_and_geometry():
    options = osl.conditions("718", process="WAAM", source="song25-waam")
    assert len(options) == 9
    assert len(osl.conditions("718", process="DED", source="song25-waam")) == 9
    assert all(o.process == "AM" for o in options)
    with pytest.raises(osl.AmbiguousMaterialError):
        osl.get("718", source="song25-waam", orientation="ID")
    plate = osl.get(
        "718",
        orientation="ID",
        parameters={"strain_rate_per_s": "1e-3"},
        source="song25-waam",
    )
    wall = osl.get("study:song25-waam-718-wall-gd-1e-3")
    assert dict(plate.identity.parameters)["layers"] == "7"
    assert dict(wall.identity.parameters)["layers"] == "41"
    trace = plate.estimate("sigma_y_02", UREG.Quantity(500, "degC"), units="MPa")
    assert trace.value == 357
    assert (
        trace.evidence[0].uncertainty_SI == 0
        and "rounding" in trace.evidence[0].uncertainty_kind
    )
    assert wall.E(773.15, units="GPa") == 142
    assert wall.elongation(773.15, units="%") == 34
    assert wall.sweep("sigma_y_02", [773.14, 773.16], missing="none") == (None, None)
    w = osl.get("study:song25-waam-718-wrought-1e-4")
    assert w.identity.route == "wrought" and not w.identity.orientation
    assert w.sigma_uts(773.15) == 823e6


def test_aging_temperature_is_not_a_test_temperature_sweep():
    d = osl.get("study:song23-arc-718-da-700")
    h = osl.get("study:song23-arc-718-ha-700")
    w = osl.get("study:song23-arc-718-haw-700")
    assert d.nominal("sigma_uts", units="MPa")["value"] == 1263.1
    assert d.estimate("sigma_uts", 973.15).value == 660e6
    assert h.estimate("sigma_uts", 973.15).value == 470e6
    assert w.estimate("sigma_uts", 973.15).value == 465e6
    assert [s.duration_s for s in h.identity.steps] == [86400, 57600]
    assert not w.identity.nominal_properties
    assert "sigma_y" not in d.identity.nominal_properties
    assert "1026 MPa" in d.identity.details and "1029 MPa" in d.identity.details
    with pytest.raises(osl.NoEstimateError):
        d.nominal("sigma_y_02")
    with pytest.raises(osl.NoEstimateError):
        d.estimate("sigma_uts", 1023.15)
    assert d.check_coverage((800, 1125), ["sigma_uts"])["properties"]["sigma_uts"][
        "points_K"
    ] == [973.15]


def test_poudel_vertical_625_setpoints_are_not_a_sweep():
    m = osl.get("IN625", process="LP-DED", source="poudel24")
    assert m.id == "study:poudel24-625-vertical"
    assert tuple(s.duration_s for s in m.identity.steps) == (5400, 10800, 3600)
    assert m.identity.orientation == "vertical" and not any(
        s.operation == "HIP" for s in m.identity.steps
    )
    r = m.estimate("sigma_y_02", UREG.Quantity(-195, "degC"), units="MPa")
    assert r.value == pytest.approx(535.8) and r.temperature_K == 78.15
    assert r.evidence[0].n == 6 and r.evidence[0].uncertainty_SI == 3.2e6
    assert m.sigma_uts(78.15) == 1150.6e6
    assert m.elongation(78.15) == pytest.approx(0.70)
    assert m.reduction_of_area(78.15) == pytest.approx(0.515)
    assert m.statistics("elongation", 1143.15, units="%")[
        "uncertainty"
    ] == pytest.approx(11.1)
    assert m.sigma_y(1143.15) > m.sigma_y(923.15)
    assert m.sigma_uts(1253.15) == 149.4e6
    for t in [77, math.nextafter(78.15, 0), math.nextafter(78.15, 100), 100, 900, 1300]:
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y_02(t)
    info = m.check_coverage((78.15, 1253.15), ["sigma_y_02", "sigma_uts"])
    assert info["common"]["points_K"] == [
        78.15,
        293.15,
        473.15,
        698.15,
        923.15,
        1143.15,
        1253.15,
    ]
    assert not info["common"]["supported"] and not info["common"]["intervals_K"]
    assert m.datasets[0].source_hash_basis.startswith("Normalized numerical cells")


def test_bon_distinct_powder_directed_energy_blocks():
    settings = osl.conditions("IN625", source="bon26")
    assert len(settings) == 4
    m = osl.get(
        "IN625", source="bon26", parameters={"power_W": "500", "speed_mm_min": "2000"}
    )
    assert m.id == "study:bon26-625-p520"
    assert dict(m.identity.parameters)["layer_mean_um"] == "488"
    assert dict(m.identity.parameters)["layer_increment_mm"] == "0.55"
    assert m.identity.porosity == 0.0016 and m.identity.relative_density is None
    y = m.nominal("sigma_y")
    assert y["value"] == 680e6 and y["evidence"][0]["n"] == 3
    assert y["evidence"][0]["uncertainty_SI"] is None
    assert "Table 7" in y["notes"]
    assert m.nominal("elongation")["value"] == pytest.approx(0.316)
    hard = m.nominal("vickers_hardness")
    assert hard["evidence"][0]["n"] == 10
    assert hard["value"] == pytest.approx(324 * 9806650)
    with pytest.raises(osl.NoEstimateError):
        m.nominal("sigma_y_02")
    with pytest.raises(osl.NoEstimateError):
        m.E(293.15)


def test_eos_thermal_states_axes_and_setups():
    states = osl.conditions("AlSi10Mg", source="eos-alsi10mg")
    assert len(states) == 30
    a = osl.get("table:eos-alsi10mg-vertical")
    assert a.nominal("k")["value"] == 100
    assert a.nominal("sigma_y_02")["evidence"][0]["n"] == 261
    m = osl.get(
        "AlSi10Mg",
        process="LPBF",
        condition="T6",
        source="eos-alsi10mg",
        orientation="horizontal",
        parameters={"machine": "EOS M 290", "layer_um": "30"},
    )
    assert m.id == "study:eos-alsi10mg-m290-30-t6-h"
    assert m.nominal("k")["value"] == 155
    assert m.nominal("sigma_y_02")["evidence"][0]["n"] == 36
    assert m.nominal("electrical_conductivity")["value"] == pytest.approx(44 * 580000)
    assert [s.duration_s for s in m.identity.steps] == [1800, 21600]
    with pytest.raises(osl.NoEstimateError):
        m.k(293.15)
    s = osl.get("study:eos-alsi10mg-m290-30-sr-v")
    assert s.nominal("k")["value"] == 160 and not s.identity.steps
    with pytest.raises(osl.NoEstimateError):
        s.nominal("sigma_y")
    unassigned = osl.get("study:eos-alsi10mg-m290-30-sr-u")
    assert not unassigned.identity.orientation
    assert unassigned.identity.steps[0].duration_s == 5400
    assert unassigned.nominal("sigma_y")["value"] == 200e6
    with pytest.raises(osl.NoEstimateError):
        unassigned.nominal("sigma_y_02")
    assert osl.get("table:eos-alsi10mg").identity.treatment == "unspecified"
    assert not osl.conditions(
        "AlSi10Mg",
        condition="T6",
        source="eos-alsi10mg",
        parameters={"machine": "EOS M 400-4", "layer_um": "30"},
    )


def test_legacy_originals():
    raw = os.environ.get("OPENSOLIDS_LEGACY_ORIGINALS")
    if not raw:
        pytest.skip(
            "Supply the original grade and simulation sources to verify these cells"
        )
    tool = Path(__file__).resolve().parents[2] / "tools" / "verify_legacy.py"
    result = subprocess.run(
        [sys.executable, "-W", "default", str(tool), "--originals", raw],
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout.splitlines()[-1]) == {
        "files": 19,
        "models": 284,
        "physical": 29,
        "cda": 17,
        "certificate": 96,
        "wsu": 27,
        "vonka": 94,
        "moose": 9,
    }


def test_legacy_6061_bar_and_ram2_bars():
    c = osl.get("table:dao-t6511")
    assert c.identity.route == "extruded" and c.identity.temper == "T6511"
    assert c.nominal("E_compression")["value"] == pytest.approx(66.8e9)
    y = c.nominal("compressive_yield")
    assert (
        y["value"] == 284e6
        and y["evidence"][0]["yield_definition"] == "0% offset estimate"
    )
    assert c.nominal("vickers_hardness")["evidence"][0]["n"] == 10
    for k in ("E", "nu", "sigma_y", "sigma_y_02"):
        with pytest.raises(osl.NoEstimateError):
            c.nominal(k)
    assert osl.get("table:dao-t6511-model").nominal("nu")["value"] == 0.33
    p = osl.get("table:rosito-ram2")
    for key, value, unc in [
        ("E", 73e9, 6e9),
        ("sigma_y", 230e6, 6e6),
        ("sigma_uts", 256e6, 11e6),
        ("elongation", 0.04, 0.016),
    ]:
        cell = p.nominal(key)
        assert cell["value"] == pytest.approx(value)
        assert cell["evidence"][0]["n"] == 6 and cell["evidence"][0][
            "uncertainty_SI"
        ] == pytest.approx(unc)
    with pytest.raises(osl.NoEstimateError):
        p.nominal("rho")
    assert osl.get("table:rosito-ram2-cubes").nominal("rho")["value"] == pytest.approx(
        2707
    )


def test_legacy_alloy_rows_keep_their_own_shapes():
    for code, min_f, density in [("c10100", 1981, 0.323), ("c11000", 1949, 0.322)]:
        c = osl.get("table:cda-" + code)
        assert c.identity.transitions[0].minimum_K == pytest.approx(
            (min_f - 32) / 1.8 + 273.15
        )
        assert c.estimate("rho", 293.15, units="lb/in^3").value == pytest.approx(
            density
        )
        assert c.nominal("G_unspecified", units="ksi")["value"] == 6400
    ratio = osl.get("table:cda-c10100-calculated")
    assert not ratio.identity.transitions and ratio.identity.nominal_properties == (
        "nu",
    )
    for grade in ("ss316", "ss316l"):
        m = osl.get("table:assda-" + grade)
        assert m.identity.alloy.lower() == grade
        assert m.k(373.15) == 15
        assert m.estimate("E_unspecified", 293.15).value == 200e9
        for key, t in (("k", 373.14), ("E", 293.15), ("cp", 293.15), ("rho", 293.15)):
            with pytest.raises(osl.NoEstimateError):
                m.estimate(key, t)


def test_model_inputs_use_their_own_temperature_grids():
    m = osl.get("table:malmelov-625")
    assert m.estimate("k", 573.15).value == 14.4
    assert m.estimate("rho", 900).value == pytest.approx(8440)
    r = m.check_coverage((293.15, 1273.15), ["k", "rho", "cp"])
    assert r["supported"] and r["common"]["model_inputs"] == ["k", "rho", "cp"]
    assert m.estimate("cp", 1366.15).value == 670
    assert m.nominal("latent_heat")["value"] == 150000
    assert [t.minimum_K for t in m.identity.transitions] == [1410.15, 1462.15]
    with pytest.raises(osl.NoEstimateError):
        m.estimate("k", 1366.15)
    m = osl.get("table:failla-718")
    assert m.nominal("latent_heat")["value"] == 210000
    assert m.estimate("sigma_y_model", 700.15).value == 1089e6
    with pytest.raises(osl.NoEstimateError):
        m.estimate("sigma_y_model", 477.15)
    for name in (
        "wu-alsi10mg",
        "ferraiuolo-c18150",
        "hu-6061-t6",
        "rong-6061",
        "nain-316l",
        "failla-718",
    ):
        p = osl.get("table:" + name)
        (d,) = [d for d in p.datasets if d.key == "sigma_y_model"]
        assert d.method == "point"
        x = d.temperatures[0]
        report = p.check_coverage((x, x), ["sigma_y_model"])
        assert report["supported"] and report["common"]["model_inputs"] == [
            "sigma_y_model"
        ]
        assert not report["analyses"]["yield"]["supported"]
        assert not report["analyses"]["yield_02"]["supported"]


def test_billings_repeated_solution_and_age_and_distinct_hardness():
    states = [
        osl.get("study:billings24-cucrzr-" + tag) for tag in ("sa", "saa1", "saa2")
    ]
    assert [len(m.identity.steps) for m in states] == [1, 2, 4]
    steps = states[2].identity.steps
    assert steps[0] == steps[2]
    assert steps[2].cooling == "water quench"
    assert [s.temperature_K for s in steps] == [1273.15, 748.15, 1273.15, 748.15]
    assert [s.duration_s for s in steps] == [1800, 3600, 1800, 7200]
    for i, m in enumerate(states):
        d = m.nominal("E", units="GPa")
        assert d["value"] == pytest.approx((93, 120, 130)[i])
        assert d["evidence"][0]["uncertainty_SI"] == pytest.approx(
            (24, 12, 0.30)[i] * 1e9
        )
        assert d["evidence"][0]["n"] == 2
        assert m.nominal("sigma_y", units="MPa")["value"] == pytest.approx(
            (78, 270, 320)[i]
        )
        assert m.nominal("vickers_hardness")["value"] == pytest.approx(
            (55, 140, 160)[i] * 9806650
        )
        with pytest.raises(osl.NoEstimateError):
            m.nominal("sigma_y_02")
        with pytest.raises(osl.NoEstimateError):
            m.nominal("sigma_uts")
        with pytest.raises(osl.NoEstimateError):
            m.E(293.15)


def test_lpbf_copper_orientation_laser_and_porosity_are_not_interchangeable():
    h = osl.get("CuCrZr", source="pepato23", orientation="horizontal")
    v = osl.get("CuCrZr LPBF", source="pepato23", build_direction="vertical")
    assert h.id == "study:pepato23-cucrzr-ir-h" and h != v
    assert [s.duration_s for s in h.identity.steps] == [1800, 10800]
    assert [s.temperature_K for s in h.identity.steps] == [1253.15, 703.15]
    assert v.identity.steps == h.identity.steps
    assert h.nominal("k")["value"] == 300 and v.nominal("k")["value"] == 323
    assert v.nominal("sigma_y", units="MPa")["value"] == pytest.approx(169.3)
    assert v.nominal("sigma_y")["evidence"][0]["uncertainty_SI"] == 27e6
    assert not v.available_properties()
    assert not osl.conditions(
        source="pepato23", property="k", temperature_range=(293, 298)
    )
    assert (
        len(osl.conditions("CuCrZr", source="pepato23", property="k", nominal=True))
        == 2
    )
    voids = osl.get("study:pepato23-cucrzr-ir-porosity")
    assert voids.identity.porosity == pytest.approx(0.0029)
    assert voids.nominal("porosity", units="%")["value"] == pytest.approx(0.29)
    assert not v.identity.porosity and not voids.identity.orientation
    for k in ("sigma_y_02", "porosity", "E"):
        with pytest.raises(osl.NoEstimateError):
            v.nominal(k)
    for alloy in ("C101", "C110", "OFHC"):
        assert not osl.conditions(alloy, source="pepato23")
    for laser, thermal in (("infrared", 375), ("green", 370)):
        m = osl.get(
            "pure copper",
            source="pepato23",
            orientation="horizontal",
            parameters={"laser": laser},
        )
        assert m.nominal("k")["value"] == thermal
        assert m.identity.treatment == "unspecified"
        assert not osl.conditions(m.id, condition="as_built")


def test_supplier_heat_and_proof_selection_have_no_ambient_extension():
    a = osl.get("CuCr1Zr", process="AM", condition="as built", manufacturer="Aconity3D")
    b = osl.get("study:aconity20-cucrzr-ht")
    assert b.identity.treatment == "heat_treated" and not osl.conditions(
        b.id, condition="aged"
    )
    assert "sigma_y_02" in a.identity.nominal_properties
    for m, s, hv in ((a, 200, 105), (b, 191, 85)):
        assert m.nominal("sigma_y_02")["value"] == s * 1e6
        assert m.nominal("sigma_y_02")["source_property_key"] == "sigma_y"
        assert m.nominal("vickers_hardness", units="kgf/mm^2")["value"] == hv
        assert not m.identity.properties
        with pytest.raises(osl.NoEstimateError):
            m.nominal("rho")
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y(298.15)


def test_proof_strength_discovery_and_trace_keep_the_one_source():
    for nominal in (True, False):
        for c in osl.conditions(property="sigma_y_02", nominal=nominal):
            assert "sigma_y_02" in (c.nominal_properties if nominal else c.properties)
    m = osl.get("obs:lt-in718-ams5663-20k")
    keys = set(m.available_properties(20))
    assert {"sigma_y", "sigma_y_02"} <= keys
    base = m.at(20)
    assert set(base) == keys
    assert base["sigma_y_02"].dataset_hash == base["sigma_y"].dataset_hash
    assert base["sigma_y_02"].property_key == "sigma_y_02"
    assert base["sigma_y_02"].source_property_key == "sigma_y"
    assert m.sweep("sigma_y_02", [20]) == (base["sigma_y_02"],)


def test_ornl_grade_models_do_not_substitute_for_a_print_or_a_measurement():
    assert not osl.conditions("IN718", process="AM", source="pawel85")
    assert not osl.conditions("IN625", process="AM", source="pawel85")
    grade = osl.conditions(source="pawel85")
    assert len(grade) == 7
    assert all(len(c.properties) == 1 and c.route == "unspecified" for c in grade)
    low = osl.get("study:pawel85-625-k-model")
    supplier = osl.get("study:pawel85-625-k")
    assert low.estimate("k", 20).value == 2.5
    assert low.estimate("k", 100).value == 7.3
    assert supplier.estimate("k", 150).value == 7.6
    assert supplier.estimate("k", 500).input_basis == ("compiled",)
    for m in (low, supplier):
        with pytest.raises(osl.NoEstimateError):
            m.k(125)
        with pytest.raises(osl.NoEstimateError):
            m.cp(100)
    assert not any(d.method != "point" for d in low.datasets)
    cp = osl.get("study:pawel85-625-cp-model")
    with pytest.warns(osl.EstimateWarning, match="survey model"):
        assert cp.cp(4) == 1.2
    r = cp.estimate("cp", 150)
    assert r.kind == "model" and r.input_basis == ("author_model",)
    assert r.value == 350 and r.evidence[0].uncertainty_SI == 28
    assert (
        "-10%" in r.evidence[0].notes
        and "model spread" in r.evidence[0].uncertainty_kind
    )
    assert cp.check_coverage((150, 150), ["cp"])["common"]["model_inputs"] == ["cp"]
    with pytest.raises(osl.NoEstimateError):
        cp.cp(77)


def test_ornl_in718_aged_conductivity_band_and_separate_thermal_tables():
    m = osl.get("study:pawel85-718-aged-k")
    assert m.estimate("k", 4).value == 0.4 and m.estimate("k", 500).value == 14.2
    assert m.estimate("k", 125).value == pytest.approx(7.5)
    assert m.statistics("k", 125)["uncertainty"] == pytest.approx(0.375)
    assert m.statistics("k", 125)["confidence_interval"] is None
    with pytest.warns(osl.EstimateWarning, match="survey model"):
        assert m.curve("k")(125) == 7.5
    check = m.check_coverage((4, 500), ["k", "cp", "rho"])
    assert check["analyses"]["steady_thermal"]["supported"]
    assert not check["analyses"]["transient_thermal"]["supported"]
    assert check["properties"]["k"]["has_reported_uncertainty"]
    with pytest.raises(osl.NoEstimateError):
        m.estimate("k", math.nextafter(500.0, math.inf))
    assert not osl.conditions(source="pawel85", property="eps_th")
    cold = osl.get("study:pawel85-718-cp-model")
    hot = osl.get("study:pawel85-718-aged-cp")
    assert cold.estimate("cp", 250).value == 420 and hot.cp(400) == 456
    for x in (cold, hot):
        with pytest.raises(osl.NoEstimateError):
            x.cp(300)
    rho = osl.get("study:pawel85-718-aged-rho")
    assert rho.rho(293) == 8240
    with pytest.raises(osl.NoEstimateError):
        rho.rho(293.15)


def test_grade_labels_and_condition_specific_chemistry():
    for c in osl.conditions():
        if c.composition:
            assert c.composition not in {c.alloy, c.name, c.reported_designation}
    da = osl.get("obs:lt-cucrzr-lpbf-da").identity
    assert da.reported_designation == "CuCr1Zr"
    assert "CW106C powder specification" in da.composition
    assert "Cr 16.9" in osl.get("obs:lt-316l-lpbf-ab").identity.composition
    assert "typical limits" in osl.get("obs:in718-lpbf-aged-weiss").identity.composition
    assert not osl.get("ref:in718-lpbf-as-deposited").identity.composition
    assert "Cr 20.86" in osl.get("obs:ni-625-b2-x-0").identity.composition
    assert not osl.get("obs:ni-625-b3-bd").identity.composition
    for suffix in ("as-built", "sr", "st"):
        assert (
            "Fe 4.28"
            in osl.get(f"ref:in625-lpbf-powder-1-{suffix}").identity.composition
        )
        assert (
            "Fe 0.97"
            in osl.get(f"ref:in625-lpbf-powder-2-{suffix}").identity.composition
        )
    copper = osl.get("obs:gc-mahtabi-s12")
    assert "inferred link to build 12" in copper.identity.composition
    assert copper.snapshot()["identity"]["composition"] == copper.identity.composition
    conductor = osl.get("obs:lt-cucrzr-21017")
    assert [s.operation for s in conductor.identity.steps] == [
        "forge",
        "extrude",
        "deform",
        "form",
    ]


def test_lehmhus_printed_and_supplier_chemistries_remain_distinct():
    import csv
    from decimal import Decimal

    file = Path(__file__).parents[1] / "fixtures/lehmhus22-chemistry.csv"
    with file.open(encoding="utf-8") as stream:
        _, *rows = csv.reader(stream)
    assert len(rows) == 12
    printed = osl.get("ref:alsi10mg-lpbf-sr-90deg").identity.composition
    assert "n=4" in printed and "9.70" not in printed and "0.39" not in printed
    for label, _, *samples, reported in rows:
        assert len(samples) == 4
        average = sum(map(Decimal, samples)) / 4
        mean = Decimal(reported)
        assert abs(average - mean) <= Decimal("0.5").scaleb(mean.as_tuple().exponent)
        assert f"{label} {reported}" in printed


def test_nbs_density_and_hardness_do_not_inherit_each_others_temperatures():
    hot = osl.get("obs:lt-in718-hot-rolled")
    assert hot.rho(294) == pytest.approx(8229)
    assert hot.estimate("rho", 294).evidence[0].original_unit == "g/cm^3"
    for t in (math.nextafter(294, 0), math.nextafter(294, 295), 77):
        with pytest.raises(osl.NoEstimateError):
            hot.rho(t)
    dph = hot.nominal("vickers_hardness")
    assert dph["value"] == pytest.approx(425 * 9806650)
    assert dph["temperature_K"] is None
    assert dph["evidence"][0]["original_unit"] == "DPH 1 kg"
    aged = osl.get("obs:lt-in718-age-hardened")
    assert aged.nominal("rockwell_c")["value"] == 39
    assert "Ni 54.57" in aged.identity.composition
    assert "Ni 53.73" in hot.identity.composition
    for m, key in ((hot, "vickers_hardness"), (aged, "rockwell_c")):
        with pytest.raises(osl.NoEstimateError):
            m.value(key, 294)
        assert (
            m.check_coverage((294, 294), properties=[key])["properties"][key]["status"]
            == "unavailable"
        )


def test_bam_density_stays_on_its_bar_and_expansion_is_not_measured():
    m = osl.get("obs:el-bam-in-a-v-1")
    assert m.rho(297.15) == pytest.approx(8241)
    assert osl.get("obs:el-bam-in-a-v-2").rho(297.15) == pytest.approx(8233)
    assert m.estimate("rho", 297.15).evidence[0].specimen_id == "IN_A_V_1"
    assert m.value("rho_corrected", 373.15) == pytest.approx(8219)
    assert m.value("rho_corrected", 473.15, units="g/cm^3") == pytest.approx(8.19)
    with pytest.raises(osl.NoEstimateError):
        m.rho(373.15)
    with pytest.raises(osl.NoEstimateError):
        m.value("rho_corrected", 423.15)
    r = m.check_coverage((297.15, 1073.15), ["rho", "rho_corrected"])
    assert r["status"] == "unavailable"
    assert r["properties"]["rho"]["points_K"] == [297.15]
    assert r["properties"]["rho_corrected"]["basis"] == [
        "derived_with_external_expansion"
    ]
    assert (
        len(
            osl.conditions(
                source="el-bam-in718", parameters={"layer_um": "60", "power_W": "350"}
            )
        )
        == 6
    )
    assert (
        len(
            osl.conditions(
                source="ss-bam", parameters={"layer_um": "30", "power_W": "200"}
            )
        )
        == 9
    )


def test_bam_constant_geometries_stop_at_room_temperature():
    c = osl.get("obs:ss-bam-st-c-3")
    assert c.identity.held == 18
    assert c.value("E_dynamic", 297.15) == 196e9
    assert not c.at(373.15)
    assert len(c.observations(include_held=True)) == 21
    assert len(c.observations()) == 3
    for k in ("E_dynamic", "G_dynamic", "rho_corrected", "rho"):
        assert not c.check_coverage((300, 1073), [k])["supported"]
        assert not osl.conditions(c.id, property=k, temperature_range=(373.15, 373.15))
    assert not osl.get("obs:ss-bam-st-w-50-v-1").datasets
    assert not osl.get("obs:ss-bam-st-w-50-v-2").datasets


def test_ellis_foil_orientation_history_and_conflicting_test_count():
    for code, room, hot, sd, n in (
        ("lt", 324.1, 96.3, 12.0, 4),
        ("l", 316.2, 89.8, 22.3, 5),
    ):
        m = osl.get("study:ellis12-84-foil-" + code)
        rt = m.statistics("sigma_y_02", None, units="MPa")
        assert (
            rt["n"] == n
            and rt["value"] == pytest.approx(room)
            and rt["temperature_K"] is None
        )
        assert m.statistics("E", None)["n"] is None
        stats = m.statistics("sigma_y_02", 773.15, units="MPa")
        assert stats["value"] == pytest.approx(hot) and stats["n"] is None
        assert stats["uncertainty"] == pytest.approx(sd)
        with pytest.raises(osl.NoEstimateError):
            m.sigma_y_02(298.15)
        with pytest.raises(osl.NoEstimateError):
            m.E(773.15)


def test_ellis_tube_mean_vs_unrounded_statistics():
    m = osl.get("study:ellis12-84-tube")
    nominal = m.statistics(
        "sigma_y_02", None, units="MPa", assume_iid_normal=True, confidence=0.95
    )
    assert nominal["value"] == 245.7 and nominal["mean"] == pytest.approx(
        (246 + 243 + 248) / 3
    )
    assert nominal["reported_statistic"] == "published mean"
    assert nominal["sample_sd"] == pytest.approx(statistics.stdev((246, 243, 248)))
    assert nominal["minimum"] == 243 and nominal["maximum"] == 248
    assert nominal["temperature_K"] is None and not m.at(300)
    assert m.statistics("elongation", None)["mean"] == pytest.approx(0.228)
    with pytest.raises(osl.NoEstimateError):
        m.tensile_rate_fit(None)
    with pytest.raises(osl.NoEstimateError):
        m.sigma_y_02(293.15)


@pytest.mark.parametrize(
    "code,temp,expected",
    [
        ("cr47", None, (493.01, 548.88, 6.94)),
        ("cr47", 673.15, (174.69, 206.21, 12.07)),
        ("annealed", None, (262.23, 424.38, 20.82)),
        ("annealed", 673.15, (183.23, 222.53, 11.78)),
    ],
)
def test_ellis_strain_rate_fit(code, temp, expected):
    import numpy as np

    from opensolids.mechanics import restore_model

    m = osl.get("study:ellis12-84-sheet-" + code)
    model = m.tensile_rate_fit(temp)
    assert not m.datasets
    assert model.sigma_y_02(1e-4) == pytest.approx(expected[0] * 1e6)
    assert model.sigma_uts(1e-4, units="MPa") == pytest.approx(expected[1])
    assert model.elongation(1e-4) == pytest.approx(expected[2] / 100)
    assert model.elongation(1e-4, units="%") == pytest.approx(expected[2])
    rates = model.rates_per_s
    assert rates == (2.8e-5, 8.3e-5, 8.3e-4) + ((8.3e-3,) if temp is None else ())
    assert np.allclose(
        model.sigma_y_02(rates), [model.value("sigma_y", r) for r in rates]
    )
    assert all(model.sigma_y_02(r) < model.sigma_uts(r) for r in rates)
    if temp is not None:
        assert m.tensile_rate_fit(UREG.Quantity(400, "degC")) == model
    for bad in (math.nextafter(rates[0], 0), math.nextafter(rates[-1], math.inf)):
        with pytest.raises(osl.NoEstimateError):
            model.elongation([rates[0], bad])
    for bad in (float("nan"), True, "0.0001", None):
        with pytest.raises((ValueError, TypeError)):
            model.sigma_uts(bad)
    for bad in (298.15, math.nextafter(673.15, math.inf), math.nextafter(673.15, 0)):
        with pytest.raises(osl.NoEstimateError):
            m.tensile_rate_fit(bad)
    with pytest.raises(osl.NoEstimateError, match="strain rate"):
        m.sigma_y_02(673.15)
    report = m.check_coverage((673.15, 673.15), ["sigma_y_02"])
    assert not report["supported"] and report["properties"]["sigma_y_02"][
        "reasons"
    ] == ["strain_rate_required"]
    saved = json.loads(json.dumps(model.snapshot()))
    assert (
        saved in report["published_models"]
        and saved in m.snapshot()["published_models"]
    )
    assert restore_model(m, saved) == model
    with pytest.raises(osl.DataIntegrityError):
        restore_model(osl.get("study:ellis12-84-tube"), saved)
    saved["publication"]["coefficients"]["sigma_y_02"]["b"] += 1
    with pytest.raises(osl.DataIntegrityError):
        restore_model(m, saved)
