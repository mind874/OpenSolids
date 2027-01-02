"""Open the verified, self-contained material library. No server or downloads."""

from __future__ import annotations

import hashlib
import re
from functools import cache
from pathlib import Path
from urllib.parse import urlencode

from .validation import DataIntegrityError


def slug(name: str) -> str:
    """Map a canonical profile name to its page in both galleries."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _location() -> Path:
    package = Path(__file__).resolve().parent
    installed = package / "explorer.html"
    if not installed.exists() and package.parent.name == "src":
        # The wheel includes the repository file directly. In an editable
        # checkout or source archive, use the same file in its original place.
        root = package.parent.parent
        if (root / "pyproject.toml").is_file():
            return root / "materials" / "explorer.html"
    return installed


def verified_explorer() -> tuple[Path, str]:
    from ._explorer_pin import EXPLORER_SHA256

    path = _location()
    try:
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError as exc:
        raise DataIntegrityError("Cannot read the bundled material explorer") from exc
    if digest != EXPLORER_SHA256:
        raise DataIntegrityError(
            "The bundled material explorer differs from the reviewed snapshot"
        )
    return path, digest


@cache
def _reference_targets() -> dict[str, str]:
    """Only link to names in the bundled snapshot, never third-party providers."""
    from ._profiles import ENTRIES
    from .canonical_catalog import build_canonical_lookup
    from .registry import bundled_registry

    families = {e.family for e in ENTRIES}
    links = {}
    for record in bundled_registry().search(""):
        fields = {"family": record.family, "kind": "reference"}
        condition = "#data?" + urlencode(dict(fields, term=record.id))
        links[record.id.casefold()] = condition
        if record.family not in families:
            group = "#data?" + urlencode(fields)
            # OFHC includes the RRR-dependent equations. Keep the family broad.
            links[record.family.casefold()] = group
            if record.grade:
                links[record.grade.casefold()] = group
            if record.family.endswith(", H1150"):
                links[record.family.removesuffix(", H1150")] = group
            for alias in record.aliases:
                links[alias.casefold()] = links[record.id.casefold()]
    for alias, canonical in build_canonical_lookup().items():
        if canonical in links:
            links.setdefault(alias, links[canonical])
    return links


def _fragment(name: str) -> str:
    from ._conditions import conditions
    from .canonical_catalog import normalize_lookup_key
    from .registry import MaterialUnavailableError

    try:
        selection = conditions(name)
    except ValueError as exc:
        raise MaterialUnavailableError(name, "Invalid material designation.") from exc
    if len(selection) == 1:
        return "#material/" + slug(selection[0].id)
    if selection:
        if len({c.alloy for c in selection}) > 1:
            family = selection[0].family
            if selection == conditions(family=family):
                return "#all?" + urlencode({"family": family})
            return "#all?" + urlencode({"ids": ",".join(slug(c.id) for c in selection)})
        grade = selection[0].alloy
        branch = selection[0].process
        query = {"alloy": grade}
        if branch not in ("AM", "conventional") or any(
            c.process != branch for c in selection
        ):
            branch = "all"
        base = conditions(grade, process=None if branch == "all" else branch)
        if base != selection:
            if len({c.route for c in selection}) == 1:
                query["process"] = selection[0].route
            if len({c.treatment for c in selection}) == 1:
                query["state"] = selection[0].treatment
            matches = tuple(
                c
                for c in base
                if c.route == query.get("process", c.route)
                and c.treatment == query.get("state", c.treatment)
            )
            if matches != selection:
                query["ids"] = ",".join(slug(c.id) for c in selection)
        return "#" + branch + "?" + urlencode(query)
    links = _reference_targets()
    target = links.get(name.strip().casefold()) or links.get(normalize_lookup_key(name))
    if target:
        return target
    raise MaterialUnavailableError(
        name, "No material condition or source record matched the name."
    )


def explore(name: str | None = None, *, open_browser: bool = True) -> str:
    """Open the gallery, a profile or bundled reference and return its local file URL.

    Use open_browser=False to get a link without launching an application.
    The explorer is a snapshot of this version's bundled data. It does not
    display providers added to the current Python session.
    """
    if not isinstance(open_browser, bool):
        raise TypeError("open_browser must be a boolean")
    fragment = "" if name is None else _fragment(name)
    path, _ = verified_explorer()
    url = path.as_uri() + fragment
    if open_browser:
        import webbrowser

        if not webbrowser.open(url, new=2):
            raise RuntimeError(f"No browser opened. Open this URL locally {url}")
    return url
