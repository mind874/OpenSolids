"""Failures at the boundaries of installed packs and trusted local providers."""

from __future__ import annotations

import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest

import opensolids as osl
from opensolids import _lock_digest
from opensolids.providers import NISTCryoProvider, _pack_io
from opensolids.providers.base import (
    LocalDataPackProvider,
    ProviderSnapshot,
    snapshot_provider,
)
from opensolids.validation import (
    DataIntegrityError,
    source_from_record,
    source_graph,
    validate_material_record,
)


def source(key="lab:study", **fields):
    return {
        "source_id": key,
        "title": "Conductivity",
        "publisher": "Lab",
        "url_or_citation_id": "report 1",
        "retrieved_at": "2026-01-01",
        **fields,
    }


def sample():
    return {
        "id": "lab:sample",
        "name": "Test coupon",
        "aliases": ["coupon one"],
        "sources": ["lab:study"],
        "properties": {
            "k": {
                "units": "W/(m*K)",
                "source_id": "lab:study",
                "valid_T_min": 300,
                "valid_T_max": 300,
                "model": {"type": "discrete", "temperatures": [300], "values": [25]},
                "metadata": {
                    "evidence": [
                        {
                            "row_id": "test1",
                            "T_K": 300,
                            "value_SI": 25,
                            "unit_SI": "W/(m*K)",
                            "source_id": "lab:study",
                        }
                    ]
                },
            }
        },
    }


def local(directory):
    return LocalDataPackProvider(
        name="lab",
        version="1",
        package_name="_absent_test_lab",
        fallback_path=directory,
    )


@pytest.fixture
def pack(tmp_path):
    folder = tmp_path / "lab"
    for subdir, record in (("materials", sample()), ("sources", source())):
        path = folder / subdir / "data.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(record), encoding="utf-8")
    return folder


def link(path, target):
    try:
        path.symlink_to(target, target_is_directory=target.is_dir())
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlinks unavailable here: {exc}")


@pytest.mark.parametrize(
    "relative",
    [
        ".",
        "materials",
        "sources",
        "sources/data.json",
        "materials/data.json",
        "manifest.json",
        "NOTICE.md",
    ],
)
def test_pack_links_cannot_replace_files_or_directories(pack, tmp_path, relative):
    path = pack / relative
    target = tmp_path / "other"
    if path.exists():
        path.rename(target)
    # A dangling link at an optional path also fails the integrity check.
    link(path, target)
    with pytest.raises(DataIntegrityError, match="linked"):
        _pack_io.read_payload(pack)


def test_imported_package_cannot_hide_a_linked_root(pack, tmp_path, monkeypatch):
    linked = tmp_path / "imported"
    link(linked, pack)
    module = SimpleNamespace(__file__=str(linked / "__init__.py"), __version__="1")
    monkeypatch.setattr("importlib.import_module", lambda name: module)
    with pytest.raises(DataIntegrityError, match="linked"):
        local(tmp_path / "absent").snapshot()


def test_extra_link_and_bad_file_kinds_do_not_yield_partial_snapshots(pack):
    provider = local(pack)
    extra = pack / "materials" / "extra.json"
    link(extra, pack / "materials" / "data.json")
    with pytest.raises(DataIntegrityError, match="linked"):
        provider.snapshot()
    extra.unlink()
    extra.mkdir()
    with pytest.raises(DataIntegrityError):
        provider.snapshot()
    extra.rmdir()
    assert provider.list_material_ids() == ["lab:sample"]
    assert provider.search("coupon one")[0].id == "lab:sample"
    assert not provider.search("other")


def test_bad_provider_directories(pack, tmp_path):
    missing = tmp_path / "missing"
    with pytest.raises(DataIntegrityError, match="Missing data directory"):
        _pack_io.read_payload(missing)
    with pytest.raises(DataIntegrityError, match="Missing provider"):
        local(missing).snapshot()
    (pack / "materials").rename(tmp_path / "saved")
    (pack / "materials").write_text("not a directory", encoding="utf-8")
    with pytest.raises(DataIntegrityError):
        local(pack).snapshot()


@pytest.mark.parametrize(
    "module",
    [
        SimpleNamespace(__file__=None),
        SimpleNamespace(__file__="/unused.py", __version__="2"),
    ],
)
def test_unusable_import_never_silently_falls_back(pack, monkeypatch, module):
    monkeypatch.setattr("importlib.import_module", lambda name: module)
    with pytest.raises(DataIntegrityError):
        local(pack).snapshot()


def test_builtin_package_binding_precedes_fallback(pack):
    provider = NISTCryoProvider()
    provider.package_name = "_absent_test_lab"
    provider.fallback_path = pack
    with pytest.raises(DataIntegrityError, match="Invalid built-in"):
        provider.snapshot()


@pytest.mark.parametrize(
    "problem",
    [
        "missing",
        "link",
        "digest",
        "version",
        "not_object",
        "missing_pack",
        "missing_manifest",
    ],
)
def test_data_lock_is_required_structure_checked_and_byte_pinned(
    tmp_path, monkeypatch, problem
):
    lock = tmp_path / "data-lock.json"
    original = Path(_lock_digest.__file__).with_name("data-lock.json")
    data = json.loads(original.read_bytes())
    monkeypatch.setattr(
        _pack_io, "__file__", str(tmp_path / "providers" / "_pack_io.py")
    )
    if problem == "link":
        link(lock, original)
    elif problem == "digest":
        lock.write_bytes(original.read_bytes() + b" ")
    elif problem != "missing":
        if problem == "version":
            data["version"] = "other"
        elif problem == "not_object":
            data = []
        elif problem == "missing_manifest":
            del data["packs"]["nist-cryo"]["files"]["manifest.json"]
        else:
            del data["packs"]["mil-hdbk-5"]
        raw = json.dumps(data).encode()
        lock.write_bytes(raw)
        # Simulate a malformed release whose generated digest matches its bytes.
        monkeypatch.setattr(_lock_digest, "DATA_LOCK_SHA256", sha256(raw).hexdigest())
    with pytest.raises(DataIntegrityError):
        _pack_io.data_lock()


def test_read_failure_keeps_the_file_name_and_cause(pack, monkeypatch):
    path = pack / "sources/data.json"
    real_read = Path.read_bytes

    def refuse_one_file(self):
        if self == path:
            raise PermissionError("unreadable")
        return real_read(self)

    monkeypatch.setattr(Path, "read_bytes", refuse_one_file)
    with pytest.raises(DataIntegrityError, match="data.json") as raised:
        local(pack).snapshot()
    assert isinstance(raised.value.__cause__, PermissionError)


@pytest.mark.parametrize(
    "payload", [b"null", b"[]", b'{"id":true}', b'{"id":', b"\xffbad"]
)
def test_material_envelopes_require_an_object_and_readable_json(pack, payload):
    (pack / "materials/data.json").write_bytes(payload)
    with pytest.raises(DataIntegrityError):
        local(pack).snapshot()


@pytest.mark.parametrize(
    "overrides",
    [
        {"provider": "other"},
        {"version": "2"},
        {"record_counts": None},
        {"record_counts": {"materials": True, "sources": 1}},
        {"record_counts": {"materials": 1, "sources": 1.0}},
    ],
)
def test_optional_local_manifest_is_binding_if_present(pack, overrides):
    manifest = {
        "provider": "lab",
        "version": "1",
        "record_counts": {"materials": 1, "sources": 1},
        **overrides,
    }
    (pack / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(DataIntegrityError):
        local(pack).snapshot()


def test_explicitly_empty_pack_can_omit_empty_record_directories(tmp_path):
    manifest = {
        "provider": "lab",
        "version": "1",
        "status": "empty",
        "record_counts": {"materials": 0, "sources": 0},
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert local(tmp_path).list_material_ids() == []


@pytest.mark.parametrize(
    "raw",
    [
        None,
        source(title=" "),
        source(organization=["Lab"]),
        source(metadata=[]),
        source(metadata={"source_id": "other"}),
        source(parent_source_id="lab:a", metadata={"parent_source_id": "lab:b"}),
        source(metadata={"dependencies": "lab:missing"}),
        source(metadata={"source_ids": ["lab:other", "lab:other"]}),
    ],
)
def test_source_envelope_and_dependencies_checked_before_registration(pack, raw):
    (pack / "sources/data.json").write_text(json.dumps(raw), encoding="utf-8")
    registry = osl.ProviderRegistry()
    with pytest.raises(DataIntegrityError):
        registry.register(local(pack))
    assert registry.list_providers() == []


def test_ledger_alias_cannot_disguise_a_distinct_held_source(pack):
    raw = sample()
    raw["properties"]["k"]["metadata"]["evidence"][0]["source_id"] = "lab:blocked"
    (pack / "materials/data.json").write_text(json.dumps(raw), encoding="utf-8")
    sources = [
        source(metadata={"ledger_ids": ["lab:blocked"]}),
        source("lab:blocked", held=True),
    ]
    (pack / "sources/data.json").write_text(json.dumps(sources), encoding="utf-8")
    with pytest.raises(DataIntegrityError, match="ledger"):
        osl.ProviderRegistry({"lab": local(pack)})


def test_external_ledger_labels_coexist_with_real_dependencies(pack):
    raw = sample()
    raw["properties"]["k"]["metadata"]["evidence"][0]["source_id"] = "publication-123"
    (pack / "materials/data.json").write_text(json.dumps(raw), encoding="utf-8")
    sources = [
        source(
            metadata={"ledger_ids": ["publication-123"]},
            instrument_source_id="lab:sensor",
        ),
        source("lab:sensor", dependencies=["lab:certificate"]),
        source("lab:certificate"),
    ]
    (pack / "sources/data.json").write_text(json.dumps(sources), encoding="utf-8")
    p = local(pack)
    registry = osl.ProviderRegistry({"lab": p})
    handle = registry.material("lab:sample")
    assert handle.k(300) == 25
    assert p.snapshot().dependencies("lab:sample") == (
        "lab:certificate",
        "lab:sensor",
        "lab:study",
    )
    with pytest.raises(ValueError, match="reason"):
        registry.withdraw("lab:certificate", reason=" ")
    assert handle.k(300) == 25
    registry.withdraw("lab:certificate", reason="Instrument recalibration")
    assert not p.source_lookup()
    with pytest.raises(osl.WithdrawnError):
        handle.k(300)


def test_invalid_source_keys_never_enter_the_dependency_graph():
    ref = source_from_record(source())
    with pytest.raises(DataIntegrityError):
        source_graph({"lab:wrong": ref})
    with pytest.raises(DataIntegrityError):
        ProviderSnapshot.create("lab", "1", {}, {"lab:wrong": ref})


@pytest.mark.parametrize(("name", "version"), [("lab:sub", "1"), ("lab", " ")])
def test_invalid_provider_identity(name, version):
    with pytest.raises(DataIntegrityError):
        ProviderSnapshot.create(name, version, {}, {})


def test_source_and_material_cannot_compete_for_the_same_withdrawal_key():
    with pytest.raises(DataIntegrityError, match="shadows"):
        ProviderSnapshot.create(
            "lab",
            "1",
            {"lab:sample": sample()},
            {"lab:sample": source_from_record(source("lab:sample"))},
        )


def test_custom_snapshot_must_retain_a_withdrawal_ledger(pack):
    with pytest.raises(DataIntegrityError):
        snapshot_provider(replace(local(pack).snapshot(), _withdrawals=None))


@pytest.mark.parametrize("field", ["materials", "sources"])
def test_custom_provider_cannot_supply_an_array_in_place_of_a_mapping(field):
    fields = {"materials": {}, "sources": {}, field: []}
    with pytest.raises(DataIntegrityError):
        ProviderSnapshot.create("lab", "1", **fields)


@pytest.mark.parametrize(
    "patch",
    [
        {"sources": ["lab:study", "lab:extra"]},
        {"properties": {"k": []}},
        {"properties": {"k": {}}},
        {"properties": {"unknown": sample()["properties"]["k"]}},
        {"aliases": ["a", "a"]},
        {"notes": {"comment": 1}},
    ],
)
def test_standalone_record_validation_rejects_unresolved_or_invalid_entries(patch):
    with pytest.raises(DataIntegrityError):
        validate_material_record({**sample(), **patch})


@pytest.mark.parametrize("part", ["curve", "point", "point metadata"])
def test_upstreams_must_be_declared_where_they_can_be_traced(part):
    raw = sample()
    curve = raw["properties"]["k"]
    point = curve["metadata"]["evidence"][0]
    target = {
        "curve": curve,
        "point": point,
        "point metadata": point.setdefault("metadata", {}),
    }[part]
    target["calibration_source_id"] = "lab:undeclared"
    with pytest.raises(DataIntegrityError):
        validate_material_record(raw)
