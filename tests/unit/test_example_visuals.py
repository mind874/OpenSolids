"""Ensure the documentation accounts for each record without requiring Matplotlib."""

from __future__ import annotations

import csv
import json
import math
import runpy
from collections import Counter
from pathlib import Path

import pytest

import opensolids as osl

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs/assets/data"
pytestmark = pytest.mark.skipif(
    not (ROOT / "examples/07_generate_all_visuals.py").exists(),
    reason="Visual examples are distributed with the repository",
)


def read_table(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


@pytest.fixture(scope="module")
def bundled():
    return osl.observations.bundled()


def test_coverage_separates_reference_and_observation_ids(bundled):
    references = {h.id: h for h in osl.search(include_unavailable=True)}
    groups = {(g.pack_id, g.source_id, g.condition_id): g for g in bundled.discover()}
    for row in read_table("focus_materials_coverage"):
        if row["catalog"] == "reference":
            hit = references.pop(row["id"])
            assert row["revision"] == (hit.data_revision or "")
            assert row["route"] == (hit.route or "")
            assert row["grade"] == (hit.grade or "")
            assert row["unavailable_reason"] == (hit.unavailable_reason or "")
            assert row["all_properties"] == "|".join(hit.property_coverage)
        else:
            key = row["catalog"], row["source_id"], row["id"]
            group = groups.pop(key)
            assert row["revision"] == group.revision
            assert row["route"] == group.condition.route
            assert row["grade"] == group.condition.grade
            assert json.loads(row["hold_reasons"] or "{}") == {
                rule: reason
                for uid in group.row_ids
                for rule, reason in bundled.get(uid).holds.items()
            }
            assert row["all_properties"] == "|".join(group.properties)
            assert int(row["observation_count"]) == len(group.row_ids)
            assert int(row["held_count"]) == group.held_count
    assert not references and not groups


def test_methods_plot_counts_each_row_once(bundled):
    remaining = {r.row_id for r in bundled.find()}
    for row in read_table("observation_methods"):
        records = bundled.find(
            pack_id=row["catalog"],
            source_id=row["source_id"],
            method=row["method"],
            material=row["family"],
            route=row["route"],
        )
        keys = row["properties"].split("|")
        group = [r for r in records if r.property in keys]
        assert len(group) == int(row["total"]) > 0
        assert len({r.condition_id for r in group}) == int(row["conditions"])
        assert sorted({r.property for r in group}) == keys
        counts = Counter("held" if r.held else r.temperature_kind for r in group)
        for status in ("held", "unknown", "RT", "numeric"):
            assert int(row[status]) == counts[status]
        holds = {rule: why for r in group for rule, why in r.holds.items()}
        assert row["hold_ids"] == "|".join(sorted(holds))
        assert json.loads(row["hold_reasons"] or "{}") == holds
        for result in group:
            assert row["revision"] == result.revision
            assert row["citation"] == result.source.url
            remaining.remove(result.row_id)
    assert not remaining


def test_focus_cells_keep_gaps_and_holds(bundled):
    cells = read_table("focus_material_plot_status")
    assert read_table("focus_materials_missing_data") == [
        c for c in cells if c["status"] == "missing"
    ]
    assert {r.pack_id for r in bundled.find()} <= {c["catalog"] for c in cells}
    references = {h.id: h for h in osl.search(include_unavailable=True)}
    for cell in cells:
        key = cell["property"]
        if cell["catalog"] == "reference":
            hit = references[cell["id"]]
            assert cell["revision"] == (hit.data_revision or "")
            assert (cell["status"] == "missing") == (key not in hit.property_coverage)
            if cell["row_ids"]:
                curve = osl.material(hit.id).curve(key)
                assert (
                    tuple(map(float, cell["exact_K"].split("|"))) == curve.temperatures
                )
                assert cell["row_ids"] == "|".join(
                    r["row_id"] for r in curve.metadata["evidence"]
                )
            continue
        records = bundled.find(
            pack_id=cell["catalog"], condition_id=cell["id"], property=key
        )
        assert cell["revision"] == next(
            g.revision
            for g in bundled.discover(condition_id=cell["id"], pack_id=cell["catalog"])
        )
        assert (cell["status"] == "missing") == (not records)
        holds = {rule: why for r in records for rule, why in r.holds.items()}
        assert cell["hold_ids"] == "|".join(sorted(holds))
        assert cell["flags"] == "|".join(
            sorted({flag for r in records for flag in r.flags})
        )
        if records:
            assert cell["reason"] == " | ".join(sorted(set(holds.values())))
            assert cell["method"] == "|".join(sorted({r.method for r in records}))
            assert cell["exact_K"] == "|".join(
                map(
                    str,
                    sorted(
                        {r.T_K for r in records if r.T_K is not None and not r.held}
                    ),
                )
            )
        assert cell["row_ids"] == "|".join(r.row_id for r in records if not r.held)
        assert cell["held_row_ids"] == "|".join(r.row_id for r in records if r.held)
        assert len(records) == int(cell["count"] or 0) + int(cell["held_count"] or 0)


@pytest.mark.parametrize(
    "table",
    [
        "al6061_naca_sigma_y",
        "al6061_nist_k",
        "k_comparison_regen",
        "sigma_y_comparison_regen",
        "diffusivity_comparison_selected",
    ],
)
def test_figure_values_keep_their_evidence_and_units(table):
    for row in read_table(table):
        result = osl.evaluate(
            row["material_id"],
            row["property"],
            float(row["T_K"]),
            units=row["unit"],
            purpose="reference",
        )
        assert not result.clamped and not result.extrapolated
        assert result.sources[0].source_id == row["source_id"]
        assert math.isclose(float(row["value"]), result.value, rel_tol=1e-11)
        assert row["row_id"] == "".join(result.row_ids)
        if result.uncertainty:
            assert row["uncertainty_kind"] == result.uncertainty[0]["kind"]
            assert math.isclose(
                float(row["uncertainty"]), result.uncertainty[0]["value"], rel_tol=1e-11
            )
        else:
            assert not row["uncertainty"]


def test_policy_csv_records_only_accepted_evaluations():
    for row in read_table("policy_cucrzr_k"):
        args = row["material_id"], "k", float(row["requested_T_K"])
        if row["error"]:
            assert not row["evaluated_T_K"] and not row["k_W_per_m_K"]
            with pytest.raises(ValueError):
                osl.evaluate(*args, policy=row["policy"], purpose="reference")
        else:
            result = osl.evaluate(*args, policy=row["policy"], purpose="reference")
            assert result.evaluated_temperature_K == float(row["evaluated_T_K"])
            assert math.isclose(float(row["k_W_per_m_K"]), result.value, rel_tol=1e-11)


def test_source_audit_prints_all_experiments_and_current_holds(bundled, capsys):
    runpy.run_path(
        str(ROOT / "examples/13_audit_focus_material_sources.py"), run_name="__main__"
    )
    audit = capsys.readouterr().out
    assert bundled.revision in audit
    for candidate in bundled.discover():
        assert (
            f"{candidate.pack_id} {candidate.source_id} {candidate.condition_id} "
            in audit
        )
    for row in bundled.find(held=True):
        for rule, reason in row.holds.items():
            assert f"Hold {rule} {reason}" in audit


def test_coverage_protects_service_and_supplement_distinctions():
    cells = {
        (r["id"], r["property"]): r for r in read_table("focus_material_plot_status")
    }
    assert cells["c110-am", "sigma_uts"]["status"] == "missing"
    assert cells["sup-c110-centre", "sigma_uts"]["status"] == "unknown"
    assert "feed wire grade only" in cells["sup-c110-centre", "sigma_uts"]["flags"]
    top = cells["sup-c110-top", "sigma_uts"]
    assert top["status"] == "held" and top["hold_ids"] == "sup-cu-direction"
    assert cells["sup-6061-unnotched", "E"]["status"] == "missing"
    assert (
        cells["sup-6061-unnotched", "apparent_tensile_modulus"]["status"] == "unknown"
    )
    assert cells["ht-lpbf-tension", "sigma_y"]["count"] == "4"
    assert cells["ht-lpbf-creep", "creep_rupture_time"]["count"] == "6"
    rate = cells["ht-hr-creep", "minimum_creep_rate"]
    assert rate["count"] == "5" and rate["held_count"] == "1"
    assert rate["hold_ids"] == "avila-rate-gap"


def test_temperature_sweep_keeps_one_source_and_marks_interpolation(capsys):
    runpy.run_path(str(ROOT / "examples/15_temperature_sweep.py"), run_name="__main__")
    rows = list(csv.DictReader(capsys.readouterr().out.splitlines()))
    assert [float(row["T_K"]) for row in rows] == [473.15, 500, 673.15, 873.15]
    assert [row["k_method"] for row in rows] == ["point", "linear", "point", "point"]
    wall = osl.get("Inconel 718 as-deposited")
    for row in rows:
        assert row["version"] == osl.__version__
        for field, key in (("k_W_mK", "k"), ("cp_J_kgK", "cp"), ("rho_kg_m3", "rho")):
            trace = wall.estimate(key, float(row["T_K"]))
            assert float(row[field]) == pytest.approx(trace.value)
            assert (
                row["source"]
                == trace.source.url
                == "https://doi.org/10.3390/app15031372"
            )
            assert not trace.proxy
