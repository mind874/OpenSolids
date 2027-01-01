"""Export the low-temperature observations as CSV, or use --sqlite FILE.

All rows retain their condition, source, units and review status. The SQLite
view named unheld excludes review holds. No interpolation or profile estimates.
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import opensolids as osl


def _json(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def rows():
    """Keep source precision in text fields and sort by experiment, then temperature."""
    tests = osl.observations.low_temperature().find()
    for r in sorted(
        tests,
        key=lambda r: (
            r.condition.material,
            r.condition_id,
            r.property,
            r.T_K,
            r.row_id,
        ),
    ):
        c = r.condition
        info = r.as_dict()
        yield {
            "material": c.material,
            "route": c.route,
            "condition_id": r.condition_id,
            "property": r.property,
            "T_K": r.T_K,
            "value": r.original["value"],
            "unit": r.unit,
            "value_SI": r.value_SI,
            "unit_SI": r.unit_SI,
            "held": int(r.held),
            "basis": r.basis,
            "method": r.method,
            "reference_K": r.reference_K,
            "expansion_kind": r.expansion_kind,
            "statistic": r.statistic,
            "n": r.n,
            "specimen_id": r.specimen_id,
            "temperature": r.original["temperature"],
            "temperature_unit": r.original["temperature_unit"],
            "uncertainty": r.original["uncertainty"] or None,
            "uncertainty_SI": r.uncertainty_SI,
            "uncertainty_kind": r.uncertainty_kind,
            "reported_material": c.reported_material,
            "state": c.state,
            "form": c.form,
            "orientation": c.orientation,
            "source_id": r.source_id,
            "locator": r.locator,
            "url": r.source.url,
            "doi": r.source.doi,
            "row_id": r.row_id,
            "review_status": r.review_status,
            "holds": _json(info["holds"]),
            "flags": _json(info["flags"]),
            "notes": r.notes,
            "condition_details": c.details,
            "history": _json(info["history"]),
            "transformations": _json(info["transformations"]),
            "pack_id": r.pack_id,
            "revision": r.revision,
            "software_version": info["software_version"],
            "source_title": r.source.title,
            "authors": r.source.attribution["authors"],
            "year": r.source.year,
            "rights": r.source.rights,
            "rights_url": r.source.rights_url,
            "changes": r.source.attribution["changes"],
            "source_sha256": r.source.sha256,
        }


def export_sqlite(path):
    """Create a new portable database without replacing any existing file."""
    path = path.absolute()
    records = list(rows())
    # These column names come only from the fixed keys in rows().
    types = {
        "row_id": "TEXT PRIMARY KEY NOT NULL",
        "T_K": "REAL NOT NULL",
        "value_SI": "REAL NOT NULL",
        "uncertainty_SI": "REAL",
        "reference_K": "REAL",
        "n": "INTEGER",
        "held": "INTEGER NOT NULL CHECK (held IN (0, 1))",
        "source_id": "TEXT NOT NULL REFERENCES sources(source_id)",
    }
    columns = ", ".join(f"{key} {types.get(key, 'TEXT')}" for key in records[0])
    parameters = ", ".join(":" + key for key in records[0])
    with path.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute(
                "CREATE TABLE sources (source_id TEXT PRIMARY KEY NOT NULL, title TEXT, url TEXT, doi TEXT, rights TEXT, rights_url TEXT, sha256 TEXT, attribution TEXT)"
            )
            db.executemany(
                "INSERT INTO sources VALUES (?,?,?,?,?,?,?,?)",
                [
                    (
                        s.source_id,
                        s.title,
                        s.url,
                        s.doi,
                        s.rights,
                        s.rights_url,
                        s.sha256,
                        _json(s.as_dict()["attribution"]),
                    )
                    for s in osl.observations.low_temperature().sources.values()
                ],
            )
            db.execute(f"CREATE TABLE observations ({columns})")
            db.executemany(f"INSERT INTO observations VALUES ({parameters})", records)
            db.execute(
                "CREATE INDEX material_query ON observations(material, property, T_K, route)"
            )
            db.execute(
                "CREATE INDEX condition_query ON observations(condition_id, property, T_K)"
            )
            db.execute(
                "CREATE VIEW unheld AS SELECT * FROM observations WHERE held = 0"
            )
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sqlite",
        type=Path,
        metavar="FILE",
        help="Create a new SQLite file instead of writing CSV to stdout",
    )
    args = parser.parse_args()
    if args.sqlite is not None:
        try:
            export_sqlite(args.sqlite)
        except FileExistsError:
            parser.error(f"{args.sqlite} already exists. Choose a new filename.")
    else:
        records = list(rows())
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", newline="")
        writer = csv.DictWriter(
            sys.stdout, fieldnames=list(records[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
