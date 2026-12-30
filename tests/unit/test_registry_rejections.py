"""Conflicting provider identities and evidence must fail before publication."""

from types import SimpleNamespace

import pytest

import opensolids as osl
from opensolids._immutable import thaw
from opensolids.providers import NISTCryoProvider
from opensolids.providers.base import ProviderSnapshot
from opensolids.validation import source_from_record


def sample(name="lab", source="study", row="point-1"):
    ref = source_from_record(
        {
            "source_id": source,
            "title": "Single specimen",
            "publisher": "Test lab",
            "url_or_citation_id": "fixture/1",
            "retrieved_at": "2026-01-01",
        }
    )
    point = {"row_id": row, "T_K": 300, "unit_SI": "Pa", "value_SI": 1e8}
    curve = {
        "source_id": source,
        "units": "Pa",
        "valid_T_min": 300,
        "valid_T_max": 300,
        "model": {"type": "discrete", "temperatures": [300], "values": [1e8]},
        "metadata": {"evidence": [point]},
    }
    key = f"{name}:bar"
    material = {
        "id": key,
        "name": "Bar",
        "aliases": [],
        "sources": [source],
        "properties": {"sigma_y": curve},
    }
    return ProviderSnapshot.create(name, "1", {key: material}, {source: ref})


@pytest.mark.parametrize(
    ("name", "source"),
    [("other", "other"), ("other", "lab"), ("study", "other"), ("other", "study")],
)
def test_provider_and_source_withdrawal_targets_must_be_unique(name, source):
    reg = osl.ProviderRegistry({"lab": sample()})
    with pytest.raises(osl.DataIntegrityError, match="shadow|identity conflict"):
        reg.register(sample(name, source, "point-2"))
    assert reg.list_providers() == ["lab"]
    assert reg.withdraw("study", reason="test recall") == ("lab:bar",)


def test_duplicate_external_ids_are_rejected_before_record_lookup():
    provider = SimpleNamespace(name="lab", list_material_ids=lambda: ["lab:x"] * 2)
    with pytest.raises(osl.DataIntegrityError, match="Duplicate material ID"):
        osl.ProviderRegistry().register(provider)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("sources", "Incomplete material record"),
        ("units", "Incomplete curve record"),
        ("hold", "Held or inactive curve"),
        ("fit", "Point evidence requires a discrete representation"),
    ],
)
def test_provider_refuses_damaged_or_misrepresented_point(change, message):
    pack = sample()
    record = thaw(pack.get_material_record("lab:bar"))
    curve = record["properties"]["sigma_y"]
    if change == "sources":
        del record["sources"]
    elif change == "units":
        del curve["units"]
    elif change == "hold":
        curve["metadata"]["hold_ids"] = ["review-1"]
    else:
        curve["valid_T_max"] = 400
        curve["model"] = {"type": "polynomial", "coefficients": [1e8]}
    with pytest.raises(osl.DataIntegrityError, match=message):
        ProviderSnapshot.create("lab", "2", {"lab:bar": record}, pack.source_lookup())


def test_withdrawal_does_not_free_a_reference_row_for_reassignment():
    reg = osl.ProviderRegistry({"lab": sample()})
    assert reg.point("point-1", purpose="reference", units="MPa").value == 100
    with pytest.raises(KeyError, match="Unknown withdrawal target"):
        reg.withdraw("point-1", reason="wrong namespace")
    assert reg.providers["lab"].has_material("lab:bar")
    assert not reg.providers["lab"].has_material("point-1")
    reg.withdraw("lab", reason="recall")
    with pytest.raises(osl.DataIntegrityError, match="Duplicate evidence identifier"):
        reg.register(sample("replacement", "another-study"))
    with pytest.raises(osl.WithdrawnError, match="recall"):
        reg.point("point-1", purpose="reference")
    assert not reg.search("", include_provider_records=True)


def test_reopening_a_snapshot_preserves_the_canonical_withdrawal_reason():
    reg = osl.ProviderRegistry({"nist-cryo": NISTCryoProvider()})
    reg.withdraw("ss316", reason="recheck calibration")
    reopened = osl.ProviderRegistry(reg.providers)
    with pytest.raises(osl.WithdrawnError, match="recheck calibration"):
        reopened.material("UNS S31600")
    assert reopened.material("ss304").id == "ss304"


@pytest.mark.parametrize(
    ("second_id", "revision", "message"),
    [
        ("point-1", "v1", "Evidence exported twice"),
        ("obs-2", "v2", "Multiple revisions"),
    ],
)
def test_verification_checks_the_merged_evidence(
    monkeypatch, second_id, revision, message
):
    reg = osl.ProviderRegistry({"lab": sample()})
    rows = [
        SimpleNamespace(row_id="obs-1", pack_id="a", revision="v1", held=False),
        SimpleNamespace(row_id=second_id, pack_id="a", revision=revision, held=True),
    ]
    monkeypatch.setattr("opensolids.registry.bundled_registry", lambda: reg)
    monkeypatch.setattr(
        osl.observations, "bundled", lambda: SimpleNamespace(find=lambda: rows)
    )
    with pytest.raises(osl.DataIntegrityError, match=message):
        osl.verify_installation()


@pytest.mark.parametrize(
    "version, claim",
    [
        ("0.3.3", "own"),
        (osl.__version__, "own"),
        (osl.__version__, "traversal"),
        (osl.__version__, "empty"),
        (osl.__version__, "duplicate"),
        (osl.__version__, "truncated"),
        (osl.__version__, "malformed"),
    ],
)
def test_installed_legacy_owner_must_be_detected_even_if_shadowed(
    tmp_path, monkeypatch, version, claim
):
    from opensolids.providers._pack_io import verify_pack_ownership

    name = "opensolids_data_nist_cryo"

    def install(folder, version, claim):
        info = f"{name}-{version}.dist-info"
        base = folder / info
        base.mkdir(parents=True)
        (base / "METADATA").write_text(
            f"Metadata-Version: 2.4\nName: {name.replace('_', '-')}\nVersion: {version}\n"
        )
        if claim != "empty":
            rows = [f"{info}/METADATA,,", f"{info}/RECORD,,"]
            if claim == "duplicate":
                rows.append(rows[0])
            if claim == "truncated":
                rows.append("incomplete")
            if claim == "malformed":
                rows.append('"unclosed')
            if claim == "own":
                rows.append(f"{name}/materials/nist_316.json,,")
            if claim == "traversal":
                rows.append(f"{info}/../{name}/materials/nist_316.json,,")
            (base / "RECORD").write_text("\n".join(rows) + "\n")
        monkeypatch.syspath_prepend(str(folder))

    install(tmp_path / "current", osl.__version__, "metadata")
    verify_pack_ownership()
    install(tmp_path / "old", version, claim)
    install(tmp_path / "first", osl.__version__, "metadata")
    with pytest.raises(
        osl.DataIntegrityError, match="Legacy distribution may also own"
    ):
        osl.verify_installation()
