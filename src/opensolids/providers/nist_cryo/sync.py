"""Recheck the reviewed NIST pages online or from saved HTML into a new stage."""

from __future__ import annotations

import hashlib
import math
from contextlib import nullcontext
from pathlib import Path

import requests

from ..._version import __version__
from .mapper import PAGES, Page, encode_record, pack_files, records_from_parsed
from .parser import parse_material_page


def _check_output(folder: Path) -> None:
    if folder.is_symlink() or (
        folder.exists() and (not folder.is_dir() or any(folder.iterdir()))
    ):
        raise ValueError("Choose an empty NIST staging directory")


def _read_page(
    page: Page, session: requests.Session | None, html_dir: Path | None, timeout: float
) -> bytes:
    if html_dir is not None:
        path = html_dir / (page.filename + ".html")
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing regular NIST source page {path}")
        return path.read_bytes()
    if session is None:
        raise RuntimeError("Network session required to check NIST online")
    response = session.get(page.url, timeout=timeout, allow_redirects=False)
    if response.status_code != 200:
        raise ValueError(
            f"NIST returned HTTP {response.status_code} for {page.url}. "
            "To check saved source pages offline, use --html-dir."
        )
    return response.content


def sync_nist_cryo(
    output_dir: Path,
    *,
    max_materials: int | None = None,
    timeout: float = 30,
    html_dir: Path | None = None,
) -> dict:
    if max_materials is not None and (
        type(max_materials) is not int or max_materials < 1
    ):
        raise ValueError("max_materials must be a positive integer")
    if type(timeout) not in (int, float) or not 0 < timeout < math.inf:
        raise ValueError("A finite positive timeout is required")
    _check_output(output_dir)
    if html_dir is not None and (html_dir.is_symlink() or not html_dir.is_dir()):
        raise ValueError("Choose a directory of saved NIST HTML source pages")
    records = []
    digests = {}
    # No network fallback in local mode. Both paths check exactly the same
    # coefficients, headings, source units, edition and interval declarations.
    with requests.Session() if html_dir is None else nullcontext() as session:
        if session is not None:
            session.headers["User-Agent"] = (
                f"OpenSolids/{__version__} (+https://github.com/mind874/OpenSolids)"
            )
        for page in PAGES:
            raw = _read_page(page, session, html_dir, timeout)
            parsed = parse_material_page(raw.decode("utf-8-sig"), page.url)
            records.extend(records_from_parsed(parsed))
            digests[page.url] = hashlib.sha256(raw).hexdigest()
            if max_materials is not None and len(records) >= max_materials:
                records = records[:max_materials]
                break

    files = pack_files(records)
    manifest = files["manifest.json"]
    manifest["status"] = "staged"
    manifest["staging_input"] = "saved_html" if html_dir is not None else "https"
    manifest["staging_html_sha256"] = digests
    # Never mark an incomplete stage as finished. The manifest is written last.
    _check_output(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for directory in ("materials", "sources"):
        (output_dir / directory).mkdir()
    for name in sorted(files, key=lambda item: item == "manifest.json"):
        with (output_dir / name).open("xb") as stream:
            stream.write(encode_record(files[name]))
    return manifest
