from __future__ import annotations

import importlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

import opensolids as osl
from opensolids.canonical_catalog import (
    CANONICAL_MATERIALS_BY_ID,
    build_canonical_lookup,
)
from opensolids.providers import CuratedPublicProvider, NISTCryoProvider
from opensolids.providers.base import LocalDataPackProvider, ProviderSnapshot
from opensolids.validation import (
    source_from_record,
    strict_json,
    validate_material_record,
)


def source(sid="lab:measurement", **metadata):
    return {
        "source_id": sid,
        "title": "Controlled test",
        "publisher": "Test lab",
        "url_or_citation_id": "test/1",
        "retrieved_at": "2026-01-01",
        "metadata": metadata,
    }


def record():
    return {
        "id": "lab:bar",
        "name": "Test bar",
        "aliases": ["test bar 1"],
        "sources": ["lab:measurement"],
        "properties": {
            "k": {
                "units": "W/(m*K)",
                "valid_T_min": 250,
                "valid_T_max": 350,
                "source_id": "lab:measurement",
                "model": {"type": "polynomial", "coefficients": [75]},
            }
        },
    }


def local(folder: Path, *, sources=None, records=None):
    materials_dir = folder / "materials"
    sources_dir = folder / "sources"
    materials_dir.mkdir()
    sources_dir.mkdir()
    if sources is None:
        sources = [source()]
    if records is None:
        records = [record()]
    (sources_dir / "sources.json").write_text(json.dumps(sources))
    for i, item in enumerate(records):
        (materials_dir / f"{i}.json").write_text(json.dumps(item))
    return LocalDataPackProvider(
        name="lab", version="1", package_name="_absent_lab", fallback_path=folder
    )


@pytest.mark.parametrize(
    "data",
    [
        '{"a":1,"a":2}',
        '{"n":NaN}',
        '{"n":1e500}',
        '{"n":1e-500}',
        '{"T":300.0000000000000000001}',
        "[Infinity]",
        "[-Infinity]",
    ],
)
def test_invalid_json_is_rejected(data):
    with pytest.raises(osl.DataIntegrityError):
        strict_json(data)


@pytest.mark.parametrize(
    "sources,records",
    [
        ([], None),
        ([source(), source()], None),
        (None, [record(), record()]),
        ([source(parent_source_ids=["lab:absent"])], None),
        ([source(low_temperature_source_id="lab:absent")], None),
        ([source(dependencies=["lab:measurement"])], None),
        (
            [
                source(dependencies=["lab:a"]),
                source("lab:a", dependencies=["lab:measurement"]),
            ],
            None,
        ),
        (None, [{**record(), "id": "nist-cryo:lab"}]),
        (None, [{**record(), "sources": []}]),
        (None, [{**record(), "sources": ["lab:measurement", "lab:absent"]}]),
        (None, [{**record(), "aliases": ["316L"]}]),
        (None, [{**record(), "active": "false"}]),
        (None, [{**record(), "properties": {}}]),
        (None, [{**record(), "metadata": {"upstream_source_ids": ["lab:absent"]}}]),
        (None, [{**record(), "density_ref": -1}]),
    ],
)
def test_invalid_registration_is_atomic(tmp_path, sources, records):
    registry = osl.ProviderRegistry()
    with pytest.raises(ValueError):
        registry.register(local(tmp_path, records=records, sources=sources))
    assert registry.search("") == []
    assert not registry.list_providers()


def test_contradictory_catalog_aliases_fail():
    first = CANONICAL_MATERIALS_BY_ID["ss316"]
    second = CANONICAL_MATERIALS_BY_ID["ss316l"]
    with pytest.raises(ValueError, match="Contradictory"):
        build_canonical_lookup([first, replace(second, aliases=("UNS S31600",))])
    with pytest.raises(ValueError, match="Duplicate"):
        build_canonical_lookup([first, first])


@pytest.mark.parametrize("where", ["material", "source", "upstream", "hold"])
def test_inactive_closure(tmp_path, where):
    raw = record()
    raw["active"] = where != "material"
    sources = [
        source(active=where != "source", dependencies=["lab:calibration"]),
        source(
            "lab:calibration",
            active=where != "upstream",
            review_status="hold" if where == "hold" else "reference",
        ),
    ]
    p = local(tmp_path, sources=sources, records=[raw])
    assert not p.has_material("lab:bar")
    assert not p.list_material_ids()
    reg = osl.ProviderRegistry({"lab": p})
    with pytest.raises(osl.WithdrawnError):
        reg.material("lab:bar")
    assert not reg.search("", include_provider_records=True)


def test_dependency_withdrawal_is_transitive_and_sticky(tmp_path):
    provider = local(
        tmp_path,
        sources=[
            source(parent_source_ids=["lab:calibration"]),
            source("lab:calibration", parent_source_ids=["lab:instrument"]),
            source("lab:instrument"),
        ],
    )
    reg = osl.ProviderRegistry({"lab": provider})
    mat = reg.material("lab:bar")
    curve = mat.curve("k")
    direct = curve.model.evaluate
    result = mat.evaluate("k", 300, purpose="reference")
    assert {s.source_id for s in result.sources} == {
        "lab:measurement",
        "lab:calibration",
        "lab:instrument",
    }
    assert result.value == 75.0
    clone = osl.ProviderRegistry(reg.providers)
    assert reg.withdraw("lab:instrument", reason="calibration revoked") == ("lab:bar",)
    for call in [mat.k, curve, direct]:
        with pytest.raises(osl.WithdrawnError):
            call(300)
    for stale in [reg, clone, osl.ProviderRegistry(reg.providers)]:
        with pytest.raises(osl.WithdrawnError):
            stale.material("lab:bar")
        assert not stale.search("bar", include_provider_records=True)
    assert not provider.has_material("lab:bar") and not provider.source_lookup()
    assert result.value == 75.0  # a recorded historical answer retains its revision


def test_curve_dependencies_are_checked_and_retained(tmp_path):
    raw = record()
    raw["sources"].append("lab:calibration")
    raw["properties"]["k"]["metadata"] = {"upstream_source_ids": ["lab:calibration"]}
    provider = local(
        tmp_path, records=[raw], sources=[source(), source("lab:calibration")]
    )
    reg = osl.ProviderRegistry({"lab": provider})
    mat = reg.material("lab:bar")
    assert len(mat.evaluate("k", 300, purpose="reference").sources) == 2
    assert reg.withdraw("lab:calibration", reason="bad instrument") == ("lab:bar",)
    with pytest.raises(osl.WithdrawnError):
        mat.k(300)


def test_provider_id_cannot_replace_or_forge_locked_content(tmp_path):
    pack = local(tmp_path)
    reg = osl.ProviderRegistry({"lab": pack})
    with pytest.raises(ValueError, match="Duplicate provider"):
        reg.register(pack)
    with pytest.raises(ValueError):
        osl.ProviderRegistry({"other": pack})
    fake = ProviderSnapshot.create("nist-cryo", "0.5.1", {}, {})
    with pytest.raises(osl.DataIntegrityError):
        reg.register(fake)
    assert reg.material("lab:bar").k(300) == 75.0


def test_provider_and_source_objects_never_leak_mutations():
    reg = osl.ProviderRegistry()
    p = CuratedPublicProvider()
    reg.register(p)
    mat = reg.material("gc-cortis-ht-c")
    src = mat.sources[0]
    with pytest.raises(TypeError):
        mat.curve("k").metadata["evidence"][0]["value"] = 0
    with pytest.raises(TypeError):
        src.metadata["year"] = 1960
    with pytest.raises((FrozenInstanceError, AttributeError)):
        mat.name = "altered"
    with pytest.raises(TypeError):
        reg.providers["other"] = p
    with pytest.raises(TypeError):
        reg.canonical_lookup["316l"] = "ss316"
    with pytest.raises(TypeError):
        p.get_material_record("curated-public:grcop-42-lpbf-ht-k")["properties"]["k"][
            "model"
        ]["values"][0] = 0
    detached = mat.evaluate("k", 40, purpose="reference").as_dict()
    detached["evidence"][0]["value_SI"] = -1
    src.as_dict()["metadata"]["year"] = 0
    assert reg.material(mat.id).k(40) == 252.4
    assert src.metadata["year"] == "2025"


def test_mutable_external_provider_is_detached():
    raw = record()

    class External:
        name = "lab"
        version = "one"

        def list_material_ids(self):
            return [raw["id"]]

        def get_material_record(self, key):
            return raw

        def source_lookup(self):
            return {"lab:measurement": source_from_record(source())}

    registry = osl.ProviderRegistry()
    osl.register_provider(External(), registry=registry)
    raw["properties"]["k"]["model"]["coefficients"][0] = 1
    assert registry.material("lab:bar").k(300) == 75


def test_concurrent_loaders_and_reads(tmp_path):
    provider = local(tmp_path)
    with ThreadPoolExecutor(max_workers=8) as pool:
        snapshots = list(pool.map(lambda _: provider.snapshot(), range(64)))
        assert len({id(x) for x in snapshots}) == 1
        results = list(pool.map(lambda _: osl.material("SS 316").k(77), range(64)))
        assert len(set(results)) == 1


@pytest.mark.parametrize("change", ["edit", "extra", "delete", "count", "swap"])
def test_bundled_pack_corruption_fails_closed(tmp_path, monkeypatch, change):
    provider = NISTCryoProvider()
    folder = tmp_path / "modified"
    shutil.copytree(provider._resolve_base_path(), folder)
    monkeypatch.setattr(provider, "_resolve_base_path", lambda: folder)
    target = folder / "materials/nist_316.json"
    if change == "edit":
        target.write_text(target.read_text().replace("Stainless", "Modified"))
    elif change == "extra":
        (folder / "sources/extra.json").write_text("[]")
    elif change == "delete":
        target.unlink()
    elif change == "count":
        (folder / "manifest.json").write_text("{}")
    else:
        target.write_bytes((folder / "materials/nist_304.json").read_bytes())
    with pytest.raises(osl.DataIntegrityError, match="Unrecognized"):
        provider.snapshot()


def test_provider_import_failure_is_not_hidden_by_checkout_fallback(
    tmp_path, monkeypatch
):
    provider = local(tmp_path)

    def broken(name):
        raise ModuleNotFoundError("missing internal dependency", name="helper")

    monkeypatch.setattr(importlib, "import_module", broken)
    with pytest.raises(ModuleNotFoundError, match="internal"):
        provider.snapshot()


def test_missing_upstream_reference_without_registry():
    invalid = record()
    invalid["properties"]["k"]["metadata"] = {"upstream_source_ids": ["lab:nope"]}
    with pytest.raises(osl.DataIntegrityError, match="Undeclared"):
        validate_material_record(invalid)


def test_stale_provider_digest_and_fabricated_ancestry_are_untrusted():
    from opensolids._immutable import freeze, thaw

    pack = NISTCryoProvider().snapshot()
    records = thaw(pack._records)
    records["nist-cryo:stainless-steel-316"]["properties"]["k"]["model"][
        "coefficients"
    ][0] += 1
    forged = replace(pack, _records=freeze(records))
    with pytest.raises(osl.DataIntegrityError, match="Stale revision"):
        osl.ProviderRegistry({"nist-cryo": forged})
    no_graph = replace(pack, _ancestors={})
    assert osl.ProviderRegistry({"nist-cryo": no_graph}).material("ss316").k(
        100
    ) == osl.material("ss316").k(100)


def test_source_cannot_shadow_canonical_withdrawal(tmp_path):
    raw = record()
    raw["sources"] = ["ss316"]
    raw["properties"]["k"]["source_id"] = "ss316"
    provider = local(tmp_path, sources=[source("ss316")], records=[raw])
    with pytest.raises(osl.DataIntegrityError, match="shadows"):
        osl.ProviderRegistry({"lab": provider})


@pytest.mark.parametrize(
    "fields",
    [
        {"active": False},
        {"hold_ids": ["blocked"]},
        {"status": "empty"},
        {"status": "staged"},
        {"metadata": {"review_status": "withdrawn"}},
    ],
)
def test_reject_unreleased_manifest(tmp_path, fields):
    provider = local(tmp_path)
    manifest = {
        "version": "1",
        "provider": "lab",
        "status": "reference",
        "record_counts": {"materials": 1, "sources": 1},
        **fields,
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(osl.DataIntegrityError):
        provider.snapshot()


def test_negative_numeric_permission_cannot_be_activated(tmp_path):
    provider = local(tmp_path, sources=[source(safe_for_numeric_extraction=False)])
    assert not provider.has_material("lab:bar")
    with pytest.raises(osl.WithdrawnError):
        provider.get_material_record("lab:bar")


@pytest.mark.parametrize(
    "field, conflict",
    [
        ("condition_id", "other"),
        ("process", "wrought"),
        ("route", ["LPBF"]),
        ("orientation", "45 deg"),
        ("heat_treatment", "aged"),
        ("form", "wire"),
    ],
)
def test_curve_identity_cannot_contradict_record(tmp_path, field, conflict):
    raw = record()
    raw["metadata"] = {
        "condition_id": "lab-1",
        "route": "LPBF",
        "orientation": "vertical",
        "form": "bar",
        "state": "as-built",
    }
    raw["properties"]["k"]["metadata"] = {field: conflict}
    with pytest.raises(osl.DataIntegrityError):
        osl.ProviderRegistry({"lab": local(tmp_path, records=[raw])})


@pytest.mark.parametrize("bad", [{"source_id": "study2"}, {"condition_id": "C"}])
def test_evidence_identity_must_match_source_and_condition(tmp_path, bad):
    raw = record()
    raw["metadata"] = {"condition_id": "A"}
    evidence = {
        "source_id": "study1",
        "condition_id": "A",
        "T_K": 250,
        "row_id": "sample",
        "value_SI": 75,
        "unit_SI": "W/(m*K)",
        **bad,
    }
    raw["properties"]["k"].update(
        model={"type": "discrete", "temperatures": [250], "values": [75]},
        valid_T_max=250,
        metadata={"condition_id": "A", "evidence": [evidence]},
    )
    pack = local(tmp_path, records=[raw], sources=[source(ledger_ids=["study1"])])
    with pytest.raises(osl.DataIntegrityError):
        osl.ProviderRegistry({"lab": pack})


@pytest.mark.parametrize(
    "fields",
    [
        {"withdrawn": True},
        {"held": True},
        {"inactive": True},
        {"safe_for_numeric_extraction": None},
        {"held": "false"},
    ],
)
def test_negative_state_cannot_be_overridden_by_active(tmp_path, fields):
    provider = local(tmp_path, sources=[{**source(active=True), **fields}])
    assert not provider.has_material("lab:bar")
    assert not provider.source_lookup()


@pytest.mark.parametrize(
    "name", ["surface", "grade", "condition_id", "orientation", "route"]
)
def test_contradictory_top_level_identity_cannot_be_lost(tmp_path, name):
    raw = record()
    raw["metadata"] = {name: "A"}
    raw["properties"]["k"][name] = "B"
    with pytest.raises(osl.DataIntegrityError):
        osl.ProviderRegistry({"lab": local(tmp_path, records=[raw])})


def test_undeclared_parents_and_material_fields_cannot_be_lost(tmp_path):
    omitted = {**source(), "calibration_source_id": "lab:missing"}
    with pytest.raises(osl.DataIntegrityError, match="Missing sources"):
        local(tmp_path, sources=[omitted]).snapshot()
    for key in ("condition_id", "calibration_source_id"):
        with pytest.raises(osl.DataIntegrityError):
            validate_material_record({**record(), key: "untracked"})


def test_alias_rechecked_when_adding_provider(tmp_path):
    raw = {**record(), "aliases": ["cucrzr-lpbf-dat-zheng"]}
    registry = osl.ProviderRegistry({"lab": local(tmp_path, records=[raw])})
    with pytest.raises(osl.DataIntegrityError, match="Conflicting provider alias"):
        registry.register(CuratedPublicProvider())
    assert registry.list_providers() == ["lab"]
    assert registry.material("lab:bar").k(300) == 75
