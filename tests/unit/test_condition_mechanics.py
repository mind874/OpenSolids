"""Unpooled test queries and dimensionally explicit synthetic model checks."""

import json
from collections import Counter

import numpy as np
import pytest

import opensolids as osl
from opensolids import mechanics as mech
from opensolids.units import UREG


def test_all_released_endpoints_have_source_records():
    tensile = []
    fatigue = []
    creep = []
    for c in osl.conditions():
        m = osl.get(c.id)
        tensile.extend(m.stress_strain())
        fatigue.extend(m.fatigue_tests())
        creep.extend(m.creep_tests())
    assert Counter(r.loading for r in tensile) == {"tension": 98, "compression": 6}
    assert sum(len(r.strain) for r in tensile if r.loading == "compression") == 51
    assert len({r.row_id for r in fatigue}) == 286
    assert sum(r.right_censored for r in fatigue) == 37
    assert Counter(r.count_unit for r in fatigue) == {"reversal": 72, "cycle": 214}
    assert len(creep) == 146
    assert sum(r.rupture_s is not None and r.rupture_s > 0 for r in creep) == 68
    assert all((r.rupture_s is None) == (r.source_id == "allen12") for r in creep)
    for r in [*tensile, *fatigue, *creep]:
        json.dumps(r.as_dict(), allow_nan=False)
        records = r.records() if hasattr(r, "records") else [r.record()]
        assert all(not row.held and row.source_id == r.source_id for row in records)


def test_nist_true_stress_preserves_rt_and_compression_sign():
    m = osl.get("obs:ni-625-b2-x-0")
    (r,) = m.stress_strain("RT", specimen_id="0-X.01-1")
    assert not m.stress_strain(298.15)
    assert r.strain == (0.05, 0.1, 0.2)
    assert r.stress_Pa == (737177117.0, 800989729.0, 938188449.0)
    assert r.nominal_rate_per_s == 0.001
    np.testing.assert_allclose(
        r.plastic_strain(), np.array(r.strain) - np.array(r.stress_Pa) / 140254416237.0
    )
    comp = osl.get("obs:ni-625-b3-bd")
    (v,) = comp.stress_strain(523, specimen_id="V1")
    assert (v.strain[0], v.stress_Pa[0], v.strain[-1], v.stress_Pa[-1]) == (
        -0.01,
        -675e6,
        -0.3,
        -1310e6,
    )
    assert v.records()[0].value_SI == 675e6
    with pytest.raises(osl.NoEstimateError):
        v.plastic_strain()
    with pytest.raises(ValueError):
        m.stress_strain(specimen_id="")


def test_fatigue_load_conventions_and_creep_boundaries():
    r = osl.get("obs:dur-al-l1").fatigue_tests("RT")[0]
    assert r.count_unit == "reversal" and r.count == 1837372
    assert (
        r.cycles == 918686
        and r.stress_amplitude_Pa == 56.25e6
        and r.mean_stress_Pa == 68.75e6
    )
    bam = osl.get("obs:dur-316l-bam-z").fatigue_tests()[0]
    assert bam.strain_amplitude == 0.005 and bam.stress_amplitude_Pa is None
    beam = osl.get("obs:nl-718-zero").fatigue_tests("unknown")[0]
    assert beam.mean_stress_Pa == 0 and beam.count_unit == "cycle"
    m = osl.get("obs:dur-718-lpbf-x")
    tests = m.creep_tests(UREG.Quantity(590, "degC"))
    (case,) = (r for r in tests if r.initial_stress_Pa == 500e6)
    assert case.rupture_s == pytest.approx(164.67 * 3600)
    assert not m.creep_tests(UREG.Quantity(620, "degC"))
    assert not m.check_coverage([863.15] * 2, ["creep"])["supported"]


def test_conversions_refuse_post_necking_and_bad_elastic_inputs():
    eps, s = mech.engineering_to_true([0, 0.1], 100e6, uniform_limit=0.1)
    np.testing.assert_allclose(eps, [0, np.log(1.1)])
    np.testing.assert_allclose(s, [100e6, 110e6])
    assert mech.plastic_strain(0.001, 200e6, modulus_Pa=100e9) == -0.001
    for x in (np.nextafter(0.1, 1), -0.01, np.nan, True, [], [0.1, False]):
        with pytest.raises(ValueError):
            mech.engineering_to_true(x, 1, uniform_limit=0.1)
    with pytest.raises(ValueError):
        mech.plastic_strain([0.1], 1.0, modulus_Pa=0.0)


@pytest.fixture
def coupon():
    return osl.custom(
        "Synthetic calibration fixture",
        osl.table("rho", [300], [10]),
        process="test",
        condition="test",
        source="unit test",
    )


def settings(**options):
    return dict(
        {
            "temperature_K": [300, 500],
            "source": "synthetic, for testing only",
            "assumptions": "uniform tensile test",
        },
        **options,
    )


def hardening(m, **kwargs):
    args = settings(
        rate_per_s=[1e-3],
        modulus_Pa=[100e9, 90e9],
        yield_Pa=[200e6, 150e6],
        isotropic_Pa=[1e9, 0],
        kinematic_Pa=[2e9, 0],
        strain_limit=0.05,
        cumulative_limit=0.05,
    )
    return mech.hardening(m, **{**args, **kwargs})


@pytest.mark.parametrize("iso,kin", [(0.0, 0.0), (1e9, 0.0), (0.0, 1e9), (1e9, 2e9)])
def test_uniaxial_elastic_plastic_hardening_reversal(coupon, iso, kin):
    law = hardening(coupon, isotropic_Pa=[iso, 0], kinematic_Pa=[kin, 0])
    path = law.history(
        300, [0, 0.001, 0.002, 0.012, 0.011, -0.002, -0.012], rate_per_s=0.001
    )
    assert path.stress_Pa[:3] == (0.0, 100e6, 200e6)
    p = 1e9 / (100e9 + iso + kin)
    assert path.plastic_strain[3] == pytest.approx(p)
    assert path.plastic_strain[4] == path.plastic_strain[3]
    assert path.stress_Pa[3] == pytest.approx(200e6 + (kin + iso) * p)
    assert path.stress_Pa[4] == pytest.approx(path.stress_Pa[3] - 100e6)
    assert path.backstress_Pa[3] == pytest.approx(kin * p)
    assert path.plastic_strain[-1] < 0
    assert min(np.diff(path.equivalent_plastic_strain)) >= 0
    assert path.stress_Pa[-1] - path.backstress_Pa[-1] == pytest.approx(
        -path.yield_radius_Pa[-1]
    )
    assert path.model_sha256 == law.snapshot()["sha256"]
    with pytest.raises(osl.NoEstimateError):
        law.history(300, [0.051], rate_per_s=0.001)
    with pytest.raises(osl.NoEstimateError):
        law.history(300, [0.04, -0.04], rate_per_s=0.001)
    with pytest.raises(osl.NoEstimateError):
        law.history(400, [0], rate_per_s=0.001)
    with pytest.raises(osl.NoEstimateError):
        law.history(500, [0], rate_per_s=0.00101)


def test_isothermal_bilinear_log_rate_grid(coupon):
    data = [[100.0, 200.0], [90.0, 190.0]]
    h = hardening(
        coupon,
        rate_per_s=[0.001, 0.1],
        modulus_Pa=data,
        yield_Pa=[[1, 3], [3, 5]],
        isotropic_Pa=[[1, 2], [3, 4]],
        kinematic_Pa=[[0, 0], [0, 0]],
        interpolation="linear",
    )
    data[0][0] = 0
    coeff = h.coefficients(400, rate_per_s=0.01)
    assert coeff == pytest.approx(
        {"modulus_Pa": 145.0, "yield_Pa": 3.0, "isotropic_Pa": 2.5, "kinematic_Pa": 0.0}
    )
    assert (
        h.coefficients(UREG.Quantity(26.85, "degC"), rate_per_s=0.001)["modulus_Pa"]
        == 100
    )
    assert mech.restore_model(coupon, json.loads(json.dumps(h.snapshot()))) == h
    with pytest.raises(osl.NoEstimateError):
        h.coefficients(np.nextafter(300.0, 0), rate_per_s=0.001)
    with pytest.raises(ValueError):
        hardening(coupon, rate_per_s=[0.1, 0.2])
    with pytest.raises(ValueError):
        hardening(coupon, kinematic_Pa=[0, -1])
    with pytest.raises(ValueError):
        hardening(coupon, temperature_K=[500, 300])


def sn(m, **kwargs):
    opts = settings(
        cycle_range=(100.0, 1e6), b=[-0.1, -0.2], strength_Pa=[500e6, 400e6]
    )
    return mech.basquin(m, **{**opts, **kwargs})


def test_cycles_reversals_morrow_and_bounds(coupon):
    s = sn(coupon)
    assert s.amplitude(300, 100) == pytest.approx(500e6 * 200**-0.1)
    f = mech.strain_life(
        coupon,
        **settings(
            cycle_range=(5.0, 1e7),
            strength_Pa=[500e6, 400e6],
            modulus_Pa=[100e9, 90e9],
            b=[-0.1, -0.1],
            c=[-0.5, -0.5],
            ductility=[0.2, 0.15],
            mean_stress_range_Pa=(-100e6, 100e6),
        ),
    )
    assert f.amplitude(300, 500, mean_stress_Pa=100e6) == pytest.approx(
        0.004 * 1000**-0.1 + 0.2 * 1000**-0.5
    )
    for model, mean in ((f, -50e6), (s, 0.0)):
        n = np.geomspace(100, 1e6, 120).reshape(4, 30)
        a = model.amplitude(300, n, mean_stress_Pa=mean)
        np.testing.assert_allclose(
            model.life(300, a, mean_stress_Pa=mean), n, rtol=2e-14
        )
        with pytest.raises(osl.NoEstimateError):
            model.amplitude(300, 1.0)
        with pytest.raises(osl.NoEstimateError):
            model.life(300, 0.0)
        with pytest.raises(osl.NoEstimateError):
            model.amplitude(300, 1000, mean_stress_Pa=101e6)
        with pytest.raises(osl.NoEstimateError):
            model.amplitude(400, 1000)
        assert (
            mech.restore_model(coupon, json.loads(json.dumps(model.snapshot())))
            == model
        )
    assert s.life(300, s.amplitude(300, 100)) == 100
    with pytest.raises(ValueError):
        sn(coupon, b=[0, 0.1])


def test_norton_secondary_hold_only(coupon):
    opts = settings(
        reference_rate_per_s=[0.001, 0.003],
        reference_stress_Pa=100e6,
        exponent=[2, 4],
        stress_range_Pa=(50e6, 200e6),
        duration_limit_s=5,
        interpolation="linear",
    )
    law = mech.norton(coupon, **opts)
    assert law.rate(400, 200e6) == pytest.approx(0.016)
    np.testing.assert_allclose(law.strain(300, [200e6, 100e6], [2, 3]), [0.008, 0.003])
    with pytest.raises(osl.NoEstimateError):
        law.strain(300, 200e6, 6)
    with pytest.raises(osl.NoEstimateError):
        law.strain(300, -100e6, 2)
    assert law.check_coverage([300, 500])["supported"]
    result = osl.check_coverage(coupon, (310, 450), ["creep", "rupture"], models=[law])
    assert result["analyses"]["creep"]["supported"]
    assert result["properties"]["rupture"]["reasons"] == ["constitutive_model_required"]
    assert not result["supported"]
    assert result["user_models"]["creep"] == law.snapshot()
    assert mech.restore_model(coupon, json.loads(json.dumps(law.snapshot()))) == law


def test_mechanical_snapshots_do_not_override_curated_data(coupon):
    model = sn(coupon)
    with pytest.raises(ValueError):
        coupon.check_coverage((300, 500), models=[model, model])
    with pytest.raises(osl.DataIntegrityError):
        osl.get("ref:al-6061-t6").check_coverage((300, 500), models=[model])
    doc = model.snapshot()
    doc["parameters"]["b"][0] = -0.11
    with pytest.raises(osl.DataIntegrityError):
        mech.restore_model(coupon, doc)
    assert not coupon.check_coverage((300, 500), ["fatigue"])["supported"]
    r = coupon.check_coverage(
        (300, 500),
        ["fatigue", "hardening", "stress_strain"],
        models=[model, hardening(coupon)],
    )
    assert r["common"]["points_K"] == [300.0, 500.0]
    assert not r["analyses"]["fatigue"]["supported"]
    assert not r["analyses"]["elastoplastic"]["supported"]
    assert not r["design_allowable"]
    with pytest.raises(ValueError):
        sn(coupon, assumptions=[])


@pytest.mark.parametrize(
    ("grade", "temper", "room_modulus", "hot_yield"),
    [("Al5083", "H116", 71.25, 15.25), ("Al6061", "T651", 67, 8.75)],
)
def test_allen_panels_are_points_with_no_claim_of_offset_or_independence(
    grade, temper, room_modulus, hot_yield
):
    a = osl.get(grade, condition=temper, source="allen12")
    assert a.identity.temper == temper
    assert len(a.observations()) == 254
    assert len(a.creep_tests()) == 39
    stats = a.statistics("E", 298.15, units="GPa")
    assert stats["n"] == 4 and stats["mean"] == pytest.approx(room_modulus)
    assert stats["sample_sd"] > 0 and stats["confidence_interval"] is None
    with pytest.raises(osl.NoEstimateError, match="identified"):
        a.statistics("E", 298.15, confidence=0.95, assume_iid_normal=True)
    e = a.estimate("sigma_y", 773.15, units="MPa")
    assert e.value == pytest.approx(hot_yield)
    assert all(
        "0.02%" in v.yield_definition and "unresolved" in v.yield_definition
        for v in e.evidence
    )
    assert all(
        r.research_manifest_sha256 is None and r.specimen_id is None
        for r in e.records()
    )
    with pytest.raises(osl.NoEstimateError):
        a.sigma_y_02(773.15)
    with pytest.raises(osl.NoEstimateError):
        a.E(300)


def test_allen_two_reductions_are_one_case_without_a_failure_or_runout():
    a = osl.get("obs:allen12-6061-t651")
    cases = a.creep_tests(573.15)
    assert len(cases) == 9
    r = cases[0]
    assert r.initial_stress_Pa == 80e6 and r.rupture_s is None
    assert all(
        p.event_observed is None and p.life_unit is None and "factor of two" in p.notes
        for p in r.records()
    )
    assert {p.property: p.value_SI for p in r.records()} == {
        "creep_rate_excel": 3.68e-6,
        "creep_rate_matlab": 8.39e-6,
    }
    assert not a.creep_tests(574)
    assert {p.loading["case_id"] for p in a.observations("creep_rate_excel")} == {
        c.case_id for c in a.creep_tests()
    }


def test_allen_pack_requires_review_on_numerical_or_context_change(monkeypatch):
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "tools/elevated_aluminum.py"
    spec = importlib.util.spec_from_file_location("_allen", path)
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    assert generator.build() == generator.PACK.read_bytes()
    monkeypatch.setattr(generator, "_B3", generator._B3.replace("8.39E-06", "8.38E-06"))
    with pytest.raises(osl.observations.IntegrityError, match="elevated-aluminum"):
        generator.build()


def rupture_grid(m, **kwargs):
    params = settings(stress_Pa=[1e6, 4e6], time_s=[[1000, 250], [800, 200]])
    return mech.rupture(m, **{**params, **kwargs})


def tensile_law(m, **kwargs):
    params = settings(strength_Pa=[200e6, 100e6], b=[-0.5, -0.5], cycle_range=[10, 1e6])
    return mech.basquin(m, **{**params, **kwargs})


def interaction(m, **kwargs):
    params = {
        "fatigue": tensile_law(m),
        "rupture": rupture_grid(m),
        "interaction_point": [0.25, 0.4],
        "hold_range_s": [0.01, 100],
        "source": "synthetic block test",
        "assumptions": "fully reversed with peak tension hold",
    }
    return mech.creep_fatigue(m, **{**params, **kwargs})


def test_rupture_grid_has_two_explicit_axes_and_no_side_extrapolation(coupon):
    raw = rupture_grid(coupon)
    assert raw.life(300, 1e6) == 1000
    for T, s in [
        (400, 1e6),
        (300, 2e6),
        (300, np.nextafter(4e6, 0)),
        (300, np.nextafter(4e6, np.inf)),
    ]:
        with pytest.raises(osl.NoEstimateError):
            raw.life(T, s)
    both = rupture_grid(coupon, interpolation="linear", stress_interpolation="log-log")
    np.testing.assert_allclose(
        both.life(UREG.Quantity(126.85, "degC"), [1e6, 2e6, 4e6]), [900, 450, 225]
    )
    assert both.life(300, 2e6) == pytest.approx(500)
    assert mech.restore_model(coupon, json.loads(json.dumps(both.snapshot()))) == both
    assert coupon.check_coverage([310, 490], ["rupture"], models=[both])["analyses"][
        "rupture"
    ]["supported"]
    for s, t in [
        ([4, 1], [[1000, 250], [800, 200]]),
        ([4, 5], [[1000, 1250], [800, 200]]),
        ([1, 2], [[0, 0], [10, 8]]),
        ([1], [[2], [True]]),
        ([1], [1, 2]),
    ]:
        with pytest.raises(ValueError):
            rupture_grid(coupon, stress_Pa=s, time_s=t)
    with pytest.raises(TypeError):
        rupture_grid(
            osl.get(next(c.id for c in osl.conditions() if c.kind == "bonded_pair"))
        )


def test_creep_fatigue_block_fractions_replay_and_domain(coupon):
    law = interaction(coupon, fatigue=tensile_law(coupon, interpolation="linear"))
    result = law.evaluate(
        300,
        cycles=[100, 10],
        amplitude=[1e6, 4e6],
        hold_stress_Pa=[1e6, 4e6],
        hold_s_per_cycle=[2, 5],
    )
    np.testing.assert_allclose(result.fatigue_life_cycles, [20000, 1250])
    np.testing.assert_allclose(result.creep_by_block, [0.2, 0.2])
    assert result.creep_fraction == pytest.approx(0.4)
    assert result.fatigue_fraction == pytest.approx(0.013)
    assert result.envelope_ratio == pytest.approx(0.4 + 0.013 * 0.60 / 0.25)
    assert result.calibration_sha256 == law.snapshot()["sha256"]
    assert (
        json.loads(json.dumps(result.as_dict(), allow_nan=False))["design_allowable"]
        is False
    )
    low = law.evaluate(
        300, cycles=10, amplitude=4e6, hold_stress_Pa=4e6, hold_s_per_cycle=0.01
    )
    assert low.envelope_ratio == pytest.approx(0.008 + 0.0004 * 0.75 / 0.4)
    assert law.domain() == [(300, 300), (500, 500)]
    restored = mech.restore_model(coupon, json.loads(json.dumps(law.snapshot())))
    assert restored == law
    report = coupon.check_coverage((300, 500), ["creep_fatigue"], models=[law])
    assert report["status"] == "partial"
    assert not report["analyses"]["creep"]["supported"]
    assert not report["analyses"]["rupture"]["supported"]
    assert not report["analyses"]["creep_fatigue"]["supported"]
    assert coupon.check_coverage((300, 300), ["creep_fatigue"], models=[law])[
        "supported"
    ]


def test_creep_fatigue_rejects_out_of_scope_histories_and_cross_binding(coupon):
    law = interaction(coupon)
    inputs = {
        "T": 300,
        "cycles": 10,
        "amplitude": 1e6,
        "hold_stress_Pa": 1e6,
        "hold_s_per_cycle": 15,
    }
    for key, bad in [
        ("T", 400),
        ("cycles", 0),
        ("cycles", 1.1),
        ("cycles", True),
        ("amplitude", 2e6),
        ("hold_stress_Pa", 1.01e6),
        ("hold_s_per_cycle", [10, -1]),
        ("cycles", [[1, 2]]),
    ]:
        with pytest.raises((ValueError, osl.NoEstimateError)):
            law.evaluate(**{**inputs, key: bad})
    with pytest.raises(ValueError, match="shared temperature"):
        interaction(coupon, rupture=rupture_grid(coupon, temperature_K=[301, 499]))
    with pytest.raises(ValueError, match="interaction coordinate"):
        interaction(coupon, interaction_point=[0.4, 1.0])
    with pytest.raises(osl.DataIntegrityError):
        interaction(coupon, fatigue=tensile_law(osl.get("obs:dur-718-lpbf-x")))
    with pytest.raises(TypeError):
        interaction(coupon, rupture=law)
    corrupted = law.snapshot()
    corrupted["parameters"]["fatigue"]["parameters"]["b"][0] = -0.01
    with pytest.raises(osl.DataIntegrityError):
        mech.restore_model(coupon, corrupted)


def test_singh_cucrzr_temper_dwell_censoring_and_component_conflicts():
    pa, ht1, ht2 = (
        osl.get("obs:singh05-cucrzr-" + key) for key in ("pa", "ht1", "ht2")
    )
    assert [len(m.fatigue_tests()) for m in (pa, ht1, ht2)] == [49, 35, 33]
    assert [len(m.fatigue_tests(573)) for m in (pa, ht1, ht2)] == [10, 7, 8]
    assert [m.identity.steps[-1].duration_s for m in (pa, ht1, ht2)] == [
        10800,
        3600,
        14400,
    ]
    assert ht1.identity.steps[-1].cooling == "water quench"
    assert not pa.fatigue_tests(572.99)
    (bound,) = (r for r in pa.fatigue_tests(573) if r.right_censored)
    assert bound.record().research_manifest_sha256 is None
    assert (
        bound.cycles == 6000 and bound.record().loading["as_printed_count"] == "6000+"
    )
    assert (
        bound.stress_amplitude_Pa,
        bound.mean_stress_Pa,
        bound.ratio,
        bound.hold_per_extreme_s,
    ) == (214.5e6, 0, -1, 0)
    repeated = [
        r for r in pa.fatigue_tests() if "possible duplicate" in r.record().flags
    ]
    assert len(repeated) == 2 and {r.cycles for r in repeated} == {20}
    assert len({r.case_id for r in repeated}) == 2
    (r,) = (
        r for r in ht2.fatigue_tests(295) if "component conflict" in r.record().flags
    )
    assert (
        r.control == "strain"
        and r.strain_amplitude == 0.004
        and r.stress_amplitude_Pa is None
    )
    assert r.as_dict()["loading"]["elastic_amplitude_pct_as_printed"] == "1.150"
    assert {r.hold_per_extreme_s for r in ht1.fatigue_tests(295)} == {0, 10, 100}
    assert all(r.specimen_id is None for r in ht2.fatigue_tests())
    assert not ht2.check_coverage((295, 295), ["fatigue"])["supported"]
    assert not pa.datasets


@pytest.mark.parametrize(
    ("state", "temp", "bounds", "n", "A", "power"),
    [
        ("ar", 500, (140, 210), 7, 6.857e-20, 5.46637),
        ("935", 500, (67, 84), 4, 2.489e-14, 4.46268),
        ("ar", 650, (25, 34), 3, 4.040e-10, 2.13871),
        ("935", 650, (25, 34), 4, 8.059e-17, 7.07106),
    ],
)
def test_degroh_published_fits_reproduce_original_cases_and_limits(
    state, temp, bounds, n, A, power
):
    m = osl.get("obs:degroh07-cucrzr-" + state)
    T = temp + 273.15
    model = m.creep_rate_fit(UREG.Quantity(temp, "degC"))
    assert (
        model.temperature_K == T
        and model.exponent == power
        and len(model.records()) == n
    )
    assert model.A_per_s_MPa_to_minus_n == A
    assert model.stress_range_Pa == tuple(v * 1e6 for v in bounds)
    assert model.condition_id == m.id
    x, y = np.array(
        [(float(r.loading["stress_MPa"]), r.value_SI) for r in model.records()]
    ).T
    np.testing.assert_allclose(model.rate(x * 1e6), A * x**power, rtol=1e-14)
    fitted, intercept = np.polyfit(np.log(x), np.log(y), 1)
    assert fitted == pytest.approx(power, abs=5.1e-6)
    assert np.exp(intercept) == pytest.approx(A, rel=0.00015, abs=0)
    snap = json.loads(json.dumps(model.snapshot(), allow_nan=False))
    assert snap == model.snapshot() and not snap["publication"]["time_law"]
    assert mech.restore_model(m, snap) == model
    report = m.check_coverage(
        (T, T), ["creep_rate", "creep", "rupture"], models=[model]
    )
    assert report["properties"]["creep_rate"]["supported"]
    assert not report["supported"] and not report["analyses"]["creep"]["supported"]
    for bad in [
        np.nextafter(bounds[0] * 1e6, 0),
        np.nextafter(bounds[1] * 1e6, np.inf),
    ]:
        with pytest.raises(osl.NoEstimateError):
            model.rate(bad)
    with pytest.raises(osl.NoEstimateError):
        m.creep_rate_fit(np.nextafter(T, T + 1))
    with pytest.raises(osl.NoEstimateError):
        osl.get("obs:lt-cucrzr-lpbf-da").creep_rate_fit(T)
    with pytest.raises(osl.DataIntegrityError):
        mech.restore_model(osl.get("obs:lt-cucrzr-lpbf-da"), snap)


def test_hard_drawn_and_simulated_braze_cannot_share_copper_tests():
    ar = osl.get("obs:degroh07-cucrzr-ar")
    after = osl.get("obs:degroh07-cucrzr-935")
    assert ar.identity.treatment == "hard_drawn"
    assert [s.temperature_K for s in after.identity.steps] == [
        None,
        1208.15,
        1144.15,
        811.15,
    ]
    assert ar.sigma_y_02(298.15) == 549.9e6 and after.sigma_y_02(298.15) == 105.9e6
    assert ar.value("compressive_yield", 296.15) == 501.4e6
    (t,) = (r for r in ar.creep_tests(773.15) if r.initial_stress_Pa == 140e6)
    assert t.rupture_s == 150 * 3600 and len(t.records()) == 2
    assert t.as_dict()["results"]["steady_creep_rate"]["value"] == 2.51e-8
    assert not ar.check_coverage((298.15, 473.15), ["sigma_y_02"])["continuous"]
    for g, v in [("ar", 0.192), ("935", 0.196)]:
        hip = osl.get("obs:degroh07-84hip-" + g)
        assert hip.value("elongation", 298.15) == pytest.approx(v)
        assert hip.identity.process == "conventional"
        with pytest.raises(osl.NoEstimateError):
            hip.sigma_y(298.15)
    assert not osl.get("C15715", condition="hard_drawn").observations("sigma_y")
    assert osl.get("C18200", condition="hard_drawn").identity.alloy == "Cu-0.9Cr"
    assert osl.get("AMZIRC", condition="hard_drawn").identity.process == "conventional"


def test_tension_dic_separates_hold_and_temperature_including_snapshots():
    counts = {
        (800, 0): 49,
        (800, 10): 48,
        (800, 20): 82,
        (1000, 0): 33,
        (1000, 10): 92,
        (1000, 20): 109,
    }
    totals = set()
    for (temp, hours), n in counts.items():
        m = osl.get(f"obs:dlr19-cucrzr-{temp}k-{hours}h")
        assert not m.available_properties()
        assert m.identity.manufacturer == "KME"
        if hours:
            assert m.identity.steps[-1].temperature_K == temp
            assert m.identity.steps[-1].duration_s == hours * 3600
        (t,) = m.stress_strain(T=temp)
        assert t.temperature_K == temp and t.basis == "digitized"
        assert t.nominal_rate_per_s is None
        assert t.strain_reading_allowance == 0.00025
        assert t.stress_reading_allowance_Pa == (5e6 if temp == 800 else 2e6)
        assert len(t.strain) == len(t.row_ids) == len(t.stress_Pa) == n
        assert min(t.strain) >= 0.00025 and len(t.numerical_hash) == 64
        assert not m.stress_strain(850)
        assert not m.stress_strain(temp, specimen_id="not a series")
        assert m.stress_strain(specimen_id=t.specimen_id) == (t,)
        assert not totals.intersection(t.row_ids)
        totals.update(t.row_ids)
        with pytest.raises(osl.NoEstimateError):
            t.plastic_strain()
        body = m.snapshot()
        assert len(body["identity"]["observation_sha256"]) == 64
        assert set(body["observations"]["row_ids"]) == set(t.row_ids)
        assert body["tests"]["stress_strain"][0]["numerical_hash"] == t.numerical_hash
        assert osl.restore(body).stress_strain() == (t,)
    (t,) = osl.get("obs:dlr19-cucrzr-1000k-20h").stress_strain()
    assert np.any(np.diff(t.strain) < 0)
    assert t.stress_Pa[-1] == pytest.approx(64e6, abs=2e6)
    assert len(totals) == 413


def test_ono_forgings_keep_hcf_separate_from_tension_and_runouts():
    f04 = osl.get("obs:ono04-hcf-718")
    f06 = osl.get("obs:ono06-hcf-718")
    assert f04.identity.treatment == "solution_double_aged"
    assert [step.temperature_K for step in f04.identity.steps] == [1473, 1233, 993, 898]
    assert f06.identity.treatment == "solution_treated"
    assert [step.temperature_K for step in f06.identity.steps] == [1233]
    assert [len(f04.fatigue_tests(t)) for t in (4, 20, 77, 293)] == [5, 0, 8, 4]
    assert [len(f06.fatigue_tests(t)) for t in (4, 20, 77, 293)] == [0, 8, 0, 0]
    assert all(
        t.record().loading["frequency_options_Hz"] == (4, 5)
        and t.record().loading["nominal_loading_frequency_Hz"] is None
        for t in f06.fatigue_tests()
    )
    for m in (f04, f06):
        assert osl.restore(json.loads(json.dumps(m.snapshot()))) == m
        assert not m.check_coverage((4, 293), ["fatigue"])["supported"]
        assert not m.available_properties()
        for t in m.fatigue_tests():
            assert t.record().source_id == m.identity.sources[0]
            assert (
                t.ratio == 0.01
                and t.count_unit == "cycle"
                and t.strain_amplitude is None
            )
            assert t.record().research_manifest_sha256 is None
            assert t.stress_amplitude_Pa == pytest.approx(
                float(t.record().loading["stress_amplitude_MPa"]) * 1e6
            )
            peak = t.mean_stress_Pa + t.stress_amplitude_Pa
            assert t.mean_stress_Pa - t.stress_amplitude_Pa == pytest.approx(
                0.01 * peak
            )
            if t.approximate:
                assert t.stress_amplitude_reading_allowance_Pa == 10e6
                assert t.log10_count_reading_allowance == (0.035 if m is f06 else 0.02)
            else:
                assert t.stress_amplitude_reading_allowance_Pa is None
                assert t.log10_count_reading_allowance is None
    known = [
        (r.temperature_K, r.count, r.stress_amplitude_Pa)
        for r in f04.fatigue_tests()
        if not r.approximate
    ]
    assert known == [(4, 8452770, 504e6), (77, 2883070, 427e6)]
    (only,) = (r for r in f04.fatigue_tests() if r.right_censored)
    assert only.temperature_K == 293 and only.approximate and only.count == 12900000
    m = osl.get("obs:lt-in718-hot-forged")
    assert not m.fatigue_tests()
    assert m.elongation([4, 77, 293]) == pytest.approx([0.153, 0.125, 0.106])
    assert m.reduction_of_area([4, 77, 293]) == pytest.approx([0.142, 0.131, 0.146])
    assert m.identity.composition == f04.identity.composition
    with pytest.raises(osl.NoEstimateError):
        m.elongation(20)


def test_nasa_rupture_strength_is_not_a_creep_rate_or_initial_stress():
    m = osl.get("obs:bast95-718-rupture")
    assert m.identity.process == "unspecified"
    assert m.identity.steps[0].duration_s == 7200
    assert m.identity.steps[1].cooling == "furnace at 100 °F/h to 1150 °F"
    assert len(m.creep_tests()) == 28
    assert not m.fatigue_tests() and not m.published_models()
    for f, psi, hours in [
        (1000, 158000, 27.8),
        (1100, 86000, 33990.7),
        (1200, 68000, 7263),
        (1300, 37000, 6048),
    ]:
        records = m.creep_tests(UREG.Quantity(f, "degF"))
        assert len(records) == 7
        (case,) = (
            c for c in records if c.records()[0].loading["stress_psi"] == str(psi)
        )
        assert (
            case.rupture_s == pytest.approx(hours * 3600)
            and case.initial_stress_Pa is None
        )
        assert case.stress_Pa == pytest.approx(
            UREG.Quantity(psi, "psi").to("Pa").magnitude, rel=1e-14
        )
        assert case.as_dict()["loading"]["control"] == "unspecified"
        assert not m.creep_tests(np.nextafter(case.temperature_K, np.inf))
        assert not m.creep_tests(UREG.Quantity(np.nextafter(float(f), np.inf), "degF"))
    assert not m.check_coverage((820, 920), ["creep", "rupture"])["supported"]
    with pytest.raises(osl.NoEstimateError):
        m.creep_rate_fit(923.15)
    with pytest.raises(osl.NoEstimateError):
        m.tmf_fit()


def test_thermal_fatigue_temperature_waveform_and_calculated_stress():
    m = osl.get("obs:bast95-718-tmf")
    assert m.identity.route == "forged"
    assert [s.temperature_K for s in m.identity.steps] == [None, 1253, 997, 893]
    assert not m.datasets and not m.creep_tests()
    assert not m.fatigue_tests(UREG.Quantity(900, "degF"))
    assert not m.check_coverage((600, 900), ["fatigue", "tmf_cycles"])["supported"]
    tests = m.fatigue_tests()
    assert [r.cycles for r in tests] == [45, 140, 750, 9750]
    assert [r.strain_amplitude for r in tests] == [0.01, 0.0075, 0.005, 0.004]
    assert [r.plastic_strain_amplitude for r in tests] == [
        0.005,
        0.0029,
        0.0011,
        0.0003,
    ]
    for r, psi in zip(tests, [126500, 116380, 98670, 93610], strict=True):
        assert r.temperature_K is None and r.event_observed
        assert r.mean_stress_Pa is r.stress_amplitude_Pa is r.ratio is None
        assert r.temperature_range_K == pytest.approx(
            UREG.Quantity([600, 1200], "degF").to("K").magnitude
        )
        assert r.calculated_stress_amplitude_Pa == pytest.approx(
            UREG.Quantity(psi, "psi").to("Pa").magnitude
        )
        # The discrepancy is systematic. Preserve the source and do not infer E(T).
        e = r.strain_amplitude - r.plastic_strain_amplitude
        assert psi / e == pytest.approx(25.3e6) and psi / e != pytest.approx(25e6)
        assert r.record().loading["stated_E_psi"] == "25000000"
    with pytest.raises(osl.NoEstimateError):
        m.nominal("tmf_cycles")


def test_tmf_three_separate_regressions_restore_and_boundaries():
    m = osl.get("obs:bast95-718-tmf")
    fit = m.tmf_fit()
    assert m.published_models() == (fit,)
    assert tuple(t.record().row_id for t in m.fatigue_tests()) == fit.row_ids
    assert tuple(r.row_id for r in fit.records()) == fit.row_ids
    d = json.loads(json.dumps(m.snapshot(), allow_nan=False))
    assert d["published_models"] == [fit.snapshot()]
    assert mech.restore_model(osl.restore(d), fit.snapshot()) == fit
    with pytest.raises(osl.DataIntegrityError):
        mech.restore_model(osl.get("obs:bast95-718-rupture"), fit.snapshot())
    bad = fit.snapshot()
    bad["publication"]["b"] = 0.0572
    with pytest.raises(osl.DataIntegrityError):
        mech.restore_model(m, bad)
    # Never feed the temperature excursion to an isothermal solver.
    with pytest.raises(TypeError, match="isothermal"):
        m.check_coverage((600, 900), ["fatigue"], models=[fit])
    n = np.array([[45.0, 140.0], [750.0, 9750.0]])
    p = fit.plastic_strain_amplitude(n)
    s = fit.stress_amplitude(n)
    assert p == pytest.approx(0.0545 * (2 * n) ** -0.5279)
    assert s == pytest.approx(
        UREG.Quantity(159625, "psi").to("Pa").magnitude * (2 * n) ** -0.0572
    )
    for f, key in [
        (fit.plastic_strain_amplitude, "plastic_strain_amplitude"),
        (fit.stress_amplitude, "stress_amplitude_Pa"),
    ]:
        assert fit.life(**{key: f(n)}) == pytest.approx(n)
        assert [fit.life(**{key: f(t)}) for t in (45, 9750)] == [45, 9750]
        for t, direction in [(45.0, -np.inf), (9750.0, np.inf)]:
            with pytest.raises(osl.NoEstimateError):
                f(np.nextafter(t, direction))
            with pytest.raises(osl.NoEstimateError):
                fit.life(**{key: np.nextafter(f(t), -direction)})
    assert fit.cyclic_stress(0.0011) == pytest.approx(
        UREG.Quantity(219584, "psi").to("Pa").magnitude * 0.0011**0.1089
    )
    for x in [np.nextafter(0.0003, 0), np.nextafter(0.005, 1)]:
        with pytest.raises(osl.NoEstimateError):
            fit.cyclic_stress(x)
    for values in ({}, {"stress_amplitude_Pa": s, "plastic_strain_amplitude": p}):
        with pytest.raises(ValueError, match="exactly one"):
            fit.life(**values)
