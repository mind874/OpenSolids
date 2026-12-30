import json

import pytest
import requests

from opensolids.providers.ntrs_openapi import client as transport
from opensolids.providers.ntrs_openapi.client import NTRSOpenAPIClient, NTRSRateLimiter
from opensolids.providers.ntrs_openapi.compliance import is_safe_for_numeric_extraction


class FakeResponse:
    def __init__(self, payload):
        self.status_code = 200
        self.content = json.dumps(payload).encode()

    def raise_for_status(self):
        return None


class FakeSession:
    def request(self, method, url, timeout=30, **kwargs):
        if url.endswith("/citations/123"):
            return FakeResponse(
                {
                    "id": "123",
                    "title": "Test citation",
                    "distribution": "PUBLIC",
                    "disseminated": "DOCUMENT_AND_METADATA",
                    "containsThirdPartyMaterial": False,
                    "copyright": {
                        "determinationType": "PUBLIC_USE_PERMITTED",
                        "owner": "NASA",
                    },
                }
            )
        if url.endswith("/citations/redistributions"):
            return FakeResponse({"results": [{"id": "123", "disseminated": "NONE"}]})
        return FakeResponse({"results": []})


def test_ntrs_client_and_compliance_fields():
    client = NTRSOpenAPIClient(session=FakeSession())
    citation = client.get_citation("123")

    fields = client.extract_license_fields(citation)
    assert fields["determinationType"] == "PUBLIC_USE_PERMITTED"
    assert fields["containsThirdPartyMaterial"] is False

    assert is_safe_for_numeric_extraction(citation)


@pytest.mark.parametrize(
    "count,minutes",
    [
        (0, 15),
        (-1, 15),
        (True, 15),
        (2.5, 15),
        (1, False),
        (1, 0),
        (1, -5),
        (1, 10**20),
    ],
)
def test_invalid_rate_limit(count, minutes):
    with pytest.raises(ValueError):
        NTRSRateLimiter(count, minutes)


def test_sliding_limit_expires_one_attempt_at_a_time(monkeypatch):
    ticks = iter((1, 15, 60, 61, 74, 75))
    monkeypatch.setattr(transport, "monotonic", lambda: next(ticks))
    limiter = NTRSRateLimiter(2, 1)
    limiter.acquire()
    limiter.acquire()
    with pytest.raises(RuntimeError, match="rate limit"):
        limiter.acquire()
    limiter.acquire()
    with pytest.raises(RuntimeError):
        limiter.acquire()
    limiter.acquire()


class Session:
    """Return a real Response from local bytes and record every HTTP attempt."""

    def __init__(self, data, status=200):
        self.data = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.calls = []
        self.status = status

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        result = requests.Response()
        result.status_code = self.status
        result._content = self.data
        result.url = url
        return result


@pytest.mark.parametrize(
    "base",
    [
        "http://example.org/api",
        "//example.org",
        "https:///api",
        "https://user:pw@example.org",
        "https://example.org:99999",
        "https://example.org?api",
        "https://example.org/api#part",
        "https://example.org\\example.net",
        "https://exa\nmple.org",
    ],
)
def test_endpoint_requires_an_unambiguous_https_base(base):
    with pytest.raises(ValueError):
        NTRSOpenAPIClient(base_url=base, session=Session([]))


def test_search_can_be_paginated_and_read_bare_lists():
    session = Session({"results": [{"id": 123}], "stats": {"total": 52}})
    client = NTRSOpenAPIClient("https://example.org/api/", session)
    assert client.search_citations("steel", size=1, offset=3)["results"] == [
        {"id": 123}
    ]
    assert session.calls == [
        (
            "POST",
            "https://example.org/api/citations/search",
            {
                "json": {"q": "steel", "size": 1, "from": 3},
                "timeout": 30,
                "allow_redirects": False,
            },
        )
    ]
    session.data = b'[{"id":"123","disseminated":"NONE"}]'
    assert client.get_redistributions("2024-02-29") == {
        "results": [{"id": "123", "disseminated": "NONE"}]
    }
    assert session.calls[-1] == (
        "GET",
        "https://example.org/api/citations/redistributions",
        {
            "params": {"redistributedDate.gt": "2024-02-29"},
            "timeout": 30,
            "allow_redirects": False,
        },
    )


def test_invalid_queries_are_rejected_before_transport():
    session = Session([])
    client = NTRSOpenAPIClient(session=session)
    for query, size, offset in [
        (None, 1, 0),
        (" ", 1, 0),
        ("x", 0, 0),
        ("x", True, 0),
        ("x", 10001, 0),
        ("x", 1, False),
        ("x", 1, -1),
    ]:
        with pytest.raises(ValueError):
            client.search_citations(query, size=size, offset=offset)
    for key in ("../../foo", "123?alt", "123/4", True):
        with pytest.raises(ValueError):
            client.get_citation(key)
    for date in (None, "2024-02-30", "20250101", "2025-W16-1", "2025-12-01T01:02:03Z"):
        with pytest.raises(ValueError, match="YYYY-MM-DD"):
            client.get_redistributions(date)
    assert not session.calls


@pytest.mark.parametrize("status", [204, 206, 302, 307, 404, 503])
def test_redirects_and_incomplete_responses_never_supply_metadata(status):
    session = Session({"id": "123", "title": "citation"}, status)
    with pytest.raises((ValueError, requests.HTTPError)):
        NTRSOpenAPIClient(session=session).get_citation("123")
    assert session.calls == [
        (
            "GET",
            "https://ntrs.nasa.gov/api/citations/123",
            {"timeout": 30, "allow_redirects": False},
        )
    ]


@pytest.mark.parametrize(
    "payload",
    [
        b'{"id":123,"title":"test","distribution":"PRIVATE","distribution":"PUBLIC"}',
        b'{"id":123,"title":"test","other":NaN}',
        {"id": "123", "title": "test", "citationId": 42},
        {"id": "123", "title": "test", "error": "invalid request"},
        {"id": "123", "title": ["test"]},
        {"id": "123"},
        [{"id": "123", "title": "test"}],
        None,
    ],
)
def test_citation_identity_and_response_structure_are_verified(payload):
    with pytest.raises(ValueError):
        NTRSOpenAPIClient(session=Session(payload)).get_citation("123")


def test_collection_methods_reject_nonrecord_results():
    client = NTRSOpenAPIClient(session=Session({"results": [1]}))
    with pytest.raises(ValueError):
        client.search_citations("steel")
    with pytest.raises(ValueError):
        client.get_redistributions("2026-01-01")
