"""Local report ingestion must fail closed without distributing measurements."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from opensolids import observations as obs
from opensolids.cli.main import main
from opensolids.observations import _graham as reader

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".research-work"
PAPERS = (LOCAL / "stainless/thermo.pdf", LOCAL / "nickel/osti2.pdf")


def test_reports_are_opt_in_and_both_checked_before_parsing(
    tmp_path, monkeypatch, capsys
):
    a, b = tmp_path / "thermal.pdf", tmp_path / "companion.pdf"
    a.write_bytes(b"%PDF-invalid")
    b.write_bytes(b"%PDF-invalid-companion")
    monkeypatch.setattr(
        reader, "_pages", lambda _: pytest.fail("Parsed unchecked input")
    )
    for first in (tmp_path, a, tmp_path / "absent"):
        with pytest.raises(obs.IntegrityError, match="2396429"):
            obs.graham_king(first, b)
    monkeypatch.setattr(reader, "_THERMAL", reader.sha256(a.read_bytes()).hexdigest())
    with pytest.raises(obs.IntegrityError, match="2396436"):
        obs.graham_king(a, b)
    assert main(["observations", "--graham-king", str(a), str(b)]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "IntegrityError"
    with pytest.raises(SystemExit):
        main(["observations", "--thermomechanical", "--graham-king", str(a), str(b)])
    assert not obs.bundled().find(pack_id="local-graham-king")


def test_missing_optional_parser_and_unreadable_report(monkeypatch):
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, "pypdf", None)
        with pytest.raises(obs.ObservationError, match=r"opensolids\[pdf\]"):
            reader._pages(b"")
    pytest.importorskip("pypdf")
    with pytest.raises(obs.IntegrityError, match="source edition"):
        reader._pages(b"not a PDF")


def fixtures():
    # Invented values exercise the grammar. These are never release data.
    names = [f"{alloy}-P{i}" for alloy in ("SS", "IN") for i in range(1, 5)]
    pair = "900.00 ± 900.00"
    material = {
        name: "Stainless Steel 316L"
        if name.startswith("SS")
        else "Inconel 625"
        if name == "IN-P3"
        else "Inconel 718"
        for name in names
    }
    specimens = " ".join(
        f"{name} {material[name]} Laser Powder Bed EOS M290 SR1" for name in names
    )
    steel = " ".join(f"{name} {pair}" for name in names[:4])
    directional = " ".join(f"{t}° C {pair} {pair}" for t in range(100, 401, 50))
    pooled = " ".join(f"{name} {pair} {pair} {pair}" for name in names)
    return (
        [
            "TABLE I. " + steel,
            "625 sample (IN-P3)",
            "IN-P3 (Inconel 625) TABLE II. " + directional,
            "TABLE III. " + pooled,
        ],
        [
            "Table 1. Stainless steel samples Table 2. Inconel samples " + specimens,
            "",
            "",
        ],
    )


def test_direction_order_and_grade_are_checked_even_with_complete_tables(monkeypatch):
    a, b = fixtures()
    records = list(reader._extract(a, b))
    assert len(records) == 30
    assert [(item[0], axis) for item, _, _, _, _, axis in records if axis] == [
        ("SS-P2", axis) for _ in range(7) for axis in ("parallel", "perpendicular")
    ]
    for aa, bb in (
        (a[::-1], b),
        (a, b[1:]),
        (a, [b[0].replace("IN-P3", "IN-P2"), "", ""]),
        (a, [b[0].replace("Inconel 625", "Inconel 718"), "", ""]),
        ([a[0].replace("900.00", "800.00", 1), *a[1:]], b),
        ([*a[:2], a[2].replace("200°", "250°"), a[3]], b),
        ([*a[:3], a[3].replace("SS-P2", "OTHER")], b),
    ):
        with pytest.raises(obs.IntegrityError):
            list(reader._extract(aa, bb))
    # A parseable transcription of the right shape must still match the independent pin.
    monkeypatch.setattr(reader, "_read", lambda path, *_: path)
    monkeypatch.setattr(reader, "_pages", lambda name: a if name == "thermal" else b)
    with pytest.raises(obs.IntegrityError, match="transcription"):
        obs.graham_king("thermal", "companion")


@pytest.mark.skipif(
    not all(p.is_file() for p in PAPERS), reason="Optional original reports"
)
def test_original_reports_are_isolated_traceable_and_reject_swaps(tmp_path, capsys):
    pytest.importorskip("pypdf")
    with pytest.raises(obs.IntegrityError, match="2396429"):
        obs.graham_king(*reversed(PAPERS))
    tampered = tmp_path / "changed.pdf"
    tampered.write_bytes(PAPERS[1].read_bytes() + b"\n")
    with pytest.raises(obs.IntegrityError, match="2396436"):
        obs.graham_king(PAPERS[0], tampered)
    db = obs.graham_king(*PAPERS)
    assert len(db) == 30 and len(db.find(held=False)) == 28
    assert {rule for r in db.find() for rule in r.holds} == {"mines-pool", "in-p2-cp"}
    assert len(db.find(property="cp")) == 8
    assert not db.find(property="k") and not db.find(material="SS316")
    assert {r.condition_id for r in db.find(material="IN625")} == {"ni-625-mines-p3"}
    assert len(db.find(material="IN718")) == 6
    for row in db.find():
        assert row.research_manifest_sha256 is None
        assert set(row.dependencies) == {row.source_id, "ni-mines-mechanical"}
        assert row.support[0]["sha256"] == reader._COMPANION
        assert row.review_status == ("hold" if row.held else "research_only")
        assert row.history["irradiated"] is False
        assert row.uncertainty_SI > 0
        assert row.value_SI == pytest.approx(
            row.value * (1000 if row.property == "cp" else 1e-6)
        )
    with pytest.raises(obs.AmbiguousObservation):
        db.get(temperature=473.15, property="diffusivity")
    for axis in ("parallel", "perpendicular"):
        results = db.find(orientation=axis)
        assert sorted(r.T_K for r in results) == [
            t + 273.15 for t in range(100, 401, 50)
        ]
        assert all(r.n == 3 and not r.held for r in results)
    assert (
        main(
            [
                "observations",
                "--graham-king",
                *map(str, PAPERS),
                "--material",
                "IN625",
                "--unheld",
            ]
        )
        == 0
    )
    cli = json.loads(capsys.readouterr().out)
    assert {v["row_id"] for v in cli} == {r.row_id for r in db.find(material="IN625")}
    assert not obs.bundled().find(source_id="ss-mines-th")
    assert set(tmp_path.iterdir()) == {tampered}
