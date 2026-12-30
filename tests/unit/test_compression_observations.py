"""Independent controls for six LPBF IN625 cylinders, including unavailable cells."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.observations import _load
from opensolids.observations._compression import compression
from opensolids.units import UREG

ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "tools/compression_observations.py"
WORK = ROOT / ".research-work"
DATABASE = WORK / "evidence.sqlite"
RAW = ("2681.json", "2681ans.xlsx", "2681cal.xlsx", "2681.docx", "nist625.pdf")

# NIST mds2-2681 Sheet1!B4:K9, offset yield then stresses at signed true strains.
TESTS = (
    ("V3", "BD", 298, (750, 770, 806, 897, 1042, 1177, 1290, 1377, 1439, 1483)),
    ("V1", "BD", 523, (608, 675, 720, 809, 941, 1063, 1160, 1244, 1310, None)),
    ("V2", "BD", 773, (622, 655, 696, 784, 903, 1012, 1109, 1177, 1229, None)),
    ("TT3", "TD", 298, (740, 757, 796, 865, 960, 1062, 1165, 1260, 1338, 1409)),
    ("TT1", "TD", 523, (600, 656, 702, 767, 857, 938, 1018, 1094, 1166, 1232)),
    ("TT2", "TD", 773, (577, 622, 663, 737, 818, 901, 986, 1056, 1140, None)),
)


@pytest.fixture(scope="module")
def db():
    return compression()


def test_catalog_provenance(db):
    assert db.pack_id == "compression" and len(db) == 57
    assert not db.find(held=True)
    assert {c.condition_id: len(c.row_ids) for c in db.discover()} == {
        "ni-625-b3-bd": 28,
        "ni-625-b3-td": 29,
    }
    assert len(db.sources) == 1
    row = db.get("0f934dcdc11bfd7c623f7a8d")
    assert row.source_id == "ni-nist-2681" and row.source.doi == "10.18434/mds2-2681"
    assert row.source.attribution["authors"] == "Robert Carson and Lyle Levine"
    assert row.source.rights_url == "https://www.nist.gov/open/license"
    assert (
        row.source.sha256
        == "ddd45a7be9c87528369ec919226ce57c7038d7e9a7452f601d88a9fb97812ce4"
    )
    assert len(row.support) == 5
    assert {s["url"]: s["sha256"] for s in row.support}[
        row.source.url
    ] == row.source.sha256
    assert row.split_block == "ni-nist-2588" and row.dependencies == ("ni-nist-2681",)
    assert row.research_manifest_sha256 and row.revision == db.revision
    with pytest.raises(TypeError):
        row.history["true_strain"] = 0
    copy = json.loads(json.dumps(row.as_dict(), allow_nan=False))
    copy["history"]["sample_id"] = "unrelated"
    assert row.history["sample_id"] == "BD-298K"


@pytest.mark.parametrize("index,test", tuple(enumerate(TESTS, 4)))
def test_original_coordinates_and_compressive_signs(db, index, test):
    specimen, direction, t, values = test
    orientation = "build Z" if direction == "BD" else "transverse Y"
    rows = db.find(
        method="uniaxial_compression",
        material="IN625",
        grade="Inconel 625",
        route="LPBF",
        state="as-built, no stress relief",
        specimen_id=specimen,
        orientation=orientation,
        temperature=t,
    )
    by_key = {r.property: r for r in rows}
    for column, pct, mpa in zip(
        "BCDEFGHIJK",
        (None, -1, -2, -5, -10, -15, -20, -25, -30, -35),
        values,
        strict=True,
    ):
        key = (
            "compressive_yield" if pct is None else f"stress_compressive_true_{-pct:02}"
        )
        if mpa is None:
            assert pct == -35 and key not in by_key
            continue
        row = by_key.pop(key)
        assert row.locator == f"Sheet1!{column}{index} | {direction}-{t}K"
        assert (row.value, row.unit, row.value_SI, row.unit_SI) == (
            mpa,
            "MPa",
            mpa * 10**6,
            "Pa",
        )
        assert row.basis == "derived" and row.review_status == "observation_only"
        assert (
            row.uncertainty is row.n is row.event_observed is row.right_censored is None
        )
        assert (
            row.original["temperature"] == str(t)
            and row.original["temperature_unit"] == "K"
        )
        h = row.history
        assert h["full_specimen_id"] == "AMB2018-625-CBM-B3-P3-" + specimen
        assert h["nominal_strain_rate_per_s"] == 0.001
        assert h["control"].startswith("strain" if t == 298 else "constant crosshead")
        assert h["lubricant"] == (
            "molybdenum disulfide" if t == 298 else "boron nitride"
        )
        assert h["true_strain_pct"] == pct
        if pct is None:
            assert h["offset_pct"] == 0.2 and h["true_strain"] is None
            assert "unspecified" in h["stress_basis"]
        else:
            assert h["offset_pct"] is None and h["true_strain"] == pct / 100
            assert h["stress_basis"] == "true"
    assert not by_key


def test_no_alias_no_interpolation_no_tensile_substitution(db):
    for filters in (
        {"property": "sigma_y"},
        {"property": "sigma_y_true"},
        {"property": "sigma_uts"},
        {"method": "uniaxial_tensile"},
        {"material": "IN718"},
        {"grade": "IN625"},
        {"orientation": "X"},
        {"route": "DED"},
        {"temperature": "RT"},
        {"temperature": UREG.Quantity(250, "degC")},
        {"event_observed": False},
        {"specimen_id": "V2", "property": "stress_compressive_true_35"},
    ):
        assert not db.find(**filters) and not db.discover(**filters)
    assert (
        db.get(
            specimen_id="V1",
            temperature=UREG.Quantity(249.85, "degC"),
            property="compressive_yield",
        ).value
        == 608
    )
    with pytest.raises(obs.AmbiguousObservation):
        db.get(temperature=298, property="compressive_yield")
    with pytest.raises(obs.ObservationNotFound):
        db.get("0f934dcdc11bfd7c623f7a8d", specimen_id="TT3")
    with pytest.raises(obs.UnsupportedRequest):
        db.evaluate(temperature=298, property="compressive_yield")


def test_digest_rejects_modified_data(monkeypatch):
    read = _load._pack_bytes
    monkeypatch.setattr(_load, "_pack_bytes", lambda filename: read(filename) + b" ")
    with pytest.raises(obs.IntegrityError, match="Digest mismatch"):
        compression()


@pytest.mark.skipif(not DATABASE.is_file(), reason="Requires local evidence index")
@pytest.mark.parametrize("originals", [False, True])
def test_rebuild(db, originals):
    args = [sys.executable, "-B", str(BUILDER)]
    if originals:
        if not all((WORK / "nickel" / name).is_file() for name in RAW):
            pytest.skip("No local compression archive")
        pytest.importorskip("openpyxl")
        if importlib.util.find_spec("pymupdf") is None:
            pytest.skip("Optional PDF reader required by the builder")
        args.extend(["--raw", str(WORK)])
    else:
        historical = obs.open_research(DATABASE)
        for row in db.find():
            old = historical.get(row.row_id)
            assert row.original == old.original and row.holds == old.holds
            assert row.value_SI == old.value_SI and row.split_block == old.split_block
    result = subprocess.run(args, cwd=ROOT, capture_output=True, check=True)
    assert db.revision.encode() in result.stdout
