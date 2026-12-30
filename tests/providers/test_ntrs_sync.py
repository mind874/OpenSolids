"""No network or package writes. Inject a citation feed into a fresh stage."""

import json

import pytest

from opensolids import ProviderRegistry, WithdrawnError
from opensolids.providers import NTRSOpenAPIProvider
from opensolids.providers.ntrs_openapi.sync import sync_ntrs

SINCE = "2026-01-01"


class Feed:
    def __init__(self, **fields):
        self.history = []
        self.redistributions = {"results": [], **fields}

    def get_redistributions(self, since):
        self.history.append(since)
        return self.redistributions

    def get_citation(self, key):
        self.history.append(key)
        return {
            "id": int(key),
            "title": "Test measurement",
            "distribution": "PUBLIC",
            "disseminated": "DOCUMENT_AND_METADATA",
            "copyright": {
                "determinationType": "GOV_PUBLIC_USE_PERMITTED",
                "containsThirdPartyMaterial": False,
            },
        }


@pytest.mark.parametrize(
    "ids", ["123", b"123", {"123": True}, 123, [123, "123"], ["1", "2/3"]]
)
def test_staging_checks_all_inputs_before_contacting_the_feed(tmp_path, ids):
    feed = Feed()
    with pytest.raises(ValueError):
        sync_ntrs(tmp_path, since=SINCE, curated_citation_ids=ids, client=feed)
    assert not feed.history and not list(tmp_path.iterdir())


def test_redistributions_only_requires_a_canonical_date(tmp_path):
    feed = Feed()
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        sync_ntrs(tmp_path, since="20260101", client=feed)
    assert not feed.history
    manifest = sync_ntrs(tmp_path, since=SINCE, client=feed)
    assert feed.history == [SINCE]
    assert manifest["record_counts"] == {"sources": 0, "materials": 0}


@pytest.mark.parametrize(
    "fields",
    [
        {"error": "unavailable"},
        {"success": False},
        {"stats": {"total": 2}},
        {"stats": {"total": 0, "estimate": True}},
        {"stats": None},
        {"total": {"value": 0, "relation": "gte"}},
        {"hasMore": True},
        {"nextPageToken": "more"},
    ],
)
def test_no_staging_from_partial_or_errored_redistributions(tmp_path, fields):
    feed = Feed(**fields)
    with pytest.raises((ValueError, TypeError)):
        sync_ntrs(tmp_path, since=SINCE, curated_citation_ids=["123"], client=feed)
    assert feed.history == [SINCE] and not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "second",
    [
        {"id": 2, "citationId": 3, "title": "conflict"},
        {"id": 2, "title": "  "},
        {"id": 2, "title": True},
        {"id": 2, "title": "x", "copyright": []},
        {"id": 2, "title": "x", "distribution": {}},
        {"id": 2, "title": "x", "copyright": {"owner": float("nan")}},
        {"id": 2, "title": "x", "errors": ["bad response"]},
        None,
    ],
)
def test_late_malformed_citation_does_not_leave_an_incomplete_stage(tmp_path, second):
    class Broken(Feed):
        def get_citation(self, key):
            return second if key == "2" else super().get_citation(key)

    with pytest.raises(ValueError):
        sync_ntrs(
            tmp_path, since=SINCE, curated_citation_ids=["1", "2"], client=Broken()
        )
    assert not list(tmp_path.iterdir())


def test_valid_feed_can_withdraw_even_when_later_staging_fails(tmp_path):
    reg = ProviderRegistry({"ntrs": NTRSOpenAPIProvider()})
    handle = reg.material("al-6061-t6-rod-continuous-300f-100h")

    class Broken(Feed):
        def get_citation(self, key):
            return {"id": "999", "title": "different record"}

    feed = Broken(results=[{"id": "20040035594", "disseminated": "NONE"}])
    with pytest.raises(ValueError, match="Unexpected NTRS"):
        sync_ntrs(
            tmp_path, since=SINCE, curated_citation_ids=["1"], client=feed, registry=reg
        )
    assert not list(tmp_path.iterdir())
    with pytest.raises(WithdrawnError):
        handle.sigma_y(422)


def test_tombstone_and_incomplete_rights_stay_restricted(tmp_path):
    class Partial(Feed):
        def get_citation(self, key):
            if key == "2":
                return {"id": 2, "disseminated": "NONE"}
            if key == "3":
                return {"id": "3", "title": "License undetermined"}
            return super().get_citation(key)

    feed = Partial(stats={"total": {"value": 0, "relation": "eq"}, "estimate": False})
    manifest = sync_ntrs(
        tmp_path, since=SINCE, curated_citation_ids=["1", 2, "3"], client=feed
    )
    assert manifest["status"] == "staged"
    assert manifest["record_counts"] == {"sources": 3, "materials": 0}
    assert manifest["restricted_citation_ids"] == ["2", "3"]
    assert not (tmp_path / "materials").exists()
    for key in ("1", "2", "3"):
        staged = json.loads((tmp_path / f"sources/ntrs-src__{key}.json").read_text())
        assert staged["metadata"]["safe_for_numeric_extraction"] is (key == "1")


def test_output_is_rechecked_after_remote_work(tmp_path):
    occupied = tmp_path / "new.txt"

    class Concurrent(Feed):
        def get_redistributions(self, since):
            occupied.write_text("do not overwrite", encoding="utf-8")
            return super().get_redistributions(since)

    with pytest.raises(ValueError, match="empty"):
        sync_ntrs(tmp_path, since=SINCE, client=Concurrent())
    assert list(tmp_path.iterdir()) == [occupied]
