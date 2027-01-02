"""Keep unknown temperatures, review holds and numerical support distinct."""

import json

import numpy as np
import pytest

import opensolids as osl
from opensolids.cli.main import main
from opensolids.units import UREG


def lookup(family, prop, **kwargs):
    report = osl.coverage(family, property_key=prop, **kwargs)
    json.dumps(report, allow_nan=False)
    assert list(report["properties"]) == [prop]
    return report["properties"][prop]


def test_coverage_does_not_project_a_grade_or_temper():
    assert lookup("SS316", "E", temperature=77)["reference_ids"] == ["ss316"]
    assert lookup("SS316 AM", "E", temperature=77)["status"] == "missing"
    assert lookup("316/316L", "E", temperature=77)["status"] == "missing"
    assert lookup("316L AM", "k", route="LPBF")["status"] == "reference"
    assert (
        lookup("316L AM", "k", route="LPBF", temperature=298.15)["status"]
        == "temperature_unavailable"
    )
    assert len(lookup("316L AM", "k", temperature=323.15)["reference_ids"]) == 3
    copper = lookup("C11000", "sigma_y", temperature=294)
    assert not copper["reference_ids"] and copper["status"] == "temperature_unavailable"
    assert copper["observations"]["unknown_temperature"] == 3
    assert (
        lookup("C110", "sigma_y", temperature="unknown")["observations"]["matching"]
        == 3
    )
    assert lookup("C110", "sigma_y", temperature="RT")["observations"]["matching"] == 0
    assert lookup("C10100", "k", route="wrought")["status"] == "missing"
    assert lookup("C10100", "k", temperature=300)["reference_ids"] == [
        "c101-annealed-krishna"
    ]
    assert lookup("6061-T6511", "sigma_y")["status"] == "missing"
    assert (
        lookup("6061-T6511", "compressive_flow_stress", temperature=294)[
            "observations"
        ]["matching"]
        == 12
    )
    with pytest.raises(osl.AmbiguousMaterialError):
        osl.coverage("T6511")


def test_coverage_separates_observations_and_held_rows():
    hot = UREG.Quantity(800, "degC")
    data = lookup("IN718 AM", "E", temperature=hot)
    assert data["status"] == "observations_only"
    assert data["observations"]["matching"] == 6
    assert data["observations"]["methods"] == ["dynamic_flexural"]
    assert data["support"] == []
    steel = lookup("UNS S31603", "E", temperature=hot, route="am")["observations"]
    assert (steel["matching"], steel["held_matching"]) == (15, 2)
    held = lookup("C110", "vickers_hardness", temperature=294)
    assert held["status"] == "held_only"
    assert held["observations"]["hold_ids"] == ["author-grade-link"]
    assert lookup("SS316L", "fatigue_life_cycles")["status"] == "observations_only"
    assert lookup("IN718", "fatigue_life_cycles")["observations"]["matching"] == 79
    assert (
        lookup("IN718", "fatigue_life_cycles", route="AM")["observations"]["matching"]
        == 54
    )
    assert lookup("Al6061 AM", "sigma_uts")["observations"]["matching"] == 9
    assert (
        lookup("CuCrZr", "sigma_y", temperature="RT")["status"] == "observations_only"
    )
    ambient = lookup("CuCrZr", "sigma_y", temperature=298.15)
    assert ambient["status"] == "observations_only"
    assert ambient["observations"]["matching"] == 3
    assert (
        lookup("CuCrZr", "sigma_y", temperature=298.15, route="AM")["observations"][
            "matching"
        ]
        == 1
    )
    assert (
        lookup("CuCrZr", "sigma_y", temperature=298.15, route="wrought")[
            "observations"
        ]["matching"]
        == 2
    )
    assert ambient["observations"]["unknown_temperature"] == 8
    assert (
        lookup("CuCrZr", "sigma_y", temperature=298)["status"]
        == "temperature_unavailable"
    )


def test_requested_routes_and_grade_limitations_remain_explicit():
    wire = lookup("UNS C11000 AM", "sigma_uts")
    assert wire["status"] == "observations_only"
    assert wire["observations"]["grades"] == ["C11000 feed wire"]
    assert "feed wire grade only" in wire["observations"]["flags"]
    assert wire["observations"]["held_matching"] == 1
    assert lookup("C110", "sigma_uts", route="EB-DED") == wire
    assert lookup("C110", "sigma_uts", route="DED") == wire
    assert lookup("C110", "sigma_uts", route="WAAM")["status"] == "missing"
    assert lookup("Al6061", "sigma_uts", route="AM") == lookup("Al6061 AM", "sigma_uts")
    assert lookup("6061", "sigma_uts", route="LPBF") == lookup("Al6061 AM", "sigma_uts")
    assert not lookup("6061", "sigma_uts", route="WAAM")["reference_ids"]
    with pytest.raises(osl.AmbiguousMaterialError):
        lookup("6061", "sigma_uts", route="wrought")
    with pytest.raises(osl.AmbiguousMaterialError):
        lookup("T6511", "sigma_uts", route="AM")


def test_waam_and_powder_ded_cannot_substitute_for_each_other():
    variants = {
        tag: {h.id for h in osl.search(route=tag)}
        for tag in ("DED", "WAAM", "LP-DED", "LPBF", "L-PBF")
    }
    assert variants["LPBF"] and variants["L-PBF"] == variants["LPBF"]
    assert variants["WAAM"] == {"in718-waam-horizontal", "in718-waam-vertical"}
    assert variants["LP-DED"].isdisjoint(variants["WAAM"])
    assert variants["DED"] == variants["WAAM"] | variants["LP-DED"]
    assert len(variants["LP-DED"]) == 8
    for tag in ("WAAM", "LP-DED"):
        assert all(
            item.process_variant == tag and item.route == "DED"
            for item in osl.search(route=tag)
        )
    strength = lookup("IN718 AM", "sigma_y", route="WAAM", temperature=923.15)
    assert set(strength["reference_ids"]) == variants["WAAM"]
    assert {m["process_variant"] for m in strength["support"]} == {"WAAM"}
    powder = lookup("IN718", "sigma_y", route="LP-DED")
    assert powder["status"] == "observations_only" and not powder["reference_ids"]
    assert powder["observations"]["unheld_temperatures_K"] == [78.15, 298.15]
    assert (
        lookup("IN718", "sigma_y", route="LP-DED", temperature=923.15)["status"]
        == "temperature_unavailable"
    )
    assert lookup("SS316L", "k", route="WAAM")["status"] == "missing"
    assert lookup("SS316L", "k", route="LP-DED")["reference_ids"] == [
        "ss316l-ded-bhandari"
    ]


def test_missing_property_and_off_grid_temperature_are_distinct():
    row = lookup("AlSi10Mg", "E", temperature=723.15)
    assert row["status"] == "temperature_unavailable"
    assert not row["reference_ids"]
    assert {tuple(m["temperatures_K"]) for m in row["support"]} == {(398.15, 523.15)}
    assert all(m["interval_K"] is None for m in row["support"])
    hit = lookup("ss316", "k", temperature=80)
    assert hit["support"][0]["interval_K"] == [4, 300]
    assert hit["support"][0]["temperatures_K"] is None
    assert len(lookup("IN625", "k", route="AM")["reference_ids"]) == 2
    assert len(lookup("IN625", "k")["reference_ids"]) == 3
    assert len(lookup("GRCop-42", "k", temperature=40)["reference_ids"]) == 2
    assert not lookup("GRCop-42", "k", temperature=np.nextafter(40.0, 41.0))[
        "reference_ids"
    ]
    assert (
        lookup("GRCop-42", "k", temperature=77)["status"] == "temperature_unavailable"
    )


def test_exact_families_match_search_in_am_scope():
    for name in (
        "IN718",
        "IN625",
        "CuCrZr",
        "AlSi10Mg",
        "SS316L",
        "GRCop-42",
        "GRCop-84",
    ):
        data = osl.coverage(name, route="AM")
        assert data["am_only"] and data["family"] == name
        for key, details in data["properties"].items():
            if not details["support"]:
                continue
            expected = {h.id for h in osl.search(name + " AM", required_properties=key)}
            assert set(details["reference_ids"]) == expected
            assert {
                h.id for h in osl.search(name, route="AM", required_properties=key)
            } == expected
            assert all(s["route"] in {"LPBF", "DED"} for s in details["support"])


def test_coverage_follows_withdrawals_and_is_detached():
    from opensolids.registry import bundled_registry

    registry = bundled_registry()
    before = lookup(
        "Al6061-T6",
        "sigma_y",
        temperature=UREG.Quantity(400, "degF"),
        registry=registry,
    )
    assert len(before["reference_ids"]) == 4 and before["observations"]["matching"] == 4
    registry.withdraw("ntrs-src:20040035594", reason="test")
    after = lookup(
        "Al6061-T6",
        "sigma_y",
        temperature=UREG.Quantity(400, "degF"),
        registry=registry,
    )
    assert after["status"] == "observations_only" and after["support"] == []
    assert after["observations"]["source_ids"] == ["cv-aerojet"]
    assert len(before["reference_ids"]) == 4


@pytest.mark.parametrize(
    "name, options",
    [
        ("T6", {}),
        ("ss316λ", {}),
        ("ofhc-rrr50", {}),
        ("in718-nist", {}),
        ("IN718 AM", {"route": "wrought"}),
        ("C110", {"property_key": "UTS"}),
        ("AlSi10Mg", {"temperature": [300]}),
        ("IN718", {"temperature": "298 K"}),
        ("316", {"temperature": True}),
        ("IN625", {"route": ""}),
    ],
)
def test_coverage_never_broadens_invalid_request(name, options):
    with pytest.raises((ValueError, KeyError, TypeError)):
        osl.coverage(name, **options)


def test_coverage_cli_round_trip(capsys):
    assert (
        main(
            [
                "coverage",
                "CuCrZr",
                "--temperature",
                "25",
                "--temperature-unit",
                "degC",
                "--property",
                "k",
            ]
        )
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["temperature_K"] == 298.15
    assert len(data["properties"]["k"]["reference_ids"]) == 5
    assert (
        main(["coverage", "SS316L", "--temperature", "RT", "--temperature-unit", "K"])
        == 2
    )
    assert json.loads(capsys.readouterr().err)["error"] == "ValueError"
    assert (
        main(
            ["observations", "--bundled", "--pack-id", "reports", "--material", "C110"]
        )
        == 0
    )
    assert len(json.loads(capsys.readouterr().out)) == 3


def test_coverage_replay_preserves_offset_temperatures_and_single_step_misses():
    report = osl.coverage(
        "SS316",
        route="wrought",
        property_key="k",
        temperature=UREG.Quantity(33, "degF"),
    )
    receipt = json.loads(json.dumps(report, allow_nan=False))
    assert receipt["properties"]["k"]["observations"]["matching_temperatures_K"] == [
        273.705555555556
    ]
    assert receipt["temperature_K"] != 273.705555555556
    assert (
        receipt["temperature_input_unit"],
        receipt["temperature_input_magnitude"],
    ) == ("degree_Fahrenheit", 33)
    assert (
        osl.coverage(
            receipt["query"],
            property_key=receipt["property_key"],
            route=receipt["route"],
            temperature=UREG.Quantity(
                receipt["temperature_input_magnitude"],
                receipt["temperature_input_unit"],
            ),
        )
        == receipt
    )
    below = np.nextafter(125.0, 0.0)

    def report_at(t):
        return osl.coverage(
            "AlSi10Mg",
            route="AM",
            property_key="E",
            temperature=UREG.Quantity(t, "degC"),
        )

    hit, miss = report_at(125), report_at(below)
    assert hit["temperature_K"] == miss["temperature_K"] == 398.15
    assert (
        hit["temperature_input_magnitude"] == 125
        and miss["temperature_input_magnitude"] == below
    )
    assert hit["properties"]["E"]["status"] == "reference"
    assert miss["properties"]["E"]["status"] == "temperature_unavailable"
    for label in (None, "RT", "unknown"):
        result = osl.coverage("SS316", temperature=label)
        assert result["temperature_label"] == label
        assert (
            result["temperature_input_magnitude"]
            is result["temperature_input_unit"]
            is None
        )


def test_metal_process_aliases_do_not_cross_energy_sources_or_activate_unreviewed_data():
    from opensolids.canonical_catalog import route_matches

    assert osl.search("IN718 AM", route="PBF-LB/M") == osl.search(
        "IN718 AM", route="LPBF"
    )
    assert lookup("SS316L AM", "k", route="PBF-LB/M") == lookup(
        "SS316L", "k", route="LPBF"
    )
    assert lookup("IN718 AM", "creep_rupture_time", route="PBF-EB/M") == lookup(
        "IN718", "creep_rupture_time", route="EB-PBF"
    )
    for route in ("MEX", "AFSD", "AFS-D"):
        assert route_matches(route, "AM")
        assert not route_matches(route, "DED")
        assert lookup("6061", "sigma_y", route=route)["status"] == "missing"
    for left in ("PBF-EB", "PBF-EB/M", "eb-pbf"):
        for right in ("PBF-LB", "PBF-LB/M", "L-PBF", "LPBF"):
            assert not route_matches(left, right)
            assert not route_matches(right, left)
            assert route_matches(left, "EB-PBF")
            assert route_matches(right, "LPBF")
    assert not route_matches("unknown", "AM")


def test_ram2_family_is_discoverable_without_assigning_a_print_route():
    report = osl.coverage("RAM2")
    assert report["family"] == "Al6061-modified" and not report["am_only"]
    for alias in (
        "Al6061-modified",
        "A6061-RAM2",
        "Al 6061 RAM 2",
        "RAM 2",
        "Elementum RAM2",
    ):
        assert osl.coverage(alias)["properties"] == report["properties"]
    props = report["properties"]
    assert sum(s["observations"]["matching"] for s in props.values()) == 32
    assert props["k"]["status"] == "held_only"
    assert props["k"]["observations"]["held_total"] == 10
    assert lookup("RAM2", "E", temperature=20)["observations"]["matching"] == 10
    assert lookup("RAM2", "eps_th", temperature=77)["observations"]["matching"] == 2
    assert lookup("RAM2", "k", route="LPBF")["status"] == "missing"
    assert lookup("RAM2", "E", route="AM")["status"] == "missing"
    assert not osl.search("RAM2")
    (identity,) = osl.search("RAM2", include_unavailable=True)
    assert identity.family == "Al6061-modified" and identity.unavailable_reason
    with pytest.raises(osl.MaterialUnavailableError) as missing:
        osl.material("RAM2")
    assert missing.value.canonical_id == identity.id == "a6061-ram2"


def test_distinct_setpoints_and_fits_do_not_overstate_coverage():
    lpbf = lookup("316L", "k", route="LPBF", temperature=500)
    assert lpbf["status"] == "temperature_unavailable"
    assert len(lpbf["support"]) == 3 and not lpbf["reference_ids"]
    assert lpbf["reference_grid"] == {
        "kind": "single_temperature",
        "temperatures_K": [323.15],
        "continuous_fits": 0,
    }
    powder = lookup("IN625", "k", route="AM")
    assert len(powder["support"]) == 2
    assert powder["reference_grid"]["kind"] == "discrete"
    assert len(powder["reference_grid"]["temperatures_K"]) == 11
    assert lookup("SS316", "k")["reference_grid"]["kind"] == "continuous"
    assert lookup("IN718", "k")["reference_grid"]["kind"] == "mixed"
    assert lookup("IN718", "k", route="AM")["reference_grid"]["continuous_fits"] == 0
    assert lookup("C101", "k", route="wrought")["reference_grid"]["kind"] == "none"


def test_coverage_keeps_held_only_and_unheld_setpoints_separate():
    for family, key in (
        ("CuCrZr", "sigma_uts"),
        ("GRCop-42", "alpha"),
        ("SS316L", "E"),
        ("C110", "sigma_y"),
    ):
        report = lookup(family, key)["observations"]
        rows = osl.observations.bundled().find(material=family, property=key)
        available = {r.T_K for r in rows if not r.held and r.T_K is not None}
        held = {r.T_K for r in rows if r.held and r.T_K is not None}
        assert report["temperatures_K"] == sorted(available | held)
        assert report["held_only_temperatures_K"] == sorted(held - available)
        assert report["unheld_temperatures_K"] == sorted(available)
    steel = lookup("SS316L", "E", route="AM", temperature=1073.15)["observations"]
    assert steel["held_matching"] and 1073.15 in steel["unheld_temperatures_K"]
    assert 1073.15 not in steel["held_only_temperatures_K"]
    assert not lookup("GRCop-42", "alpha")["observations"]["unheld_temperatures_K"]
