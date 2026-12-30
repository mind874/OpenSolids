from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from datetime import date, timedelta
from threading import Lock
from time import monotonic
from typing import Any
from urllib.parse import urlsplit

import requests

from ...validation import strict_json
from .compliance import (
    citation_key,
    license_fields,
    redistribution_entries,
    restricted_citations,
)


class NTRSRateLimiter:
    def __init__(self, max_requests: int = 500, window_minutes: int = 15):
        if any(type(x) is not int or x < 1 for x in (max_requests, window_minutes)):
            raise ValueError(
                "NTRS request limit and window minutes must be positive integers"
            )
        self.max_requests = max_requests
        try:
            self.window = timedelta(minutes=window_minutes)
        except OverflowError as exc:
            raise ValueError("NTRS rate limit window is too large") from exc
        self._timestamps: deque[float] = deque()
        self._lock = Lock()

    def acquire(self) -> None:
        with self._lock:
            now = monotonic()
            cutoff = now - self.window.total_seconds()
            while self._timestamps and self._timestamps[0] <= cutoff:
                self._timestamps.popleft()
            if len(self._timestamps) >= self.max_requests:
                raise RuntimeError(
                    f"NTRS rate limit exceeded ({self.max_requests} requests / {self.window})."
                )
            self._timestamps.append(now)


def _check_since(value: str) -> None:
    try:
        if isinstance(value, str) and date.fromisoformat(value).isoformat() == value:
            return
    except ValueError:
        pass
    raise ValueError("Use YYYY-MM-DD for since")


def _check_response(data: Any) -> None:
    if (
        not isinstance(data, Mapping)
        or data.get("error")
        or data.get("errors")
        or data.get("success", True) is not True
    ):
        raise ValueError("Invalid NTRS response or API error")


def _check_citation(citation: Mapping, requested: str) -> None:
    _check_response(citation)
    if citation_key(citation.get("id")) != requested or (
        "citationId" in citation and citation_key(citation["citationId"]) != requested
    ):
        raise ValueError(f"Unexpected NTRS response for {requested}")
    for field in ("distribution", "disseminated"):
        if citation.get(field) is not None and not isinstance(citation[field], str):
            raise ValueError(f"Invalid NTRS {field} field for {requested}")
    if citation.get("copyright") is not None and not isinstance(
        citation["copyright"], Mapping
    ):
        raise ValueError(f"Invalid NTRS copyright object for {requested}")
    # A withdrawal may leave only a tombstone. Never invent a title for a
    # purportedly usable document or accept a bare ID as a complete response.
    title = citation.get("title")
    if title is None and citation.get("disseminated") == "NONE":
        return
    if not isinstance(title, str) or not title.strip():
        raise ValueError(f"Invalid NTRS citation title for {requested}")


def _check_feed(data: Mapping) -> tuple[int, frozenset[str]]:
    """Staging requires a complete feed. Search results may be paginated."""
    _check_response(data)
    entries = redistribution_entries(data)
    return len(entries), restricted_citations(data)


class NTRSOpenAPIClient:
    def __init__(
        self,
        base_url: str = "https://ntrs.nasa.gov/api",
        session: requests.Session | None = None,
    ):
        if not isinstance(base_url, str) or any(
            char in "?#\\" or char.isspace() or not char.isprintable()
            for char in base_url
        ):
            raise ValueError("Invalid NTRS base URL")
        endpoint = urlsplit(base_url)
        if (
            endpoint.scheme != "https"
            or not endpoint.hostname
            or endpoint.username is not None
            or endpoint.port == 0
            or endpoint.netloc.endswith(":")
        ):
            raise ValueError("Use an absolute HTTPS NTRS base URL without credentials")
        self.base_url = base_url.rstrip("/")
        self.session = session if session is not None else requests.Session()
        self.rate_limiter = NTRSRateLimiter()

    def _request(self, method: str, path: str, **kwargs) -> dict[str, Any]:
        self.rate_limiter.acquire()
        res = self.session.request(
            method,
            f"{self.base_url}{path}",
            timeout=30,
            allow_redirects=False,
            **kwargs,
        )
        res.raise_for_status()
        if res.status_code != 200:
            raise ValueError(f"NTRS returned HTTP {res.status_code}")
        # Preserve duplicate-key checks on rights and availability fields.
        data = strict_json(res.content)
        if isinstance(data, list):
            data = {"results": data}
        _check_response(data)
        return data

    def search_citations(
        self, query: str, *, size: int = 25, offset: int = 0
    ) -> dict[str, Any]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("NTRS search requires a text query")
        if (
            type(size) is not int
            or not 1 <= size <= 10000
            or type(offset) is not int
            or offset < 0
        ):
            raise ValueError(
                "NTRS requires a size of 1 to 10000 and a non-negative offset"
            )
        payload = {"q": query, "size": size, "from": offset}
        data = self._request("POST", "/citations/search", json=payload)
        results = data.get("results", data.get("citations"))
        if not isinstance(results, list) or any(
            not isinstance(r, dict) for r in results
        ):
            raise ValueError("Invalid NTRS search result set")
        return data

    def get_citation(self, citation_id: str) -> dict[str, Any]:
        cid = citation_key(citation_id)
        data = self._request("GET", f"/citations/{cid}")
        _check_citation(data, cid)
        return data

    def get_redistributions(self, since_date: str) -> dict[str, Any]:
        _check_since(since_date)
        params = {"redistributedDate.gt": since_date}
        data = self._request("GET", "/citations/redistributions", params=params)
        _check_feed(data)
        return data

    @staticmethod
    def extract_license_fields(citation: dict[str, Any]) -> dict[str, Any]:
        return license_fields(citation)
