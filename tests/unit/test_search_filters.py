import pytest

import opensolids as osl


def test_discovery_filters_condition_before_lookup():
    hits = osl.search("In718", route="lpbf", required_properties=["k", "cp"])
    assert [h.id for h in hits] == ["in718-lpbf-as-deposited"]
    assert hits[0].representation == "discrete"
    assert {
        h.id for h in osl.search("IN718", surface="as-built", orientation="vertical")
    } == {
        "in718-lpbf-ab-pht1",
        "in718-lpbf-ab-pht2",
        "in718-lpbf-ab-pht3",
    }
    assert [
        h.id for h in osl.search("SS316L", route="wrought", required_properties="k")
    ] == ["ss316l-rolled-eichler"]
    assert not osl.search(
        "SS316L", route="wrought", required_properties="k", temperature=298.15
    )
    hits = osl.search("", required_properties=["k", "sigma_y"])
    assert hits == []  # conductivity coupons and tensile bars remain distinct
    assert len(osl.search("AlSi10Mg", required_properties=["E", "sigma_y"])) == 3
    assert len(osl.search("CuCrZr", required_properties=["k"])) == 5
    assert not osl.search("CuCrZr", required_properties=["cp"])
    with pytest.raises(ValueError, match="Unknown"):
        osl.search("", required_properties=["heat_capacity"])


def test_search_with_empty_required_properties_matches_default():
    assert osl.search("6061") == osl.search("6061", required_properties=[])
    hit = osl.search(condition_id="gc-cortis-ht-c")[0]
    assert hit.family == "GRCop-42"
    assert (
        osl.search(
            form=hit.form,
            state=hit.state,
            surface=hit.surface,
            orientation=hit.orientation,
        )[0]
        == hit
    )


def test_temperature_search_keeps_only_exact_common_support():
    import numpy as np

    from opensolids.units import UREG

    row = osl.search(
        "CuCrZr", required_properties="k", temperature=UREG.Quantity([25, 100], "degC")
    )
    assert [h.id for h in row] == ["cucrzr-lpbf-bhandari"]
    assert len(osl.search("CuCrZr", required_properties="k", temperature=298.15)) == 5
    assert not osl.search(
        "CuCrZr", required_properties="k", temperature=np.nextafter(298.15, 300)
    )
    assert not osl.search("GRCop-42", required_properties="k", temperature=77)
    assert len(osl.search("GRCop-42", required_properties="k", temperature=40)) == 2
    assert (
        len(
            osl.search(
                "Inconel 718 AM", required_properties=["k", "cp"], temperature=323.15
            )
        )
        == 1
    )
    assert not osl.search(
        "Inconel 718 AM", required_properties=["k", "cp"], temperature=298.15
    )
    assert (
        len(osl.search("Inconel 718 AM", required_properties="k", temperature=298.15))
        == 1
    )
    assert not osl.search("Inconel 718 AM", required_properties="k", temperature=77)
    assert (
        len(osl.search("ss316", required_properties=["k", "E"], temperature=[77, 294]))
        == 1
    )
    assert not osl.search(
        "ss316", required_properties=["k", "E"], temperature=[77, 295]
    )
    assert [h.id for h in osl.search(grade="C10100")] == ["c101-annealed-krishna"]
    with pytest.raises(ValueError):
        osl.search(temperature=1)
    for bad in ([], False, -1, np.inf, 300 * UREG.second):
        with pytest.raises((TypeError, ValueError)):
            osl.search("x", required_properties="k", temperature=bad)


@pytest.mark.parametrize(
    "options",
    [
        {"include_unavailable": "False"},
        {"include_provider_records": 1},
        {"required_properties": [1, "foo"]},
        {"required_properties": [[]]},
    ],
)
def test_search_refuses_invalid_switches_and_properties(options):
    with pytest.raises(TypeError):
        osl.search("SS316L", **options)


def test_series_labels_and_grade_are_separate():
    all_42 = osl.search(grade="GRCop-42", required_properties="k")
    assert len(all_42) == 9
    discs = osl.search(grade="GRCop-42", surface="600-mesh SiC ground, graphite-coated")
    assert len(discs) == 7
    assert {osl.describe(hit.id)["metadata"]["series_label"] for hit in discs} == {
        f"GRCop-42-{i}" for i in range(1, 8)
    }
    assert len(osl.search(grade="316L")) == 5
    assert len(osl.search(grade="316")) == 1
    assert len(osl.search(grade="6061")) == 9
    assert len(osl.search(grade="AlSi10Mg")) == 3
    assert len(osl.search(grade="Inconel 625")) == 9
    assert len(osl.search("grcop-42", surface="as-built, Ra 15–20 µm")) == 2
