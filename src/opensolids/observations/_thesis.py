"""Verify a local thesis before opening it with the optional PDF reader."""

from __future__ import annotations

import io
from hashlib import sha256
from pathlib import Path

from ._storage import IntegrityError, ObservationError


def read_pages(
    path: str | Path,
    *,
    name: str,
    digest: str,
    max_size: int,
    page_count: int,
    pages: tuple[int, ...],
) -> dict[int, str]:
    """Return selected one-based pages from the exact verified, in-memory file."""
    pdf = Path(path)
    if not pdf.is_file() or pdf.stat().st_size > max_size:
        raise IntegrityError(f"Expected the original {name} PDF at {pdf}")
    with pdf.open("rb") as stream:
        blob = stream.read(max_size + 1)
    if sha256(blob).hexdigest() != digest:
        raise IntegrityError(f"Original {name} PDF required. The file digest differs.")
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ObservationError(
            "Install opensolids[pdf] to read a local thesis"
        ) from exc
    try:
        with PdfReader(io.BytesIO(blob), strict=True) as doc:
            if len(doc.pages) != page_count:
                raise IntegrityError(f"Unexpected {name} page count")
            return {p: " ".join(doc.pages[p - 1].extract_text().split()) for p in pages}
    except IntegrityError:
        raise
    except Exception as exc:
        raise IntegrityError(f"Could not parse the original {name} PDF") from exc
