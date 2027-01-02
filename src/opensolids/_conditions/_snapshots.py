"""Versioned, JSON-only snapshots. Restoration never loads executable content."""

from __future__ import annotations

import json
from functools import lru_cache

from .._immutable import thaw
from .._profiles import _LOOKUP, _key, _load, _process
from .._version import __version__
from ..api import material
from ..registry import AmbiguousMaterialError, MaterialUnavailableError
from ..validation import DataIntegrityError
from ._catalog import catalog, observation_digest
from ._identity import digest
from ._select import get
from ._tables import RECLASSIFIED
from ._v080 import REVISIONS


def snapshot(profile):
    """Export the complete data and a content digest including method and version."""
    body = profile.describe()
    for d, record in zip(profile.datasets, body["series"], strict=True):
        if d.equation:
            record["equation_spec"] = thaw(
                material(d.material_ids[0])._properties[d.key]
            )
    if profile.identity.observations:
        rows = profile.observations(include_held=True)
        if observation_digest(rows) != profile.identity.observation_sha256:
            raise DataIntegrityError("The condition's observation inventory changed")
        body["observations"] = {
            "sources": {
                s: next(r.source.as_dict() for r in rows if r.source_id == s)
                for s in sorted({r.source_id for r in rows})
            },
            "pack_revisions": {r.pack_id: r.revision for r in rows},
            "row_ids": [r.row_id for r in rows],
            "held_row_ids": [r.row_id for r in rows if r.held],
        }
        tests = {
            k: [r.as_dict() for r in records]
            for k, records in (
                ("stress_strain", profile.stress_strain()),
                ("fatigue", profile.fatigue_tests()),
                ("creep", profile.creep_tests()),
            )
            if records
        }
        if tests:
            body["tests"] = tests
    if models := profile.published_models():
        body["published_models"] = [model.snapshot() for model in models]
    body.update(schema="opensolids.material/1")
    body = json.loads(json.dumps(body, allow_nan=False))
    return {**body, "sha256": digest(body)}


def restore(document):
    """Verify an export against its original library build. Never reselect by alloy."""
    if (
        not isinstance(document, dict)
        or document.get("schema") != "opensolids.material/1"
    ):
        raise ValueError("Expected an opensolids.material/1 JSON object")
    body = dict(document)
    checksum = body.pop("sha256", None)
    if checksum != digest(body):
        raise DataIntegrityError("Snapshot checksum mismatch")
    if body.get("code_version") != __version__:
        raise DataIntegrityError(
            "Use the original OpenSolids version for this snapshot"
        )
    ident = body["condition_id"]
    if ident.startswith(("user:", "composite:", "interface:")):
        from ._custom import restore_experimental

        result = restore_experimental(body)
    else:
        result = get(
            ident,
            mode=body["mode"],
            interpolation=body["interpolation"],
            source=body.get("source_filter"),
        )
    if snapshot(result)["sha256"] != checksum:
        raise DataIntegrityError(
            "Snapshot does not match the condition and dataset pins"
        )
    return result


@lru_cache(maxsize=1)
def _owners():
    refs = {}
    ids = {}
    legacy = {}
    for key, data in catalog().items():
        for mid in data.identity.references:
            refs[mid] = key
        for d in data.datasets:
            for group in d.row_ids:
                for uid in group:
                    ids[uid] = key
            if key.startswith("table:"):
                legacy[d.source.identifier, d.key] = key

    return refs, ids, legacy


def migration(name: str, *, process=None):
    """Locate historical inputs without evaluating or recombining them."""
    key = _key(name)
    branch = _process(process)
    matches = tuple(
        dict.fromkeys(
            e
            for (word, p), e in _LOOKUP.items()
            if word == key and (not branch or branch == p)
        )
    )
    if name in REVISIONS and (not branch or name in matches):
        matches = (name,)
    if not matches:
        raise MaterialUnavailableError(
            name, "Unknown historical profile. Use an exact 0.8.0 profile name."
        )
    if len(matches) > 1:
        raise AmbiguousMaterialError(
            name, "Specify the historical profile branch.", candidates=matches
        )
    old = _load(matches[0])
    refs, rows, standalone = _owners()
    mapping = []
    for i, d in enumerate(old._series, 1):
        if d.material_ids:
            targets = {refs[mid] for mid in d.material_ids}
        elif d.row_ids:
            targets = {rows.get(uid) for group in d.row_ids for uid in group}
        else:
            active = RECLASSIFIED.get((d.source.identifier, d.key), d.key)
            targets = {standalone.get((d.source.identifier, active))}
        status = (
            "unmapped"
            if None in targets
            else "split"
            if len(targets) > 1
            else "identified"
        )
        mapping.append(
            {
                "series": i,
                "key": d.key,
                "current_key": RECLASSIFIED.get((d.source.identifier, d.key), d.key)
                if targets - {None}
                else None,
                "source": d.source.identifier,
                "was_proxy": bool(d.proxy),
                "was_ambient": d.room,
                "condition_ids": sorted(targets - {None}),
                "status": status,
            }
        )
    return {
        "legacy_profile": old.name,
        "version": "0.8.0",
        "revision": REVISIONS[old.name],
        "inputs": mapping,
        "archive": "https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles.json",
        "archive_sha256": "67ec1b86803ddc900e064f27a6b270ab8d4d02b07df0223ad2b9f0fef71fe145",
        "wheel_sha256": "70cc42dcbecf2aa4f25055f2b3f12ab8672498af548ddada89104f3dbf93e90f",
        "note": "These are historical input owners. Choose one condition and recheck its support. No numerical replacement is assumed.",
    }
