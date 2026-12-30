import pytest

import opensolids as osl
from opensolids.providers import MilHdbk5Provider


def test_registry_material_resolution_from_each_provider():
    assert (
        osl.material("curated-public:cucrzr-lpbf-dat-zheng").metadata["family"]
        == "CuCrZr"
    )
    assert osl.material("nist-cryo:oxygen-free-copper").name == "Oxygen-Free Copper"
    rod = osl.material("ntrs:20040035594:al-6061-t6-rod-continuous-300f-100h")
    assert rod.metadata["family"] == "Al6061-T6"
    assert MilHdbk5Provider().list_material_ids() == []
    with pytest.raises(osl.WithdrawnError):
        osl.material("mil-hdbk-5:H:inconel-718")


def test_search_with_provider_records_does_not_change_selection():
    base = osl.search("IN718")
    assert len(base) > 1 and all(m.provider == "canonical" for m in base)
    combined = osl.search("IN718", include_provider_records=True)
    assert combined[: len(base)] == base
    assert len(combined) > len(base)
    with pytest.raises(osl.AmbiguousMaterialError):
        osl.material("IN718")
