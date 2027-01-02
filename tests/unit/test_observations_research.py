"""The opt-in catalog must match the local evidence snapshot, with all holds intact."""

import importlib.util
import json
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.units import UREG

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def database(tmp_path_factory):
    if not (ROOT / "research/verify.py").is_file():
        pytest.skip("Optional research checkout not present")
    path = tmp_path_factory.mktemp("research") / "index #1.sqlite"
    # Use the checked-out data only. The generator requires no source cache.
    for script in (
        "research/verify.py",
        "tools/observations_pilot.py",
        "tools/observations_experimental.py",
    ):
        subprocess.run(
            [sys.executable, "-B", script, "--database", str(path)],
            cwd=ROOT,
            check=True,
        )
    return path


@pytest.fixture(scope="module")
def catalog(database):
    return obs.open_research(database)


def test_can_reproduce_every_sql_row(database, catalog):
    assert (
        len(catalog) == 5720
        and len(catalog.sources) == 111
        and len(catalog.conditions) == 527
    )
    assert len(catalog.source_links) == 25
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        for sql in db.execute("SELECT * FROM evidence"):
            record = catalog.get(sql["row_id"])
            for field in (
                "T_K",
                "value_SI",
                "unit_SI",
                "uncertainty_SI",
                "reference_K",
                "source_id",
                "condition_id",
                "locator",
                "statistic",
                "property",
                "basis",
            ):
                assert getattr(record, field) == sql[field]
            assert record.original == {key: sql[key] for key in record.original}
            assert record.condition.material == sql["family"]
            assert record.condition.reported_material == sql["material"]
            assert set(record.holds) == set(filter(None, sql["hold_ids"].split("|")))
            assert record.review_status == ("hold" if record.held else "research_only")
            assert record.event_observed == sql["event_observed"]
    assert not list(database.parent.glob(database.name + "-*"))


def test_grade_and_temperature_boundaries(catalog):
    for name, count in {
        "C101": 262,
        "C101 family": 60,
        "Al6061-T6511": 182,
        "Al6061-T6/T6511": 7,
        "SS316": 502,
        "SS316/316L dual": 42,
    }.items():
        matches = catalog.find(material=name)
        assert len(matches) == count and all(
            r.condition.material == name for r in matches
        )
    assert not catalog.find(material="T6511")
    assert not catalog.find(material="SS316", grade="316L")
    assert len(catalog.find(temperature="RT")) == 1233
    assert len(catalog.find(temperature="unknown")) == 417
    req = {"condition_id": "cv-c101-h02-flat", "property": "sigma_y"}
    numeric = catalog.get(**req, temperature=UREG.Quantity(68, "degF"))
    assert numeric.T_K == 293.15 and numeric.original["temperature_unit"] == "degF"
    assert numeric.row_id == catalog.get(**req, temperature=293.15).row_id


def test_holds_runouts_and_reference_states(catalog):
    held = catalog.find(held=True)
    assert len(held) == 1103 and sum(len(r.holds) for r in held) == 1107
    assert sum(r.value_SI is None for r in held) == 47
    assert all(
        r.holds["thermal-closure"]
        for r in catalog.find(source_id="ni-718-thermal", temperature=1273.15)
    )
    runouts = catalog.find(event_observed=False)
    assert len(runouts) == 41 and {r.life_unit for r in runouts} == {
        "cycle",
        "reversal",
    }
    assert all(r.right_censored and "right censored" in r.flags for r in runouts)
    assert len(catalog.find(source_id="ax-gumbleton", reference_temperature=250)) == 35
    item = catalog.get(source_id="ax-gumbleton", temperature=6)
    assert (
        item.reference_K == 250
        and item.loading["reference_frequency_Hz"] == "2524491680"
    )
    assert item.event_observed is item.right_censored is None
    assert catalog.get(specimen_id="004A11f").history["end_cycles"] == 44976


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE observations SET value='12' WHERE row_id='bab966693dc6049f26be27b1'",
        "UPDATE holds SET reason='harmless' WHERE rule='bam-interruption'",
        "DELETE FROM row_holds WHERE rule='bam-interruption'",
        "UPDATE loading SET event_observed=1 WHERE event_observed=0",
        "UPDATE sources SET rights='CC0'",
        "DROP VIEW evidence",
        "DROP INDEX by_property",
        "CREATE INDEX unexpected ON observations(value)",
        "CREATE TRIGGER unexpected AFTER DELETE ON observations BEGIN SELECT 1; END",
        "PRAGMA application_id=1",
        "PRAGMA user_version=99",
    ],
)
def test_rejects_modified_snapshot(database, tmp_path, sql):
    path = tmp_path / "modified.sqlite"
    shutil.copyfile(database, path)
    with closing(sqlite3.connect(path)) as db:
        db.execute(sql)
        db.commit()
    with pytest.raises(obs.IntegrityError):
        obs.open_research(path)


def test_no_fallback_to_pilot_or_write(tmp_path):
    path = tmp_path / "missing.sqlite"
    with pytest.raises(obs.IntegrityError):
        obs.open_research(path)
    assert not path.exists()
    path.write_bytes(b"not SQLite")
    with pytest.raises(obs.IntegrityError):
        obs.open_research(path)
    assert path.read_bytes() == b"not SQLite"


@pytest.mark.parametrize("suffix", ["-wal", "-shm", "-journal"])
def test_sidecars_fail_closed_without_modifying_files(database, tmp_path, suffix):
    path = tmp_path / "copied.sqlite"
    shutil.copyfile(database, path)
    sidecar = tmp_path / (path.name + suffix)
    sidecar.write_bytes(b"active")
    with pytest.raises(obs.IntegrityError, match="checkpoint"):
        obs.open_research(path)
    assert path.read_bytes() == database.read_bytes()
    assert sidecar.read_bytes() == b"active"


def test_current_local_view_is_a_union_with_reviewed_records(catalog, database):
    current = obs.reviewed_research(database)
    bundled = obs.bundled()
    matched = {r.row_id for r in bundled.find()}
    archived = {r.row_id for r in catalog.find()}
    assert {r.row_id for r in current.find()} == matched | archived
    assert (
        len(current) == 7884
        and len(current.find(held=True)) == 1205
        and len(current.sources) == 138
        and len(current.conditions) == 608
    )
    assert current.revision not in (catalog.revision, bundled.revision)
    for row in current.find():
        assert row.source is current.sources[row.source_id]
        assert row.condition is current.conditions[row.condition_id]
        if row.row_id in matched:
            assert row.as_dict() == bundled.get(row.row_id).as_dict() | {
                "query": {"purpose": "observation"}
            }
        else:
            prior = catalog.get(row.row_id)
            assert row.review_status in {"research_only", "hold"}
            assert row.pack_id == "local-review" and row.revision == current.revision
            assert (
                row.original == prior.original
                and row.holds.keys() >= prior.holds.keys()
            )
    conflict = current.find(hold_id="c101-stock-identity")
    assert len(conflict) == 15 and all(
        r.condition.reported_material == "C101" for r in conflict
    )
    assert not current.find(condition_id="cv-mono-c101", material="C101")
    assert not current.find(condition_id="cv-mono-c101", grade="C10100")
    assert len(current.find(hold_id="bnl-conductor-identity")) == 31
    assert not current.find(condition_id="cp-110-h02", held=False)
    assert len(catalog.find(condition_id="cv-mono-c101", held=False)) == 15
    assert current.get(specimen_id="90-XY.17-4", property="E").held
    assert current.get(specimen_id="0-X.01-1", property="E").pack_id == "ambench"


def test_review_cli(database, capsys):
    from opensolids.cli.main import main

    assert (
        main(
            [
                "observations",
                "--reviewed-database",
                str(database),
                "--hold-id",
                "c101-stock-identity",
                "--discover",
            ]
        )
        == 0
    )
    (item,) = json.loads(capsys.readouterr().out)
    assert (
        item["condition"]["condition_id"] == "cv-mono-c101" and item["held_count"] == 15
    )


def test_review_rejects_identity_changes_and_undocumented_clearance(catalog):
    from opensolids.observations._review import _validate_update

    row = catalog.get(specimen_id="004A11f")
    for altered in (
        replace(row, value=0),
        replace(row, holds={}),
        replace(row, condition=replace(row.condition, condition_id="another")),
    ):
        with pytest.raises(obs.IntegrityError):
            _validate_update(row, altered)
    old = catalog.find(source_id="ht-avila")[0]
    with pytest.raises(obs.IntegrityError):
        _validate_update(old, replace(old, holds={}))


def test_invalid_path_is_a_catalog_error(tmp_path):
    for path in (tmp_path, None, str(tmp_path) + "\0.sqlite", 3):
        with pytest.raises(obs.IntegrityError):
            obs.open_research(path)


def test_replacement_during_read_is_rejected(database, tmp_path, monkeypatch):
    from opensolids.observations import _storage

    path = tmp_path / "copy.sqlite"
    shutil.copyfile(database, path)
    original = _storage._file_state

    def changed(file):
        state = original(file)
        # Simulate a different file at the same location after the read.
        monkeypatch.setattr(_storage, "_file_state", lambda file: (*state, "replaced"))
        return state

    monkeypatch.setattr(_storage, "_file_state", changed)
    with pytest.raises(obs.IntegrityError, match="changed"):
        obs.open_research(path)


def test_unknown_cycle_status_does_not_become_a_failure_or_runout(catalog):
    rows = catalog.find(source_id="cv-mono", life_unit="cycle")
    assert len(rows) == 53
    assert all(row.event_observed is row.right_censored is None for row in rows)
    for flag in (False, True):
        assert not catalog.find(
            source_id="cv-mono", life_unit="cycle", event_observed=flag
        )
        assert not catalog.find(
            source_id="cv-mono", life_unit="cycle", right_censored=flag
        )


def test_offset_queries_recover_every_original_source_temperature(catalog):
    for row in catalog.find():
        unit = row.original["temperature_unit"]
        if unit in ("degC", "degF"):
            q = UREG.Quantity(float(row.original["temperature"]), unit)
            assert catalog.get(row.row_id, temperature=q).T_K == row.T_K


def test_archive_and_later_report_review_are_distinct(catalog):
    bundled = obs.bundled()
    by_id = {r.row_id: r for r in catalog.find()}
    overlap = [r for r in bundled.find() if r.row_id in by_id]
    assert len(overlap) == 2402
    for r in overlap:
        old = by_id[r.row_id]
        if r.pack_id == "steel" and r.property == "rho":
            # Table 1 omits the replicate count. The ledger assumed a single test.
            assert old.n == 1 and r.n is None
            assert "matolich-density-method" in r.holds
            assert dict(old.original, n="") == r.original
        else:
            assert old.original == r.original
    revised = [r for r in overlap if by_id[r.row_id].holds != r.holds]
    assert len(revised) == 161
    bars = [r for r in revised if r.pack_id == "experimental"]
    assert len(bars) == 18 and {r.locator for r in bars} == {
        f"St_C_3!{col}{i}" for col in "LN" for i in range(5, 14)
    }
    for r in bars:
        assert r.held and "bam-sheet-dimensions" in r.holds
        assert not by_id[r.row_id].held and r.value_SI == by_id[r.row_id].value_SI
    assert sum(r.pack_id == "tensile" for r in revised) == 2
    assert sum(r.pack_id == "cryogenic" for r in revised) == 20
    assert sum(r.pack_id == "cucrzr" for r in revised) == 9
    service = [r for r in revised if r.pack_id == "service"]
    assert len(service) == 90 and all(
        "ss316l-avila" in by_id[r.row_id].holds for r in service
    )
    assert sum(r.held for r in service) == 1
    assert len([r for r in revised if r.pack_id == "thermal"]) == 16
    assert len([r for r in revised if r.pack_id == "steel"]) == 2
    reports = [r for r in revised if r.pack_id == "reports"]
    assert len(reports) == 4
    for r in reports:
        assert r.pack_id == "reports" and r.condition_id == "cv-plate"
        assert r.basis == "estimated" and "aerojet-head-travel" in r.holds
        assert by_id[r.row_id].basis == "measured"
        assert by_id[r.row_id].review_status != "observation_only"


def test_reconciliation_requires_the_original_and_the_full_review_population(catalog):
    from opensolids.observations._review import reconcile

    packaged = obs.bundled()
    with pytest.raises(obs.IntegrityError, match="verified local research"):
        reconcile(packaged, catalog)
    raw = next(r for r in catalog.find() if r.condition_id == "cv-mono-c101")
    conflict = replace(packaged, _rows={**packaged._rows, raw.row_id: raw})
    with pytest.raises(obs.IntegrityError, match="Unresolved copper identity"):
        reconcile(catalog, conflict)
    partial = dict(catalog._rows)
    del partial[raw.row_id]
    with pytest.raises(obs.IntegrityError, match="copper review population"):
        reconcile(replace(catalog, _rows=partial), packaged)


def test_local_holds_only_cover_the_affected_cells(catalog):
    from opensolids.observations._review import reconcile

    reviewed = reconcile(catalog, obs.bundled())
    decisions = {
        "cortis-water": 9,
        "ornl-elongation-neck": 4,
        "ornl-temperature": 2,
        "ornl-yield-units": 1,
        "ornl-gauge-fracture": 2,
        "sandia-fdtr-comparison": 1,
    }
    for key, count in decisions.items():
        rows = reviewed.find(hold_id=key)
        assert len(rows) == count
        for row in rows:
            assert row.held and row.pack_id == "local-review"
            assert not catalog.get(row.row_id).held
            assert row.original == catalog.get(row.row_id).original
    assert (
        len(reviewed.find(source_id="ss-ornl78", property="sigma_y", held=False)) == 129
    )
    assert (
        len(reviewed.find(source_id="ss-ornl78", property="sigma_uts", held=False))
        == 130
    )
    assert reviewed.get(locator="Table 7, test 15455", property="sigma_y").held
    assert not reviewed.get(locator="Table 7, test 15455", property="sigma_uts").held
    assert {r.property for r in reviewed.find(hold_id="ornl-elongation-neck")} == {
        "elongation"
    }
    assert not reviewed.find(source_id="gc-cortis", property="rho", held=False)
    assert len(reviewed.find(source_id="gc-cortis", property="G", held=True)) == 2
    xie = reviewed.get(source_id="lc-xie", property="rho")
    assert xie.T_K is None and "Calculation context only" in xie.notes
    assert "diffusivity only" in reviewed.get("686c79381507ea9bf21690b0").notes


def test_local_holds_cannot_disappear_in_a_later_pack(catalog):
    from opensolids.observations._review import reconcile

    uid = "72bb0165999fb491cae2b591"
    packaged = obs.bundled()
    conflict = replace(packaged, _rows={**packaged._rows, uid: catalog.get(uid)})
    with pytest.raises(obs.IntegrityError, match=uid):
        reconcile(catalog, conflict)


def test_priority_queue_reproduces_the_local_review(database):
    result = subprocess.run(
        [sys.executable, "-B", "tools/priority_review.py", "--database", str(database)],
        capture_output=True,
        check=True,
        text=True,
        cwd=ROOT,
    )
    assert "67 priority gaps and 551 local observations" in result.stdout


def test_local_review_cross_checks_original_documents(database):
    base = ROOT / ".research-work"
    if not all(
        (base / name).is_file()
        for name in (
            "stainless/ornl-5384.pdf",
            "grcop/mdpi.pdf",
            "stainless/sandia.pdf",
            "stainless/thermo.pdf",
        )
    ):
        pytest.skip("Requires the optional research PDFs")
    if importlib.util.find_spec("pymupdf") is None:
        pytest.skip("Optional PDF reader required by the builder")
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "tools/priority_review.py",
            "--database",
            str(database),
            "--raw",
            str(base),
        ],
        capture_output=True,
        check=True,
        text=True,
        cwd=ROOT,
    )
    assert "Verified 132 temperature pairs and 264 strength pairs" in result.stdout
