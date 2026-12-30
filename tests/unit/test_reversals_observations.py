"""Validate Mendeley v2 specimen counts and the treatment of censored observations."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.observations._reversals import reversals

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def db():
    return reversals()


def test_specimens_and_mapping_fingerprint(db):
    rows = db.find(
        material="AlSi10Mg",
        route="LPBF",
        property="fatigue_reversals",
        method="axial_fatigue",
        temperature="RT",
        life_unit="reversal",
        orientation="unknown",
        held=False,
    )
    assert (
        db.pack_id == "reversals"
        and len(rows) == len(db) == 72
        and len(db.discover()) == 9
    )
    assert len({r.specimen_id for r in rows}) == len({r.row_id for r in rows}) == 72
    assert not db.find(temperature=298.15) and not db.find(temperature="unknown")
    assert not db.find(life_unit="cycle") and not db.find(
        property="fatigue_life_cycles"
    )
    records = []
    for row in sorted(rows, key=lambda r: r.history["workbook_row"]):
        h, load = row.history, row.loading
        i, j = h["workbook_row"], h["mapping_row"]
        assert row.locator == f"AlSi10Mg Test Results!C{i}:E{i}"
        assert load["status_locator"] == f"Specimen Mapping!D{j}:H{j}"
        assert h["case_id"] == load["case_id"] == f"dur-al-{i:03}"
        assert (
            row.value
            == row.value_SI
            == h["end_reversals"]
            == int(row.original["value"])
        )
        assert row.unit == row.unit_SI == "1" and row.n == 1 and row.basis == "measured"
        assert row.uncertainty is row.T_K is row.uncertainty_SI is None
        assert load["control"] == "force" and load["endpoint"] == "complete_separation"
        assert load["waveform"] == "sinusoidal" and load["frequency_Hz"] == "5"
        assert load["ratio_kind"] == "stress" and load["ratio"] == "0.1"
        assert (
            h["max_stress_Pa"]
            == int(load["max_stress_MPa"]) * 1e6
            == h["max_stress_MPa"] * 1e6
        )
        assert h["thickness_mm"] == int(load["thickness_mm"])
        assert (
            row.condition.form
            == f"{h['parent_geometry']}, {h['thickness_mm']} mm specimen"
        )
        records.append(
            f"{i},{j},{h['thickness_mm']},{h['parent_geometry']},{row.specimen_id},"
            f"{h['max_stress_MPa']},{int(row.value)},{h['mapping_runout']},"
            f"{'Yes' if h['xct_scanned'] else 'No'},{'Yes' if h['fractography'] else 'No'}\n"
        )
    # Independent extraction of the original XLSX XML and shared strings.
    # Test-sheet A–E joined with mapping G, I and J in test-sheet row order.
    assert (
        sha256("".join(records).encode()).hexdigest()
        == "0e87894951451b08330ef331fe3687c4561ba6a10f84d1e72dcb69ad25bdc9c9"
    )


def test_runouts_are_reversal_lower_bounds(db):
    censored = db.find(right_censored=True)
    events = db.find(event_observed=True)
    assert len(censored) == 19 and len(events) == 53
    assert Counter(r.history["max_stress_MPa"] for r in censored) == {100: 11, 110: 8}
    assert Counter(r.history["max_stress_MPa"] for r in events) == {
        100: 5,
        110: 12,
        125: 27,
        150: 9,
    }
    assert Counter(r.condition_id for r in censored) == {
        "dur-al-w1": 3,
        "dur-al-w2": 2,
        "dur-al-w3": 2,
        "dur-al-s1": 3,
        "dur-al-s2": 1,
        "dur-al-s3": 1,
        "dur-al-l1": 2,
        "dur-al-l2": 2,
        "dur-al-l3": 3,
    }
    for r in censored:
        assert r.statistic == "right-censored runout" and "right censored" in r.flags
        assert r.value == r.history["runout_threshold_reversals"] == 10_000_000
        assert (
            r.history["failure_reversals"] is None
            and r.history["mapping_runout"] == "Yes"
        )
    for r in events:
        assert r.statistic == "failure" and not r.right_censored
        assert 0 < r.value == r.history["failure_reversals"] < 10_000_000
        assert r.history["mapping_runout"] == "No" and "right censored" not in r.flags
    assert db.get(specimen_id="T3W_4 (4)").value == 9_579_572
    assert db.get(specimen_id="T1W_2 (5)").value == 321_770


def test_ancillary_flags_preserve_test_identity(db):
    short = db.find(flag="short specimen ID", right_censored=True)
    assert {r.specimen_id for r in short} == {"T1S", "T1L", "T3w"}
    assert db.get(specimen_id="T3w").row_id == "6f7b4f6025bf7cfde35703c7"
    assert not db.find(specimen_id="T3W")
    assert {r.specimen_id for r in db.find() if r.history["xct_scanned"]} == {
        "T1L_2 (1)",
        "T2L_2 (1)",
        "T3W_8 (1)",
        "T3S_2 (1)",
    }
    for untested in ("T1W_2 (1)", "T1S_2 (1)", "T2W_1 (1)", "T2S_1 (1)", "T3L_2 (1)"):
        assert not db.find(specimen_id=untested)
    assert sum(r.history["fractography"] for r in db.find(event_observed=True)) == 45
    assert not any(r.history["fractography"] for r in db.find(right_censored=True))
    assert db.get(specimen_id="T1W_2 (3)").event_observed
    assert not db.get(specimen_id="T1W_2 (3)").history["fractography"]


def test_workbook_rights_and_citation_are_separate(db):
    row = db.get(specimen_id="T1S")
    assert (
        row.dependencies
        == tuple(sorted(db.sources))
        == ("dur-al-life", "dur-al-map", "dur-al-method")
    )
    assert (
        len(db.source_links) == 2 and row.source_id == row.split_block == "dur-al-life"
    )
    assert row.loading["status_source_id"] == "dur-al-map"
    assert row.loading["protocol_source_id"] == "dur-al-method"
    assert len(row.support) == 2
    for key, support in zip(("dur-al-life", "dur-al-map"), row.support, strict=True):
        source = db.sources[key]
        assert source.rights == source.attribution["license"] == "CC BY 4.0"
        assert source.rights_url == "https://creativecommons.org/licenses/by/4.0/"
        assert (
            source.doi == "10.17632/w4vsnk9z6w.2"
            and source.attribution["authors"] == "Keivan Rahmdel"
        )
        assert source.sha256 == support["sha256"] and len(source.sha256) == 64
        assert support["url"].startswith("https://data.mendeley.com/public-files/")
    method = db.sources["dur-al-method"]
    assert (
        method.rights == row.history["protocol_rights"] == "CC BY-NC 4.0, citation only"
    )
    assert method.doi == row.history["protocol_doi"] == "10.1016/j.dib.2026.113449"
    assert json.loads(json.dumps(row.as_dict(), allow_nan=False))["right_censored"]
    with pytest.raises(TypeError):
        row.history["failure_reversals"] = 10_000_000
    for call in (db.evaluate, db.allowable):
        with pytest.raises(obs.UnsupportedRequest):
            call(material="AlSi10Mg")


def test_pack_digest_is_required(monkeypatch):
    raw = _load._pack_bytes("_reversals/reversals.json")
    monkeypatch.setattr(_load, "_pack_bytes", lambda _: raw + b" ")
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        reversals()


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    if not (ROOT / "research/verify.py").is_file():
        pytest.skip("Research checkout unavailable")
    path = tmp_path_factory.mktemp("reversals") / "archive.sqlite"
    subprocess.run(
        [sys.executable, "-B", "research/verify.py", "--database", str(path)],
        cwd=ROOT,
        check=True,
    )
    return path


def test_archive_equivalence_and_read_only_builder(index, db):
    pack = ROOT / "src/opensolids/observations/_reversals/reversals.json"
    before = pack.stat().st_mtime_ns
    subprocess.run(
        [
            sys.executable,
            "-B",
            "tools/reversals_observations.py",
            "--database",
            str(index),
        ],
        cwd=ROOT,
        check=True,
    )
    assert pack.stat().st_mtime_ns == before
    archive = obs.open_research(index)
    assert len(archive.find(source_id="dur-al-life")) == len(db)
    for r in db.find():
        previous = archive.get(r.row_id)
        assert (
            r.original == previous.original and r.condition_id == previous.condition_id
        )
        assert r.specimen_id == previous.specimen_id and r.loading == previous.loading
        assert r.event_observed == previous.event_observed and r.holds == previous.holds


def test_archived_raw_workbooks_if_available(index):
    root = ROOT / ".research-work"
    if not all(
        (root / "durability" / fn).is_file()
        for fn in ("Fatigue results AlSi10Mg.xlsx", "Specimen_Mapping.xlsx")
    ):
        pytest.skip("Local Mendeley v2 workbooks unavailable")
    pytest.importorskip("openpyxl")
    subprocess.run(
        [
            sys.executable,
            "-B",
            "tools/reversals_observations.py",
            "--database",
            str(index),
            "--raw",
            str(root),
        ],
        cwd=ROOT,
        check=True,
    )
