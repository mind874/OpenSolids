"""Check the CSV and SQLite exports against the installed observation catalog."""

import csv
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from opensolids import observations

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = str(ROOT / "examples/20_export_low_temperature.py")
DATA = ROOT / "materials/low_temperature.csv"


def test_export_matches_catalog_and_keeps_review_information():
    report = subprocess.run([sys.executable, EXAMPLE], capture_output=True, check=True)
    assert not report.stderr
    assert report.stdout == DATA.read_bytes()
    db = observations.low_temperature()
    with DATA.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len({r["row_id"] for r in rows}) == len(db)
    for row in rows:
        r = db.get(row["row_id"])
        obj = r.as_dict()
        for key in (
            "source_id",
            "condition_id",
            "property",
            "basis",
            "method",
            "expansion_kind",
            "statistic",
            "review_status",
            "locator",
            "unit_SI",
            "notes",
            "pack_id",
            "revision",
            "software_version",
        ):
            assert row[key] == obj[key]
        for key in ("value", "unit", "uncertainty", "temperature", "temperature_unit"):
            assert row[key] == r.original[key]
        for key in (
            "material",
            "reported_material",
            "route",
            "state",
            "form",
            "orientation",
        ):
            assert row[key] == obj["condition"][key]
        for key in ("T_K", "value_SI", "uncertainty_SI", "reference_K"):
            assert (float(row[key]) if row[key] else None) == obj[key]
        for key in ("holds", "flags", "transformations", "history"):
            assert json.loads(row[key]) == obj[key]
        assert bool(int(row["held"])) == bool(json.loads(row["holds"])) == r.held
        assert row["url"] == r.source.url and row["source_sha256"] == r.source.sha256
        assert row["authors"] == r.source.attribution["authors"]
        assert (
            row["changes"] == r.source.attribution["changes"]
            and row["rights"] == r.source.rights
        )
        assert row["rights_url"] == r.source.rights_url


def test_sqlite_export_in_new_file_preserves_rows_and_queryable_metadata(tmp_path):
    path = tmp_path / "77 K · results.sqlite"
    cmd = [sys.executable, EXAMPLE, "--sqlite", str(path)]
    subprocess.run(cmd, check=True)
    initial = path.read_bytes()
    refused = subprocess.run(cmd, check=False, capture_output=True)
    assert refused.returncode == 2 and b"already exists" in refused.stderr
    assert path.read_bytes() == initial
    catalog = observations.low_temperature()
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert db.execute("SELECT count(*) FROM observations").fetchone() == (
            len(catalog),
        )
        assert db.execute("SELECT count(*) FROM sources").fetchone() == (
            len(catalog.sources),
        )
        assert {r[0] for r in db.execute("SELECT row_id FROM unheld")} == {
            r.row_id for r in catalog.find(held=False)
        }
        assert db.execute(
            "SELECT orientation, value_SI, reference_K, expansion_kind FROM unheld "
            "WHERE material='IN718' AND property='eps_th' AND T_K=77 ORDER BY orientation"
        ).fetchall() == [
            ("x", -0.00215, 290.0, "axial strain"),
            ("z", -0.00211, 290.0, "axial strain"),
        ]
        assert db.execute(
            "SELECT value_SI FROM unheld WHERE material='CuCrZr' AND route='LPBF' AND property='k' AND T_K=77 ORDER BY value_SI"
        ).fetchall() == [(53.3,), (258.3,), (401.7,), (414.4,)]
        assert (
            db.execute(
                "SELECT value_SI FROM unheld WHERE property='thermopower'"
            ).fetchall()
            == []
        )
        assert db.execute(
            "SELECT value_SI FROM unheld WHERE property='fracture_toughness' AND T_K=4 ORDER BY value_SI"
        ).fetchall() == [(114e6,), (119e6,)]
        with DATA.open(encoding="utf-8", newline="") as f:
            rows = {r["row_id"]: r for r in csv.DictReader(f)}
        db.row_factory = sqlite3.Row
        for row in db.execute("SELECT * FROM observations"):
            r = rows[row["row_id"]]
            assert set(row.keys()) == set(r)
            for key in r:
                assert ("" if row[key] is None else str(row[key])) == r[key]
        for source in db.execute("SELECT * FROM sources"):
            original = catalog.sources[source["source_id"]]
            assert source["sha256"] == original.sha256
            assert (
                json.loads(source["attribution"]) == original.as_dict()["attribution"]
            )


def test_sqlite_refuses_to_replace_an_unrelated_file(tmp_path):
    path = tmp_path / "notes"
    path.write_bytes(b"my research")
    with pytest.raises(subprocess.CalledProcessError):
        subprocess.run(
            [sys.executable, EXAMPLE, "--sqlite", str(path)],
            check=True,
            capture_output=True,
        )
    assert path.read_bytes() == b"my research"
