"""Regression tests for the public, condition-bound numerical path."""

import json
import math
from dataclasses import FrozenInstanceError, replace

import numpy as np
import pytest

import opensolids as osl
from opensolids import _profiles as archive
from opensolids.cli.main import main
from opensolids.units import UREG

KIM = "obs:lt-cucrzr-lpbf-da"
BAR = "ref:alsi10mg-lpbf-sr-0deg"


def test_acknowledge_historical_switches():
    old = archive.get("CuCrZr AM").sweep("k", [293, 293.01, 293.15])
    assert [x.value for x in old] == pytest.approx([347.8, 317.9768595041322, 271.2])
    assert [x.source.identifier for x in old] == [
        "lt-kim",
        "vonka-x",
        "curated-public-src:bhandari",
    ]
    sample = archive.get("AlSi10Mg AM")
    assert [x.value for x in sample.sweep("k", [373.14, 373.15])] == pytest.approx(
        [154.999, 118]
    )
    assert len({x.source.identifier for x in sample.at(398.15).values()}) >= 3


@pytest.mark.parametrize("mode", ["easy", "engineering"])
def test_no_tiny_temperature_transitions(mode):
    with pytest.raises(osl.AmbiguousMaterialError) as err:
        osl.get("CuCrZr AM", mode=mode)
    assert KIM in err.value.candidates
    m = osl.get(
        "CuCrZr", process="LPBF", condition="direct aged", source="lt-kim", mode=mode
    )
    assert m.id == KIM
    assert m.k(293) == 347.8
    assert m.sweep("k", [293, 293.01, 293.15], missing="none") == (
        m.estimate("k", 293),
        None,
        None,
    )
    for t in (math.nextafter(293, math.inf), 293.01, 293.15, 298.15):
        with pytest.raises(osl.NoEstimateError):
            m.k(t)
        assert m.at(t) == {}
    with pytest.raises(osl.NoEstimateError):
        m.k(np.array([293, 293.01]))
    with pytest.raises(osl.NoEstimateError):
        m.estimate("k", 293, source="vonka-x")
    assert m.estimate("k", 293).condition_id == KIM
    assert m.estimate("k", 293).records()[0].condition_id == "lt-cucrzr-lpbf-da-k"
    b = osl.get("ref:cucrzr-lpbf-bhandari")
    with pytest.raises(osl.NoEstimateError):
        b.k(293.15)
    assert b.k(298.15) == 271.2


def test_alsi10mg_finish_is_not_heat_treatment():
    for name in ("AlSi10Mg AM", "AlSi10Mg LPBF stress relieved"):
        with pytest.raises(osl.AmbiguousMaterialError):
            osl.get(name)
    bar = osl.get(
        "Al Si 10 Mg",
        process="LPBF",
        condition="stress_relieved",
        surface="as-built",
        orientation="0deg",
    )
    assert bar.id == BAR
    assert set(bar.at(398.15)) == {"E", "sigma_y", "sigma_uts"}
    assert bar.E(398.15, units="GPa") == pytest.approx(70.41)
    assert bar.sigma_y(398.15, units="MPa") == pytest.approx(154.98)
    assert bar.identity.steps[0].duration_s == 7200
    assert bar.identity.steps[0].temperature_K == 623.15
    assert not osl.conditions(bar.id, condition="as_built")
    for key in ("k", "nu"):
        with pytest.raises(osl.NoEstimateError):
            bar.estimate(key, 398.15)
    measured = osl.get("obs:lc-akwaboa-7")
    with pytest.warns(osl.EstimateWarning, match="chart"):
        assert measured.k(373.15) == 118
    with pytest.raises(osl.NoEstimateError):
        measured.k(373.14)
    assert measured.estimate("k", 398.15).source.identifier == "lc-akwaboa"
    assert "E" not in measured.at(398.15)
    assert osl.get("table:wu-alsi10mg").estimate("k", 373.14).value == pytest.approx(
        154.999
    )


def test_explicit_selection_does_not_relax_other_selectors():
    for mismatched in (
        {"condition": "solution_annealed"},
        {"process": "wrought"},
        {"source": "lc-xie"},
        {"orientation": "x"},
        {"steps": (osl.Step("HIP"),)},
    ):
        with pytest.raises(osl.MaterialUnavailableError):
            osl.get(KIM, **mismatched)
    x = osl.get(KIM)
    with pytest.raises(FrozenInstanceError):
        x.identity.alloy = "SS316L"
    with pytest.raises(osl.DataIntegrityError):
        replace(x, identity=replace(x.identity, state="invented"))
    with pytest.raises(osl.DataIntegrityError):
        replace(x, _series=osl.get(BAR).datasets)
    assert x == osl.get("C18150", process="SLM", condition=KIM, steps=x.identity.steps)
    assert [
        r.id
        for r in osl.conditions(
            "AlSi10Mg", property="sigma_y", temperature_range=(398.15, 398.15)
        )
        if r.id == BAR
    ] == [BAR]


@pytest.mark.parametrize(
    "first,second",
    [
        ("6061-T6", "6061-T6511"),
        ("6061", "A6061-RAM2"),
        ("SS316", "316L"),
        ("C110", "C101"),
        ("IN718", "Inconel 625"),
        ("GRCop-42", "GRCop-84"),
        ("IN718 LPBF", "IN718 DED"),
    ],
)
def test_distinct_designations(first, second):
    a = {m.id for m in osl.conditions(first)}
    b = {m.id for m in osl.conditions(second)}
    assert a and b and not a & b


def test_coverage_does_not_approve_endpoints_only_or_reassign_yield():
    m = osl.get(BAR)
    w = UREG.Quantity([125, 250], "degC")
    r = m.check_coverage(w, ["E", "sigma_y"])
    assert not r["supported"] and r["status"] == "partial"
    assert r["properties"]["E"]["continuous"]
    assert r["common"]["points_K"] == [398.15, 523.15]
    assert r["common"]["internal_gaps_K"] == [
        {"min_K": 398.15, "max_K": 523.15, "include_min": False, "include_max": False}
    ]
    assert r["properties"]["sigma_y"]["reasons"] == ["point_only", "internal_gap"]
    assert not r["analyses"]["linear_elastic"]["supported"]
    assert r["analyses"]["linear_elastic"]["missing_properties"] == ["nu"]
    assert r["analyses"]["elastoplastic"]["missing_properties"]
    assert not r["analyses"]["creep"]["supported"]
    test = m.check_coverage(w, ["sigma_y"], require_continuous=False)
    assert (
        test["supported"]
        and not test["continuous"]
        and test["scope"] == "requested_endpoints_only"
    )
    exact = osl.material(BAR[4:]).check_coverage(w, ["E"])
    assert not exact["supported"]
    assert exact == osl.check_coverage(BAR, w, ["E"], interpolation="point")


def test_coverage_reports_support_even_if_another_key_is_absent():
    r = osl.get(KIM).check_coverage((80, 293), ["k", "cp"], allow_proxies=True)
    assert r["analyses"]["steady_thermal"]["supported"]
    assert not r["analyses"]["transient_thermal"]["supported"]
    assert r["properties"]["cp"]["missing_K"] == [
        {"min_K": 80, "max_K": 293, "include_min": True, "include_max": True}
    ]
    assert r["properties"]["k"]["intervals_K"] == [[80, 293]]
    assert r["properties"]["k"]["source_transitions"] == []
    assert not r["common"]["supported"]
    assert not r["design_allowable"]
    assert not osl.check_coverage(KIM, (80, math.nextafter(293, math.inf)), ["k"])[
        "supported"
    ]


def test_piecewise_join_respects_endpoint_owner():
    m = osl.get("ref:ss316")
    assert not m.check_coverage((49, 50), ["E"])["supported"]
    assert m.check_coverage((50, 60), ["E"])["supported"]
    m = osl.get("table:snp-718")
    assert m.check_coverage((290, 294), ["rho"])["supported"]
    assert not m.check_coverage((294, 296), ["rho"])["supported"]


@pytest.mark.parametrize(
    "window",
    [(-1, 900), (55, 20), (True, 30), (1, 2, 3), (20, math.inf), ("10", "20"), None],
)
def test_bad_windows(window):
    with pytest.raises((TypeError, ValueError)):
        osl.check_coverage(KIM, window, ["k"])


def test_cli_round_trips(capsys):
    assert (
        main(["get", "AlSi10Mg", "--process", "LPBF", "--condition", "stress-relieved"])
        == 2
    )
    assert BAR in json.loads(capsys.readouterr().err)["candidates"]
    assert (
        main(
            [
                "conditions",
                "CuCrZr",
                "--process",
                "LPBF",
                "--source",
                "lt-kim",
                "--condition",
                "direct-aged",
            ]
        )
        == 0
    )
    assert [c["id"] for c in json.loads(capsys.readouterr().out)] == [KIM]
    assert (
        main(["check-coverage", KIM, "--range", "80", "293", "--properties", "k", "cp"])
        == 0
    )
    assert json.loads(capsys.readouterr().out) == osl.check_coverage(
        KIM, (80, 293), ["k", "cp"]
    )
    assert main(["snapshot", KIM]) == 0
    snap = json.loads(capsys.readouterr().out)
    assert osl.restore(snap) == osl.get(KIM)
    snap["series"][0]["values"][0] += 1
    with pytest.raises(osl.DataIntegrityError):
        osl.restore(snap)
    assert main(["migration", "CuCrZr AM"]) == 0
    assert KIM in {
        i
        for r in json.loads(capsys.readouterr().out)["inputs"]
        for i in r["condition_ids"]
    }


def test_every_archived_series_has_a_traceable_current_key_or_an_explicit_hold():
    from opensolids._conditions._v080 import REVISIONS

    held = set()
    count = 0
    for name in REVISIONS:
        for row in osl.migration(name)["inputs"]:
            count += 1
            if not row["condition_ids"]:
                assert row["current_key"] is None and row["status"] == "unmapped"
                held.add(row["source"])
            for ident in row["condition_ids"]:
                c = osl.get(ident).identity
                assert row["current_key"] in c.properties + c.nominal_properties
    assert held == {"bam-718-geometry", "bam-316l-geometry", "bam-316l-sheet"}
    assert count == 270


def test_snp_unresolved_elasticity_method_does_not_qualify_as_static():
    m = osl.get("table:snp-718")
    fit = m.estimate("E_unspecified", 500, units="GPa")
    assert fit.value == pytest.approx(
        223.8 - 0.5 * 95.22 + 0.25 * 98.49 - 0.125 * 69.59
    )
    assert fit.method == "handbook"
    assert 0 < m.estimate("nu_unspecified", 500).value < 0.5
    for k in ("E", "E_dynamic", "nu", "nu_dynamic"):
        with pytest.raises(osl.NoEstimateError):
            m.estimate(k, 500)
    assert not m.check_coverage([500, 600])["analyses"]["linear_elastic"]["supported"]


@pytest.mark.parametrize("mode", ["easy", "engineering"])
def test_source_selection_stays_bound_on_compatible_conditions(mode):
    ident = "study:ellis12-84-extruded"
    all_sources = osl.get(ident, mode=mode)
    thermal = osl.get(ident, mode=mode, source="ellis00")
    tensile = osl.get(ident, mode=mode, source="ellis12")
    assert len({p.revision for p in (thermal, tensile, all_sources)}) == 3
    assert thermal.k(300) == all_sources.k(300)
    assert tensile.sigma_y(300) == all_sources.sigma_y(300)
    with pytest.raises(osl.NoEstimateError):
        thermal.sigma_y(300)
    with pytest.raises(osl.NoEstimateError):
        tensile.curve("k", source="ellis00")
    assert not osl.conditions(ident, source="ellis12", property="k")
    assert not osl.conditions(ident, source="ellis12", temperature_range=(1100, 1150))
    for p in (thermal, tensile):
        assert p.identity.sources == (p.source_filter,)
        assert {d.source.identifier for d in p.datasets} == {p.source_filter}
        assert not p.check_coverage((300, 320), ["k", "sigma_y"])["common"]["supported"]
        assert osl.restore(json.loads(json.dumps(p.snapshot()))) == p
    combined = osl.composite(
        "source-sensitivity",
        {"k": thermal, "sigma_y": tensile},
        assumptions="Separate source restrictions",
    )
    assert osl.restore(combined.snapshot()) == combined


@pytest.mark.parametrize("degrees", [0, 45, 90])
def test_selected_source_separates_numerical_and_unlocated_tables(degrees):
    ident = f"ref:alsi10mg-lpbf-sr-{degrees}deg"
    nom = osl.get(ident, source="lc-lehmhus")
    hot = osl.get(ident, source="curated-public-src:lc-lehmhus", interpolation="point")
    assert not nom.available_properties() and not nom.identity.references
    assert nom.nominal("E") and nom.observations() and not hot.observations()
    assert hot.identity.references and not hot.identity.observation_sha256
    assert hot.sigma_y(398.15) > 0
    with pytest.raises(osl.NoEstimateError):
        hot.nominal("E")
    assert osl.restore(nom.snapshot()) == nom and osl.restore(hot.snapshot()) == hot


def test_distinguish_nominal_search_and_call(capsys):
    eos = {"source": "eos-alsi10mg", "property": "k"}
    assert not osl.conditions("AlSi10Mg", **eos)
    reports = osl.conditions("AlSi10Mg", **eos, nominal=True)
    assert len(reports) == 6
    assert all("k" in c.nominal_properties for c in reports)
    assert (
        len(
            osl.conditions(
                "AlSi10Mg", source=eos["source"], nominal=True, property="sigma_y_02"
            )
        )
        == 26
    )
    assert not osl.conditions(KIM, nominal=True)
    with pytest.raises(ValueError):
        osl.conditions(**eos, nominal=True, temperature_range=(20, 800))
    with pytest.raises(ValueError):
        osl.conditions(**eos, nominal=True, numerical_only=True)
    with pytest.raises(TypeError):
        osl.conditions(**eos, nominal=1)
    assert (
        main(
            [
                "conditions",
                "AlSi10Mg",
                "--source",
                "eos-alsi10mg",
                "--nominal",
                "--property",
                "k",
            ]
        )
        == 0
    )
    assert [x["id"] for x in json.loads(capsys.readouterr().out)] == [
        c.id for c in reports
    ]
    ident = "study:eos-alsi10mg-m290-30-t6-h"
    assert (
        main(["get", ident, "--property", "sigma_y_02", "--nominal", "--units", "MPa"])
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data == osl.get(ident).nominal("sigma_y_02", units="MPa")
    assert (
        data["temperature_K"] is None and data["value"] == 260 and data["source_sha256"]
    )
    for extra in (
        [],
        ["--property", "k", "--temperature", "300"],
        ["--describe"],
        ["--property", "k", "--temperature-unit", "degC"],
    ):
        assert main(["get", ident, "--nominal", *extra]) != 0
        assert "--nominal" in capsys.readouterr().err


def test_filter_by_analysis_requires_one_common_condition_and_interval():
    opts = {"analysis": "transient_thermal", "temperature_range": (400, 700)}
    matches = osl.conditions("IN718", process="AM", **opts)
    assert [i.id for i in matches] == ["ref:in718-lpbf-as-deposited"]
    assert (
        osl.conditions(
            "IN718",
            process="AM",
            properties=["cp", "k", "rho"],
            temperature_range=(400, 700),
        )
        == matches
    )
    assert not osl.conditions("IN718", process="AM", property="nu", **opts)
    assert not osl.conditions(
        "table:snp-718", analysis="transient_thermal", temperature_range=(80, 150)
    )
    assert not osl.conditions(
        "table:snp-718", analysis="transient_thermal", temperature_range=(250, 350)
    )
    assert osl.conditions(
        "table:snp-718", analysis="transient_thermal", temperature_range=(80, 100)
    )
    assert osl.conditions(
        "study:hust70-718-annealed", properties=["k", "electrical_resistivity"]
    )
    assert not osl.conditions("study:hust70-718-annealed", properties=["k", "rho"])
    assert not osl.conditions(
        "study:ellis12-84-extruded", source="ellis00", analysis="yield"
    )
    assert not osl.conditions("study:hust70-718-annealed", analysis="creep")
    assert osl.conditions(
        "obs:lt-cucrzr-lpbf-da",
        properties=["k", "sigma_y"],
        temperature_range=UREG.Quantity([-196.15, -196.15], "degC"),
    )
    assert not osl.conditions(
        "obs:lt-cucrzr-lpbf-da", properties=["k", "sigma_y"], temperature_range=(77, 78)
    )


@pytest.mark.parametrize(
    "options",
    [
        {"properties": []},
        {"property": "k", "properties": ["k"]},
        {"properties": "cp"},
        {"properties": ["k", "k"]},
        {"properties": [False]},
        {"analysis": "unknown"},
        {"analysis": "steady_thermal", "nominal": True},
    ],
)
def test_ill_formed_property_filters(options):
    with pytest.raises((TypeError, ValueError)):
        osl.conditions(**options)


def test_all_analysis_shelf_matches_coverage():
    spans = ((80, 900), (400, 700), (77, 77))
    for span in spans:
        expected = {}
        for c in osl.conditions(numerical_only=True):
            r = osl.get(c.id).check_coverage(span)
            for key, s in r["analyses"].items():
                group = expected.setdefault(key, set())
                if s["supported"]:
                    group.add(c.id)
        for key, ids in expected.items():
            assert {
                c.id for c in osl.conditions(analysis=key, temperature_range=span)
            } == ids, (key, span)


def test_reported_phase_intervals_respect_temperature_and_source():
    srm = osl.get("study:pichler20-srm1155a-pulse")

    def cp(lo, hi):
        return srm.check_coverage((lo, hi), ["cp"])

    assert cp(1400, math.nextafter(1675, 0))["phase_events"] == []
    edge = cp(1675, 1675)
    assert edge["supported"]
    (event,) = edge["phase_events"]
    assert event["range_relation"] == "intersects"
    assert (
        event["source"] == "pichler20"
        and event["minimum_K"] == 1675
        and event["maximum_K"] == 1708
    )
    assert not cp(1675, 1708)["continuous"]
    assert cp(1708, 1790)["phase_events"][0]["range_relation"] == "intersects"
    liquid = cp(math.nextafter(1708, math.inf), 1790)
    assert (
        liquid["supported"] and liquid["phase_events"][0]["range_relation"] == "above"
    )
    assert not osl.get(KIM).check_coverage((100, 2000))["phase_events"]


def test_registration_blocks_phase_bridge_or_mismatched_condition():
    from opensolids._conditions._catalog import entry
    from opensolids.validation import DataIntegrityError

    m = osl.get("study:pichler20-srm1155a-pulse")
    (t,) = m.identity.transitions
    with pytest.raises(DataIntegrityError, match="phase event"):
        entry(
            replace(m.identity, transitions=(replace(t, minimum_K=1400),)), m.datasets
        )
    with pytest.raises(DataIntegrityError, match="phase event"):
        entry(
            replace(m.identity, transitions=(replace(t, source="unrelated"),)),
            m.datasets,
        )
    with pytest.raises(DataIntegrityError, match="Condition mismatch"):
        entry(replace(m.identity, state="different treatment"), m.datasets)


def test_cli_analysis_or_repeated_properties_share_support(capsys):
    expected = [
        c.as_dict()
        for c in osl.conditions(
            "IN718", analysis="transient_thermal", temperature_range=(400, 700)
        )
    ]
    for args in (
        ["--analysis", "transient_thermal"],
        ["--property", "k", "--property", "cp", "--property", "rho"],
    ):
        assert main(["conditions", "IN718", *args, "--range", "400", "700"]) == 0
        assert json.loads(capsys.readouterr().out) == expected
