"""Read the reviewed evidence snapshot without activating any provider."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path


class ObservationError(ValueError):
    """An observation request or its data source is invalid."""


class IntegrityError(ObservationError):
    """The pack or local database differs from the pinned evidence snapshot."""


# Canonical, logical records avoid relying on SQLite page layout, revision or rowid.
_ORDER = {
    "sources": "source_id",
    "conditions": "condition_id",
    "observations": "row_id",
    "holds": "rule",
    "row_holds": "row_id,rule",
    "loading": "source_id,condition_id,locator",
    "screening": "row_id",
    "chemistry": "source_id,condition_id",
    "source_links": "source_a,source_b",
}
# The logical digest covers table and view declarations. Reject changes to
# schema objects outside that digest before inspecting data through SQLite.
_INDEXES = {
    "by_condition": "CREATE INDEX by_condition ON observations(condition_id,property,T_K)",
    "by_material": "CREATE INDEX by_material ON conditions(family,route)",
    "by_property": "CREATE INDEX by_property ON observations(property,T_K)",
}
_ROW_KEY = (
    "source_id",
    "condition_id",
    "locator",
    "property",
    "temperature",
    "temperature_unit",
    "statistic",
)


def validate_links(tables: dict) -> None:
    """Enforce the same record identities for JSON packs and SQLite snapshots."""
    try:
        keys = {}
        for table, order in _ORDER.items():
            fields = order.split(",")
            rows = tables[table]
            keys[table] = {tuple(row[k] for k in fields) for row in rows}
            if len(keys[table]) != len(rows):
                raise IntegrityError(f"Duplicate key in {table}")
        if keys["screening"] != keys["observations"]:
            raise IntegrityError("Screening does not match observation IDs")
        for uid, rule in keys["row_holds"]:
            if (uid,) not in keys["observations"] or (rule,) not in keys["holds"]:
                raise IntegrityError("Unresolved row hold")
        for left, right in keys["source_links"]:
            if (left,) not in keys["sources"] or (right,) not in keys["sources"]:
                raise IntegrityError("Unresolved source link")
        locations = set()
        for row in tables["observations"]:
            sid, cid = row["source_id"], row["condition_id"]
            if (sid,) not in keys["sources"] or (cid,) not in keys["conditions"]:
                raise IntegrityError("Unresolved observation source or condition")
            locations.add((sid, cid, row["locator"]))
        if not keys["loading"] <= locations:
            raise IntegrityError("Unresolved loading record")
        for sid, cid in keys["chemistry"]:
            if (sid,) not in keys["sources"] or (cid,) not in keys["conditions"]:
                raise IntegrityError("Unresolved chemistry source or condition")
    except (KeyError, TypeError) as exc:
        raise IntegrityError("Missing or invalid observation key") from exc


def canonical(data) -> bytes:
    return json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def checked_id(row: dict) -> str:
    uid = sha256(canonical([row[key] for key in _ROW_KEY])).hexdigest()[:24]
    if uid != row["row_id"]:
        raise IntegrityError("Unexpected stable observation ID")
    return uid


def _file_state(file):
    if not file.is_file():
        raise IntegrityError(f"Expected a local OpenSolids evidence database at {file}")
    if any(os.path.lexists(str(file) + tail) for tail in ("-wal", "-shm", "-journal")):
        raise IntegrityError(
            "Close the writer and checkpoint the evidence database first"
        )
    info = file.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _schema(db):
    # Exclude SQLite-generated implicit indexes, which have no SQL statement.
    objects = db.execute(
        "SELECT type, name, sql FROM sqlite_schema WHERE sql IS NOT NULL"
    )
    schema, indexes = {}, {}
    for kind, name, sql in objects:
        if kind == "index":
            indexes[name] = sql
        elif (kind == "view" and name == "evidence") or (
            kind == "table"
            and name in (*_ORDER, "package_selection", "target_gaps")
            and sql.startswith(f"CREATE TABLE {name}(")
        ):
            schema[name] = sql
        else:
            raise IntegrityError(
                f"Unexpected schema object in evidence database: {name}"
            )
    if indexes != _INDEXES or set(schema) != {
        *_ORDER,
        "package_selection",
        "target_gaps",
        "evidence",
    }:
        raise IntegrityError("Unexpected evidence database schema")
    return schema


def snapshot(path: str | Path) -> tuple[dict, str]:
    """Read a trusted, closed local index and check for drift."""
    try:
        file = Path(path).resolve(strict=True)
        before = _file_state(file)
        # Only local files, fixed SQL and ordinary tables. No extension or schema callbacks.
        with closing(
            sqlite3.connect(file.as_uri() + "?mode=ro&immutable=1", uri=True)
        ) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            db.execute("BEGIN")
            if db.execute("PRAGMA application_id").fetchone() != (
                0x4F534556,
            ) or db.execute("PRAGMA user_version").fetchone() != (1,):
                raise IntegrityError(
                    "Not an OpenSolids evidence database of the expected version"
                )
            schema = _schema(db)
            if db.execute("PRAGMA integrity_check(1)").fetchone() != ("ok",):
                raise IntegrityError("SQLite integrity check failed")
            if db.execute("PRAGMA foreign_key_check").fetchone():
                raise IntegrityError("Unresolved reference in evidence database")
            db.row_factory = sqlite3.Row
            data = {
                table: [
                    dict(row)
                    for row in db.execute(f"SELECT * FROM {table} ORDER BY {order}")
                ]
                for table, order in _ORDER.items()
            }
        if before != _file_state(file):
            raise IntegrityError("Evidence database changed while reading")
        digest = sha256(canonical({"tables": data, "schema": schema})).hexdigest()
    except IntegrityError:
        raise
    except (sqlite3.Error, OSError, RuntimeError, ValueError, TypeError) as exc:
        raise IntegrityError("Unable to verify the evidence database") from exc
    return data, digest
