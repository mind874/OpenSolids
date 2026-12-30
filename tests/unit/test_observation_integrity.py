"""Check the structure underneath the pinned bytes before accepting new evidence."""

import json

import pytest

from opensolids import observations as obs
from opensolids.observations import _load


@pytest.fixture
def pack():
    return json.loads(_load._pack_bytes("pilot.json"))


def compile_pack(pack):
    return _load._catalog(pack, "test-digest", "bam-pilot")


@pytest.mark.parametrize(
    "table",
    [
        "conditions",
        "observations",
        "sources",
        "holds",
        "row_holds",
        "loading",
        "chemistry",
        "screening",
    ],
)
def test_duplicate_primary_keys_must_not_silently_replace_a_record(pack, table):
    rows = pack["tables"][table]
    rows.append(rows[0])
    with pytest.raises(obs.IntegrityError, match=f"Duplicate key in {table}"):
        compile_pack(pack)


@pytest.mark.parametrize(
    "table,field,reason",
    [
        ("observations", "temperature", "stable observation ID"),
        ("observations", "condition_id", "Unresolved observation"),
        ("row_holds", "rule", "Unresolved row hold"),
        ("chemistry", "source_id", "Unresolved chemistry"),
        ("screening", "row_id", "Screening"),
        ("loading", "locator", "Unresolved loading"),
    ],
)
def test_invalid_or_broken_record_link(pack, table, field, reason):
    pack["tables"][table][0][field] = "missing"
    with pytest.raises(obs.IntegrityError, match=reason):
        compile_pack(pack)


def test_broken_source_relationship_and_incomplete_key(pack):
    link = {"source_a": "dur-bam", "source_b": "missing"}
    pack["tables"]["source_links"].append(link)
    with pytest.raises(obs.IntegrityError, match="Unresolved source link"):
        compile_pack(pack)
    del link["source_a"]
    with pytest.raises(obs.IntegrityError, match="invalid observation key"):
        compile_pack(pack)


def test_missing_review_decisions_or_transcription(pack):
    hold = pack["tables"]["row_holds"].pop()
    with pytest.raises(obs.IntegrityError, match="Inconsistent holds"):
        compile_pack(pack)
    pack["tables"]["row_holds"].append(hold)
    del pack["row_details"][hold["row_id"]]
    with pytest.raises(obs.IntegrityError, match="Annotations"):
        compile_pack(pack)


@pytest.mark.parametrize(
    "event,reason",
    [(0, "Censoring status"), (2, "Invalid event"), (True, "Invalid event")],
)
def test_events_are_strict_and_agree_with_censoring(pack, event, reason):
    pack["tables"]["loading"][0]["event_observed"] = event
    with pytest.raises(obs.IntegrityError, match=reason):
        compile_pack(pack)


@pytest.mark.parametrize(
    "body,reason",
    [
        ('{"protocol_source_id":"absent"}', "Missing source dependency"),
        ('{"status_source_id":"absent"}', "Missing source dependency"),
        ('{"specimen_id":"x","specimen_id":"y"}', "Invalid observation JSON"),
        ('{"load":1e-500}', "Invalid observation JSON"),
        ("[]", "observation JSON object"),
    ],
)
def test_loading_dependencies_and_numeric_provenance(pack, body, reason):
    pack["tables"]["loading"][0]["details_json"] = body
    with pytest.raises(obs.IntegrityError, match=reason):
        compile_pack(pack)


def test_missing_pack_is_an_explicit_integrity_failure():
    with pytest.raises(obs.IntegrityError, match="missing or unreadable"):
        _load._pack_bytes("absent.json")


@pytest.mark.parametrize("value", ["RT", "unknown"])
def test_unspecified_temperature_is_never_a_reference_temperature(value):
    with pytest.raises(obs.ObservationError, match="must be numeric"):
        obs.pilot().find(reference_temperature=value)
