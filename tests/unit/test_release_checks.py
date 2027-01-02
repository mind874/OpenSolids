"""Checks independent of the runtime's model and provider implementations."""

from __future__ import annotations

import base64
import csv
import hashlib
import importlib.util
import io
import json
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def release():
    return load_tool("release_check")


@pytest.fixture(scope="module")
def points():
    return load_tool("point_gate")


def test_record_authenticates_archive_members_and_sizes(release):
    info = "package.dist-info"
    name = "data/thermophysical.json"
    key = info + "/RECORD"
    raw = b'{"version": 1}'
    sig = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")
    record = f"{name},sha256={sig},{len(raw)}\n{key},,\n".encode()
    content = {key: record, name: raw}
    release.check_record(content, info)
    for wrong in (
        {**content, name: raw + b" "},
        {**content, name: raw.replace(b"1", b"2")},
        {**content, key: record.replace(b"sha256=", b"sha512=")},
        {**content, key: record.replace(b"RECORD,,", b"RECORD,,0")},
        {**content, key: record + record.splitlines()[0]},
        {**content, "extra": b""},
        {key: record},
    ):
        with pytest.raises(ValueError, match="RECORD"):
            release.check_record(wrong, info)


def test_required_runtime_files_and_no_local_database(release):
    names = release.expected_files()
    assert "opensolids/data-lock.json" in names
    assert names["opensolids/explorer.html"] == release.ROOT / "materials/explorer.html"
    assert all(p.is_file() for p in names.values())
    assert not any(
        key.endswith((".sqlite", ".db", ".zip", ".pdf", ".xlsx")) for key in names
    )
    assert len(
        [
            key
            for key in names
            if key.startswith("opensolids/observations/") and key.endswith(".json")
        ]
    ) == len(release.OBS_COUNTS)
    assert release.verify_runtime()["code_version"] == "0.9.0"


def test_do_not_release_with_stale_inventory(release, monkeypatch):
    receipt = release.osl.verify_installation()
    monkeypatch.setattr(release.osl, "verify_installation", lambda: receipt)
    receipt["observations"]["ambench"]["held"] -= 1
    with pytest.raises(ValueError, match="observation inventory"):
        release.verify_runtime()


def test_disputed_stock_has_an_explicit_negative_control(release, monkeypatch):
    rows = list(
        csv.DictReader(
            io.StringIO(
                (ROOT / "docs/decisions/c101_exclusions.csv").read_text(
                    encoding="utf-8"
                )
            )
        )
    )
    assert {(r["temp_K"], r["property"]) for r in rows} == {
        (str(t), prop)
        for t in (4, 20, 76, 195, 295)
        for prop in ("sigma_y", "sigma_uts", "elongation")
    }
    monkeypatch.setattr(release, "C101_EXCLUSIONS", "0" * 64)
    with pytest.raises(ValueError, match="C101 exclusion"):
        release.verify_exclusions()


def test_unreviewed_output_directory_fails_before_publication(release, tmp_path):
    (tmp_path / "extra.whl").write_bytes(b"")
    with pytest.raises(ValueError, match="exactly"):
        release.verify_archives(tmp_path)


def test_all_source_cells_and_negative_controls(points, capsys):
    assert points.main(["--json"]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["points"] == 460 and receipt["curves"] == 109
    assert receipt["by_basis"] == {"measured": 174, "derived": 286}
    assert receipt["reported_uncertainties"] == 110
    assert receipt["strength_pairs"] == 50
    assert (
        receipt["thermal_products"] == 10
        and receipt["excluded_inconsistent_cells"] == 4
    )


@pytest.mark.parametrize("control", ["CONTROLS_SHA", "COPPER_SHA", "STEEL_SHA"])
def test_point_verifier_detects_stale_checkpoints(points, monkeypatch, control, capsys):
    monkeypatch.setattr(points, control, "changed")
    assert points.main([]) == 1
    io_stream = capsys.readouterr()
    assert not io_stream.out and "Changed source controls" in io_stream.err


@pytest.mark.parametrize(
    "field",
    [
        "route",
        "value",
        "condition_id",
        "temperature",
        "grade",
        "locator",
        "sha256",
        "uncertainty_kind",
    ],
)
def test_point_verifier_compares_condition_and_source(points, field):
    row = next(r for r in points.controls() if r["uncertainty"])
    row[field] = "0" if field in {"value", "temperature"} else "changed"
    with pytest.raises(ValueError, match=row["row_id"]):
        points.check_one(row)


def test_notices_include_all_pack_authors_and_sources(release):
    output = load_tool("notices").build()
    assert output == (ROOT / "NOTICE.md").read_bytes()
    text = output.decode()
    for s in release.osl.observations.bundled().sources.values():
        assert s.attribution["authors"] in text
        assert s.attribution["license_url"] in text
        assert s.attribution["changes"] in text


def test_observation_conversion_and_lookup_inventory():
    result = load_tool("observation_gate").check()
    assert result == {
        "status": "passed",
        "observations": 4566,
        "property_keys": 58,
        "unit_pairs": 24,
        "uncertainties": 596,
        "withheld_SI": 1,
        "temperature_labels": {"numeric": 3461, "RT": 950, "unknown": 155},
        "right_censored": {"cycle": 18, "reversal": 19},
    }


def test_observation_gate_detects_semantic_and_one_ulp_drift():
    from math import inf, nextafter

    gate = load_tool("observation_gate")
    db = gate.observations.bundled()
    row = next(
        r for r in db.find(method="dynamic_flexural") if r.uncertainty_SI is not None
    )
    disputed = db.get(condition_id="tm-fff-dsc", property="cp")
    for replacement in (
        {"value_SI": disputed.value},
        {"uncertainty_SI": disputed.uncertainty},
        {"holds": {}},
    ):
        with pytest.raises(ValueError):
            gate.check_one(replace(disputed, **replacement))
    reversal = db.find(life_unit="reversal", right_censored=True)[0]
    secant = db.find(property="alpha_mean")[0]
    imperial = db.find(flag="IT Btu assumed")[0]
    room = db.find(temperature="RT")[0]
    for altered, message in [
        (replace(row, unit_SI="GPa"), "unit"),
        (replace(row, value_SI=nextafter(row.value_SI, inf)), "value"),
        (
            replace(row, uncertainty_SI=nextafter(row.uncertainty_SI, inf)),
            "uncertainty",
        ),
        (replace(row, method="uniaxial_tensile"), "resonance method"),
        (replace(room, T_K=298.15), "temperature"),
        (replace(secant, reference_K=293.0), "expansion definition"),
        (replace(imperial, flags=()), "Btu convention"),
        (replace(reversal, life_unit="cycle"), "endpoint units"),
        (replace(reversal, event_observed=True), "censoring"),
    ]:
        with pytest.raises(ValueError, match=message):
            gate.check_one(altered)


def test_review_queue_is_disjoint_from_released_coverage():
    from collections import Counter

    queue = load_tool("priority_review")

    def key(r):
        return r["family"], r["route"], r["property"]

    needed = {
        key(r): r
        for r in queue.read_csv("priority_coverage.csv")
        if r["status"] in ("held_only", "missing")
    }
    entries = queue.read_csv("review_queue.csv")
    assert len(entries) == len(needed) == 67
    assert {key(r) for r in entries} == set(needed)
    assert Counter(r["next_check"] for r in entries) == {
        "review_source": 5,
        "review_basis": 8,
        "verify_temperature": 3,
        "resolve_hold": 10,
        "find_evidence": 41,
    }
    for row in entries:
        target = needed[key(row)]
        assert row["installed_status"] == target["status"]
        assert row["installed_holds"] == target["held"]
        assert int(row["unheld_numeric_SI"]) >= int(row["of_which_measured"])
        assert int(row["archive_rows"]) == sum(
            int(row[k])
            for k in (
                "archive_holds",
                "unheld_numeric_SI",
                "unheld_numeric_no_SI",
                "unheld_RT",
                "unheld_unknown",
            )
        )
        assert bool(row["archive_hold_ids"]) == bool(int(row["archive_holds"]))
        assert bool(row["archive_sources"]) == bool(int(row["archive_rows"]))
    assert sum(int(r["archive_rows"]) for r in entries) == 551
    assert sum(int(r["archive_holds"]) for r in entries) == 251
    assert sum(int(r["of_which_measured"]) for r in entries) == 265


def test_profile_controls_cover_all_sources_and_input_conversions(
    tmp_path, monkeypatch
):
    gate = load_tool("profile_gate")
    result = gate.check()
    assert result == {
        "status": "passed",
        "profiles": 27,
        "am_profiles": 18,
        "series_uses": 270,
        "distinct_input_rows": 867,
        "lookup_probes": 8278,
        "expected_refusals": 1578,
        "replayed_knots": 834,
        "standalone_source_ids": 39,
        "standalone_controls": 105,
        "standalone_values": 559,
        "checked_table_values_including_reuse": 1685,
        "linked_equations": 11,
        "handbook_fits": 8,
        "handbook_checks": 9562,
    }
    assert gate._temperature("1675", "degF") == 1185.9277777777777
    assert gate._temperature("68", "degF") == gate._temperature("20", "degC")
    assert gate._temperature("", "nominal") is None
    with pytest.raises(ValueError):
        gate._temperature("", "K")
    with pytest.raises(ValueError):
        gate._temperature("21", "room")
    changed = tmp_path / "changed.csv"
    changed.write_bytes(gate.CONTROLS.read_bytes().replace(b"391.146", b"390.146"))
    monkeypatch.setattr(gate, "CONTROLS", changed)
    with pytest.raises(ValueError, match="controls changed"):
        gate.check()


def test_profile_controls_reject_changed_units_source_and_condition(monkeypatch):
    gate = load_tool("profile_gate")
    rows = gate.controls()
    model = gate.historical.get("6061 AM").describe()
    s = next(
        a
        for a in model["series"]
        if a["source"]["identifier"] == "hu-6061-t6" and a["key"] == "E"
    )
    original = rows["hu-6061-t6", "E"]
    scale = gate.conversion(s)
    assert scale == 10**6
    gate.literature(s, original, scale)
    for change in (
        {"value_SI": "43.1e6"},
        {"material": "6061-T6511"},
        {"origin": "measured"},
        {"reference_K": "293.15"},
        {"scale": "nominal", "temperature": ""},
    ):
        with pytest.raises(ValueError):
            gate.literature(s, {**original, **change}, scale)
    with pytest.raises(ValueError, match="unit mismatch"):
        gate.conversion({**s, "output_unit": "GPa"})
    monkeypatch.setattr(gate, "conversion_factor", lambda *_: 1)
    with pytest.raises(ValueError, match="unit mismatch"):
        gate.conversion(s)


def test_profile_decision_checks_reject_changed_values_sources_and_support():
    from dataclasses import replace
    from types import SimpleNamespace

    gate = load_tool("profile_gate")
    model = gate.historical.get("6061 AM")
    recipe = {**model.describe(), "properties": ["k"]}

    def bad(tamper):
        return SimpleNamespace(name=model.name, estimate=tamper)

    with pytest.raises(ValueError, match="Unsupported estimate"):
        gate.decisions(bad(lambda k, t: model.estimate(k, 300)), recipe)

    def refuse(k, t):
        raise gate.osl.NoEstimateError("test")

    with pytest.raises(ValueError, match="Missing supported estimate"):
        gate.decisions(bad(refuse), recipe)

    for change in (
        {"value": 1.0},
        {"series_number": 99},
        {"proxy": ""},
        {"basis_K": (20.0,)},
        {"units": "Btu"},
    ):
        corrupt = bad(lambda k, t, c=change: replace(model.estimate(k, t), **c))
        with pytest.raises(ValueError, match="Unexpected source, basis or value"):
            gate.decisions(corrupt, recipe)


def test_handbook_checks_reject_conflicting_tables_and_unreviewed_editions(
    tmp_path, monkeypatch
):
    import opensolids as osl

    tool = load_tool("handbook_tables")
    for code in ("snp-718", "snp-84"):
        for dataset in osl.get("table:" + code).datasets:
            assert dataset.source_sha256 == tool.DIGEST
            assert "Rev. 3.1" in dataset.source_hash_basis
    gate = load_tool("profile_gate")
    bad = tmp_path / "other.pdf"
    bad.write_bytes(b"No PDF")
    with pytest.raises(ValueError, match="edition and SHA-256"):
        tool.check(bad)
    cp = next(s for s in tool._handbook.series("IN718") if s.key == "cp")
    monkeypatch.setattr(tool, "PAGES", {("IN718", "cp"): (87, 1, 3)})
    good = "1100 ( 1520.3 ) 0.657 "
    assert tool.compare(cp, good + "1150 ( 1610.3 ) 0.671") == 1
    for invalid in (
        "",
        good + good,
        good.replace(".657", ".658"),
        good.replace(".657", ".66"),
    ):
        with pytest.raises(ValueError):
            tool.compare(cp, invalid)
    with pytest.raises(ValueError, match="Outside reviewed"):
        gate.handbook_si(("snp-718", "cp"), 1150)
    series = next(
        s
        for s in gate.historical.get("718").describe()["series"]
        if s["method"] == "handbook" and s["key"] == "cp"
    )
    record = gate.controls()["snp-718", "cp"]
    with pytest.raises(ValueError, match="spot check"):
        gate.literature(series, {**record, "value_SI": "623"}, 1000)
    evaluate = gate._handbook.evaluate
    monkeypatch.setattr(gate._handbook, "evaluate", lambda s, t: evaluate(s, t) * 1.001)
    with pytest.raises(ValueError, match="Handbook calculation changed"):
        gate.handbook_checks()


def test_current_handbook_published_column_checks(monkeypatch):
    tool = load_tool("handbook_tables")
    controls = tool.current_controls()
    assert controls["checked_cells"] == 305 and len(controls["by_property"]) == 11
    assert controls["by_property"]["snp-718/k"] == 30
    baseline = tool._handbook.evaluate
    monkeypatch.setattr(tool._handbook, "evaluate", lambda s, t: baseline(s, t) * 1.001)
    with pytest.raises(ValueError, match="Handbook table check failed"):
        tool.current_controls()


def test_solver_benchmark_matches_the_documented_curves(release):
    """Check identities and correctness across hosts without prescribing wall times."""
    tool = load_tool("benchmark_conditions")
    fresh = tool.benchmark(count=4097, repeat=1, scalar=32)
    doc = (ROOT / "docs/solver.md").read_text(encoding="utf-8")
    name = f"decisions/benchmark-{release.osl.__version__}.json"
    assert f"]({name})" in doc
    saved = json.loads((ROOT / "docs" / name).read_text(encoding="utf-8"))
    assert saved["opensolids"] == fresh["opensolids"] == release.osl.__version__
    assert (saved["repeats"], saved["scalar_calls_per_run"]) == (5, 10_000)
    for old, current in zip(saved["rows"], fresh["rows"], strict=True):
        for field in ("id", "key", "temperature_range_K", "method", "dataset_hashes"):
            assert old[field] == current[field], (old["id"], field)
        assert old["vector_cells"] == 1_000_000
        for row in (old, current):
            assert row["array_bytes_each"] == row["vector_cells"] * 8
            assert row["max_sample_relative_difference"] <= 5e-12
        timings = (
            old["direct_scalar_us"],
            old["prepared_scalar_us"],
            old["prepared_repeated_us"],
            old["prepared_vector_ms"],
        )
        assert all(0 < t < float("inf") for t in timings)
        assert "| " + " | ".join(f"{v:.2f}" for v in timings) + " |" in doc
