import itertools

import pytest

import opensolids as osl
from opensolids.providers import (
    CuratedPublicProvider,
    MilHdbk5Provider,
    NISTCryoProvider,
    NTRSOpenAPIProvider,
)


@pytest.mark.parametrize(
    "query, expected",
    [
        ("ss316", "ss316"),
        ("316 stainless", "ss316"),
        ("UNS S31600", "ss316"),
        ("al6061-t6", "al-6061-t6"),
        ("Al 6061 T6", "al-6061-t6"),
        ("6061–T6", "al-6061-t6"),
        ("OFHC Copper RRR100", "ofhc-rrr100"),
        ("gc-cortis-ht-c", "grcop-42-lpbf-ht-k"),
        ("kt-ss-316l-ded", "ss316l-ded-bhandari"),
    ],
)
def test_canonical_material_lookup_by_alias(query, expected):
    mat = osl.material(query)
    assert mat.id == expected and mat.query == query
    assert osl.material(expected).query == expected


@pytest.mark.parametrize(
    "query, expected_id",
    [
        ("316L", "ss316l"),
        ("UNS S31603", "ss316l"),
        ("SS316L", "ss316l"),
        ("316L AM", "ss316l-am"),
        ("SS316L AM", "ss316l-am"),
        ("316/316L", "ss316-316l"),
        ("316 AM", "ss316-am"),
        ("6061 AM", "al-6061-am"),
        ("Al6061-T6511", "al-6061-t6511"),
        ("AlSi10Mg", "alsi10mg"),
        ("GRCop42 AM", "grcop-42-am"),
        ("GRCop-84 AM", "grcop-84-am"),
        ("Inconel 718 AM", "in718-am"),
        ("IN625", "in625"),
        ("Inconel 625 AM", "in625-am"),
        ("CuCrZr AM", "cucrzr-am"),
        ("C10100", "c101"),
        ("C11000", "c110"),
        ("C101", "c101"),
        ("C110", "c110"),
    ],
)
def test_no_grade_process_or_temper_substitution(query, expected_id):
    with pytest.raises(osl.MaterialUnavailableError) as error:
        osl.material(query)
    assert error.value.canonical_id == expected_id
    assert error.value.reason
    for alt in error.value.candidates:
        assert (
            osl.material(alt).metadata["family"]
            == osl.default_registry().canonical_specs[expected_id].family
        )
        if expected_id.endswith("-am"):
            assert osl.material(alt).metadata["route"] in {"LPBF", "DED"}


@pytest.mark.parametrize("query", ["T6511", "T6", "6061", "al6061", "GrCop", "gr cop"])
def test_ambiguous_families_and_bare_tempers_raise(query):
    with pytest.raises(osl.AmbiguousMaterialError):
        osl.material(query)


@pytest.mark.parametrize(
    "query",
    ["SS316λ", "ss316*", "SS316!", "unknown:ss316", "316L modified", "316\u200bL"],
)
def test_qualifiers_are_never_erased(query):
    with pytest.raises(KeyError):
        osl.material(query)


def test_explicit_grade_discovery_and_copper_variants():
    for query, key in (
        ("C10100", "c101"),
        ("C11000", "c110"),
        ("C110 AM", "c110-am"),
        ("T6511", "al-6061-t6511"),
    ):
        hits = osl.search(query, include_unavailable=True)
        unsupported = [h for h in hits if h.unavailable_reason]
        assert {h.id for h in unsupported} == (
            {"c110", "c110-am"} if key == "c110" else {key}
        )
        assert all(not h.property_coverage for h in unsupported)
    assert not osl.search("c110", required_properties=["k"])
    assert [h.id for h in osl.search("c101", required_properties=["k"])] == [
        "c101-annealed-krishna"
    ]
    copper = osl.material("c101-annealed-krishna")
    assert copper.k([300, 873]).tolist() == [397, 350]
    for T in (77, 293.15, 500):
        with pytest.raises(ValueError):
            copper.k(T)
    assert (
        copper.sources[0]
        .metadata["sha256_basis"]
        .startswith("The original HTML is unarchived")
    )
    assert len(osl.search(family="OFHC", required_properties="k")) == 5
    assert osl.material("ofhc-rrr50").k(77) != osl.material("ofhc-rrr100").k(77)
    for rrr in (50, 100, 150, 300, 500):
        assert osl.material(f"ofhc-rrr{rrr}").available_properties() == ["k"]


def test_no_fallback_to_wrought_or_unreviewed_strength():
    for mid in ("ss304", "ss316", "al-6061-t6"):
        mat = osl.material(mid)
        assert set(mat.available_properties()) == {"E", "cp", "eps_th", "k"}
        assert mat.curve("k").metadata["source_provider"] == "nist-cryo"
        assert mat.curve("k").valid_T_max == 300
        with pytest.raises(KeyError):
            mat.sigma_y(293.15)
        with pytest.raises(KeyError):
            mat.diffusivity(293.15)
    assert all(s.route == "LPBF" for s in osl.search(family="IN718", route="LPBF"))
    assert {
        s.id for s in osl.search(family="SS316L", route="LPBF", required_properties="k")
    } == {
        "ss316l-lpbf-fresh-eichler",
        "ss316l-lpbf-horizontal-eichler",
        "ss316l-lpbf-upright-eichler",
    }
    assert not osl.search(
        family="SS316L", route="LPBF", required_properties="k", temperature=298.15
    )
    assert [s.id for s in osl.search(family="SS316L", route="DED")] == [
        "ss316l-ded-bhandari"
    ]


def test_registry_subsets_empty_order_and_pinned_revisions():
    packs = [
        p().snapshot()
        for p in (
            CuratedPublicProvider,
            MilHdbk5Provider,
            NISTCryoProvider,
            NTRSOpenAPIProvider,
        )
    ]
    for mask in itertools.product((False, True), repeat=len(packs)):
        group = [p for p, state in zip(packs, mask) if state]
        reg = osl.ProviderRegistry({p.name: p for p in reversed(group)})
        known = set(osl.list_material_ids(registry=reg))
        assert len(known) == sum(len(p.list_material_ids()) for p in group)
        assert ("ss316" in known) == mask[2]
        assert ("cucrzr-lpbf-dat-zheng" in known) == mask[0]
        assert ("al-6061-t6-rod-continuous-300f-100h" in known) == mask[3]
        for mid in known:
            assert reg.material(mid).data_revision == osl.material(mid).data_revision
        if not mask[2]:
            with pytest.raises(osl.MaterialUnavailableError, match="nist-cryo"):
                reg.material("ss316")
        if not any(mask):
            assert reg.search("") == []
            assert not reg.providers


def test_catalog_no_unresolvable_or_empty_materials():
    ids = set(osl.list_material_ids())
    assert len(ids) == len(osl.search()) and len(ids) > 70
    assert all(":" not in mid for mid in ids)
    raw = set(osl.list_material_ids(include_provider_records=True)) - ids
    assert len(raw) == len(ids)
    for mid in ids | raw:
        mat = osl.material(mid)
        assert mat.sources
        assert mat.available_properties()
        for prop in mat.available_properties():
            assert mat.curve(prop).source_ref in mat.sources


@pytest.mark.parametrize(
    "query",
    [
        "al-6061-t6-rod-continuous -300f 100h",
        "alsi10mg lpbf sr -45deg",
        "ofhc rrr -50",
        "ofhc rrr --100",
        "ofhc-rrr--500",
    ],
)
def test_signed_qualifiers_cannot_resolve_positive_values(query):
    with pytest.raises(ValueError):
        osl.material(query)


@pytest.mark.parametrize(
    "name, expected",
    [
        ("SS316", {"ss316"}),
        (
            "316L AM",
            {
                "ss316l-ded-bhandari",
                "ss316l-lpbf-fresh-eichler",
                "ss316l-lpbf-horizontal-eichler",
                "ss316l-lpbf-upright-eichler",
            },
        ),
        ("ofhc rrr 50", {"ofhc-rrr50"}),
        ("in718-nist", {"in718-nist"}),
        ("C10100", {"c101-annealed-krishna"}),
    ],
)
def test_exact_search_respects_grade_and_rrr(name, expected):
    assert {h.id for h in osl.search(name)} == expected
