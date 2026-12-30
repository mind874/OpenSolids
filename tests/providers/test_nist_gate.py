"""Exercise both the released equations and failure paths of the standalone gate."""

from __future__ import annotations

import importlib.util
import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture(scope="module")
def gate():
    path = Path(__file__).resolve().parents[2] / "tools/nist_gate.py"
    spec = importlib.util.spec_from_file_location("nist_gate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_full_gate_and_machine_report(gate, capsys):
    assert gate.main(["--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "passed"
    assert report["module"] == str(gate.osl.__file__)
    assert report["edition"] == "nist-trc-cryogenics-2026-12-29"
    assert report["digits"] == 40 and report["grid_size"] == 4097
    assert report["lookups"] == 20 and report["curves"] == 21
    assert report["columns"] == 24 and report["branches"] == 28
    assert report["samples_per_lookup_path"] >= 28 * (2 * 4097 - 30)
    assert report["scalar_checks_per_lookup_path"] >= 300
    assert report["rejected_temperatures_per_lookup_path"] == 68
    assert report["checkpoints"] == 287 and report["checkpoints_accepted"] == 278
    assert {tuple(x) for x in report["checkpoints_rejected"]} == {
        ("nist-cryo:aluminum-6061-t6", "k", 1),
        ("nist-cryo:stainless-steel-304", "k", 1),
        ("nist-cryo:stainless-steel-316", "k", 1),
        ("ss304", "k", 1),
        ("ss316", "k", 1),
        *(("nist-cryo:inconel-718", "k", t) for t in (4, 293, 293.15, 300)),
    }
    results = report["results"]
    assert {r["canonical"] for r in results} == set(gate.CANONICAL.values())
    assert {r["provider"] for r in results} == {
        "nist-cryo:" + k for k in gate.CANONICAL
    }
    assert sum(r["property"] == "eps_th" for r in results) == 4
    for row in results:
        assert row["rejected_inputs"] >= 2
        assert row["samples"] >= row["branches"] * (2 * 4097 - 30)
        assert row["absolute"]["T_K"] > 0 and row["relative"]["T_K"] > 0
        if row["property"] == "eps_th":
            assert abs(row["relative"]["expected_SI"]) >= 1e-6
            assert row["absolute"]["error"] <= 1e-15
            assert row["near_zero_count"] >= 4
            assert row["max_abs_near_zero"] <= 1e-15
        else:
            assert row["relative"]["error"] <= 1e-9
            assert row["near_zero_count"] == 0


@pytest.mark.parametrize("pin", ["POINTS_PIN", "FITS_PIN"])
def test_changed_controls_fail_closed(gate, monkeypatch, capsys, pin):
    monkeypatch.setattr(gate, pin, "changed")
    assert gate.main([]) == 1
    streams = capsys.readouterr()
    assert not streams.out and "Changed control file" in streams.err


def test_public_fixtures_match_and_cannot_mask_partial_controls(
    gate, monkeypatch, tmp_path
):
    expected = gate._controls()
    monkeypatch.setattr(gate, "CHECKS", tmp_path / "missing")
    assert gate._controls() == expected
    monkeypatch.setattr(gate, "CHECKS", tmp_path)
    with pytest.raises(FileNotFoundError):
        gate._controls()


def test_join_and_domain_neighbors(gate, monkeypatch):
    columns, points, _, _ = gate._controls()
    monkeypatch.setattr(gate, "POINTS", 9)
    key = "stainless-steel-316", "cp"
    ts, expected, valid, rejected, branches = gate._samples(columns[key], points[key])
    assert branches == 2
    above = math.nextafter(50, math.inf)
    below = math.nextafter(50, -math.inf)
    assert {below, 50, above} <= set(valid)
    assert {4, math.nextafter(4, 5), math.nextafter(300, 299), 300} <= set(valid)
    assert {math.nextafter(4, 3), math.nextafter(300, 301)} <= set(rejected)
    indices = np.searchsorted(ts, [below, 50, above])
    assert expected[indices] == pytest.approx([100.390, 100.239, 100.239], abs=0.001)


def test_zero_strain_still_has_an_absolute_limit(gate):
    ts = np.array([293.0])
    zero = np.array([0.0])
    good = gate._errors("eps_th", ts, np.array([1e-16]), zero, "strain")
    assert good["relative"] is None and good["near_zero_count"] == 1
    assert good["absolute"]["error"] == good["max_abs_near_zero"] == 1e-16
    for bad in [2e-15, math.inf, math.nan]:
        with pytest.raises(gate.GateError, match="strain"):
            gate._errors("eps_th", ts, np.array([bad]), zero, "strain")
    # The strain-specific floor must not hide errors in other small SI values.
    with pytest.raises(gate.GateError, match="expansion"):
        gate._errors(
            "alpha", ts, np.array([1e-10 + 1e-17]), np.array([1e-10]), "expansion"
        )


@pytest.mark.parametrize("mode", ["scalar", "vector", "unsupported"])
def test_detects_canonical_only_regression(gate, monkeypatch, capsys, mode):
    evaluate = gate.osl.evaluate
    monkeypatch.setattr(gate, "POINTS", 13)

    def broken(identifier, key, t, **kwargs):
        target = identifier == "al-6061-t6" and key == "k"
        if target and mode == "unsupported" and np.ndim(t) == 0 and t == 1:
            return evaluate(identifier, key, 4, **kwargs)
        result = evaluate(identifier, key, t, **kwargs)
        if target and mode == ("scalar" if np.ndim(t) == 0 else "vector"):
            return replace(result, value=result.value * 2)
        return result

    monkeypatch.setattr(gate.osl, "evaluate", broken)
    assert gate.main(["--json"]) == 1
    streams = capsys.readouterr()
    assert not streams.out and "al-6061-t6.k" in streams.err
    if mode == "unsupported":
        assert "outside-domain input accepted" in streams.err
