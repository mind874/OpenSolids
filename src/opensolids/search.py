from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("Search text must be a string")
    return re.sub(r"[\s()_\-\u2010-\u2014]+", "", text.casefold())


def matches_query(query: str, *fields: str | None) -> bool:
    """Flexible matching is limited to discovery. Lookup uses an exact index."""
    q = normalize_text(query)
    return not q or any(field and q in normalize_text(field) for field in fields)
