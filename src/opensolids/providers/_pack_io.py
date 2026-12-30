"""Load one revision into memory and verify those same bytes before parsing."""

from __future__ import annotations

import csv
import hashlib
import io
from collections.abc import Mapping
from importlib import metadata
from pathlib import Path, PurePosixPath
from types import MappingProxyType

from .._immutable import freeze
from .._version import __version__
from ..validation import DataIntegrityError, is_active, source_from_record, strict_json

PACKAGES = MappingProxyType(
    {
        "curated-public": "opensolids_data_curated_public",
        "mil-hdbk-5": "opensolids_data_mil_hdbk_5",
        "nist-cryo": "opensolids_data_nist_cryo",
        "ntrs": "opensolids_data_ntrs_public",
    }
)


def _metadata_only(dist, expected: str) -> bool:
    # Newer importlib.metadata versions filter out files that no longer
    # exist. Read every ownership claim, including paths a reinstall can
    # recreate after a partial uninstall.
    try:
        if dist.version != __version__:
            return False
        entries = csv.reader(io.StringIO(dist.read_text("RECORD") or ""), strict=True)
        seen = set()
        for entry in entries:
            if len(entry) != 3:
                return False
            path = PurePosixPath(entry[0].replace("\\", "/"))
            if (
                len(path.parts) < 2
                or path.parts[0] != expected
                or ".." in path.parts
                or path in seen
            ):
                return False
            seen.add(path)
        return {PurePosixPath(expected, p) for p in ("METADATA", "RECORD")} <= seen
    except (csv.Error, OSError, UnicodeError):
        return False


def verify_pack_ownership() -> None:
    """Reject stale legacy owners even when a newer wheel replaced their files."""
    for name in PACKAGES.values():
        expected = f"{name}-{__version__}.dist-info"
        # Inspect every matching installation, including shadowed versions.
        for dist in metadata.distributions(name=name):
            if _metadata_only(dist, expected):
                continue
            raise DataIntegrityError(
                f"Legacy distribution may also own {name}. Install OpenSolids in a fresh environment."
            )


def _read_file(path: Path) -> bytes:
    if path.is_symlink():
        raise DataIntegrityError(f"Refusing linked data file {path}")
    if not path.is_file():
        raise DataIntegrityError(f"Missing or non-regular data file {path}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise DataIntegrityError(f"Cannot read data file {path}") from exc


def read_payload(base: Path) -> dict[str, bytes]:
    if base.is_symlink():
        raise DataIntegrityError(f"Refusing linked data directory {base}")
    if not base.is_dir():
        raise DataIntegrityError(f"Missing data directory {base}")
    paths = set()
    for name in ("manifest.json", "NOTICE.md"):
        path = base / name
        if path.is_symlink() or path.exists():
            paths.add(path)
    for folder in ("materials", "sources"):
        directory = base / folder
        if directory.is_symlink():
            raise DataIntegrityError(f"Refusing linked data directory {directory}")
        # Empty packs may have no record directories in a wheel. A failed
        # directory listing must not turn a populated pack into an empty one.
        if not directory.exists():
            continue
        try:
            for path in directory.iterdir():
                if path.is_symlink():
                    raise DataIntegrityError(f"Refusing linked data file {path}")
                if path.name.endswith(".json"):
                    paths.add(path)
        except OSError as exc:
            raise DataIntegrityError(f"Cannot list data directory {directory}") from exc
    return {
        path.relative_to(base).as_posix(): _read_file(path) for path in sorted(paths)
    }


def fingerprints(files: Mapping[str, bytes]) -> dict[str, str]:
    return {k: hashlib.sha256(data).hexdigest() for k, data in files.items()}


def data_lock() -> Mapping:
    from .._lock_digest import DATA_LOCK_SHA256

    data = _read_file(Path(__file__).parents[1] / "data-lock.json")
    if hashlib.sha256(data).hexdigest() != DATA_LOCK_SHA256:
        raise DataIntegrityError("Data lock digest mismatch")
    lock = strict_json(data)
    if (
        not isinstance(lock, dict)
        or lock.get("version") != __version__
        or not isinstance(lock.get("packs"), dict)
        or set(lock["packs"]) != set(PACKAGES)
    ):
        raise DataIntegrityError("Code and data lock revisions disagree")
    for name, pack in lock["packs"].items():
        if (
            not isinstance(pack, dict)
            or not isinstance(pack.get("files"), dict)
            or "manifest.json" not in pack["files"]
            or not isinstance(pack.get("revision"), str)
            or not isinstance(pack.get("retired"), dict)
        ):
            raise DataIntegrityError(f"Incomplete lock for {name}")
    return freeze(lock)


def read_pack(base: Path, name: str, version: str, *, pinned: bool):
    files = read_payload(base)
    if pinned:
        expected = data_lock()["packs"][name]["files"]
        actual = fingerprints(files)
        if actual != expected:
            changed = sorted(
                k
                for k in set(actual) | set(expected)
                if actual.get(k) != expected.get(k)
            )
            raise DataIntegrityError(
                f"Unrecognized {name} data revision. Check {changed}"
            )

    sources, materials = {}, {}
    for path, raw in files.items():
        if path.startswith("sources/"):
            data = strict_json(raw)
            for item in data if isinstance(data, list) else [data]:
                source = source_from_record(item)
                if source.source_id in sources:
                    raise DataIntegrityError(f"Duplicate source {source.source_id}")
                sources[source.source_id] = source
        elif path.startswith("materials/"):
            record = strict_json(raw)
            if not isinstance(record, dict) or not isinstance(record.get("id"), str):
                raise DataIntegrityError(f"Missing material ID in {path}")
            if record["id"] in materials:
                raise DataIntegrityError(f"Duplicate material {record['id']}")
            materials[record["id"]] = record

    if "manifest.json" in files or pinned:
        manifest = strict_json(files["manifest.json"])
        if (
            not isinstance(manifest, dict)
            or manifest.get("provider") != name
            or manifest.get("version") != version
        ):
            raise DataIntegrityError(
                f"Unexpected provider or version in {name} manifest"
            )
        counts = manifest.get("record_counts")
        if counts != {"materials": len(materials), "sources": len(sources)} or any(
            type(v) is not int for v in counts.values()
        ):
            raise DataIntegrityError(f"Record count mismatch in {name} manifest")
        status = manifest.get("status", "active")
        if (status == "empty") != (not materials and not sources):
            raise DataIntegrityError(f"Inconsistent empty status in {name} manifest")
        if status not in ("active", "reference", "empty") or not is_active(
            {k: v for k, v in manifest.items() if k != "status"}
        ):
            raise DataIntegrityError(f"{name} is staged, held or inactive")
    return materials, sources
