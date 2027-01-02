import json
import os
import subprocess
import sys

import pytest

from opensolids.cli.main import main


def run(capsys, *args):
    assert main(list(args)) == 0
    io = capsys.readouterr()
    assert not io.err
    return json.loads(io.out)


def test_discovery_and_description(capsys):
    results = run(
        capsys,
        "search",
        "CuCrZr",
        "--route",
        "LPBF",
        "--temperature",
        "25",
        "--temperature",
        "100",
        "--temperature-unit",
        "degC",
        "--property",
        "k",
    )
    assert [r["id"] for r in results] == ["cucrzr-lpbf-bhandari"]
    assert results[0]["property_coverage"] == ["k"]
    details = run(capsys, "describe", "gc-cortis-ht-c")
    assert details["properties"]["k"]["temperatures_K"] == list(range(40, 201, 20))
    assert details["sources"][0]["metadata"]["doi"] == "10.3390/met15060604"
    assert run(capsys, "verify")["materials"] == 81


def test_evaluation_trace_and_refusals(capsys):
    response = run(
        capsys,
        "evaluate",
        "cucrzr-lpbf-dat-zheng",
        "k",
        "25",
        "--temperature-unit",
        "degC",
        "--purpose",
        "reference",
    )
    assert response["temperature_K"] == 298.15
    assert response["value"] == 326.53
    assert response["provenance"]["temperature_input_magnitude"] == 25
    assert (
        run(capsys, "point", response["row_ids"][0], "--purpose", "reference")["value"]
        == 326.53
    )
    response = run(
        capsys,
        "evaluate",
        "ss316",
        "E",
        "77",
        "500",
        "--purpose",
        "reference",
        "--policy",
        "clamp",
        "--units",
        "GPa",
    )
    assert response["clamped"] == [False, True] and response["units"] == "GPa"
    for name, T, kind in [
        ("grcop-42-lpbf-ht-k", "77", "ValueError"),
        ("ss316", "NaN", "ValueError"),
        ("316L AM", "77", "AmbiguousMaterialError"),
        ("T6511", "77", "AmbiguousMaterialError"),
        ("al6061-t6511", "77", "MaterialUnavailableError"),
        ("ntrs:20210010991:cucrzr", "300", "WithdrawnError"),
    ]:
        assert main(["evaluate", name, "k", T, "--purpose", "reference"]) == 2
        io = capsys.readouterr()
        error = json.loads(io.err)
        assert not io.out and error["error"] == kind
        if name == "316L AM":
            assert error["candidates"] == [
                "ss316l-ded-bhandari",
                "ss316l-lpbf-fresh-eichler",
                "ss316l-lpbf-horizontal-eichler",
                "ss316l-lpbf-upright-eichler",
            ]


def test_observations(capsys):
    row = run(capsys, "observations", "--get", "bab966693dc6049f26be27b1")
    assert row["value"] == 142 and row["unit"] == "GPa"
    held = run(
        capsys, "observations", "--experimental", "--source-id", "lc-lehmhus", "--held"
    )
    assert len(held) == 1 and held[0]["holds"]
    bars = run(
        capsys,
        "observations",
        "--bundled",
        "--discover",
        "--material",
        "SS316L",
        "--property",
        "E",
        "--temperature",
        "1073.15",
        "--route",
        "LPBF",
        "--unheld",
    )
    assert bars and all(hit["held_count"] == 0 for hit in bars)
    hv = run(capsys, "observations", "--reports", "--material", "C110")
    assert len(hv) == 3
    assert main(["observations", "--database", "missing.sqlite", "--discover"]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "IntegrityError"


def test_observations_default_includes_every_installed_pack(capsys):
    rows = run(capsys, "observations", "--discover")
    assert {r["pack_id"] for r in rows} == {
        "ambench",
        "bam-pilot",
        "experimental",
        "reports",
        "thermal",
        "steel",
        "service",
        "supplement",
        "creep",
        "expansion",
        "cucrzr",
        "bending",
        "compression",
        "cryogenic",
        "tensile",
        "reversals",
        "thermomechanical",
        "low-temperature",
        "elevated-aluminum",
        "surface-tests",
        "copper-fatigue",
        "nasa-rods",
        "dlr-tension",
        "cold-fatigue",
        "nasa-nickel",
    }
    (result,) = run(
        capsys,
        "observations",
        "--material",
        "SS316",
        "--property",
        "k",
        "--temperature",
        "33",
        "--temperature-unit",
        "degF",
        "--specimen-id",
        "3A",
    )
    assert result["pack_id"] == "steel" and result["original"]["temperature"] == "33"
    assert run(capsys, "observations", "--pilot", "--material", "SS316") == []
    (event,) = run(
        capsys,
        "observations",
        "--event-observed",
        "--life-unit",
        "cycle",
        "--specimen-id",
        "004A11f",
    )
    assert event["specimen_id"] == "004A11f" and event["held"] is True
    runouts = run(capsys, "observations", "--right-censored")
    assert [r["source_id"] for r in runouts if r["pack_id"] == "copper-fatigue"] == [
        "singh05"
    ]
    assert len(runouts) == 37 and all(r["event_observed"] is False for r in runouts)
    assert (
        sum(r["life_unit"] == "cycle" and r["pack_id"] == "bending" for r in runouts)
        == 16
    )
    assert (
        sum(
            r["life_unit"] == "reversal" and r["pack_id"] == "reversals"
            for r in runouts
        )
        == 19
    )
    for pack, count in [
        ("bending", 54),
        ("compression", 57),
        ("reversals", 72),
        ("cryogenic", 64),
        ("tensile", 92),
        ("creep", 36),
        ("cucrzr", 75),
        ("expansion", 192),
        ("thermomechanical", 184),
        ("low-temperature", 568),
        ("elevated-aluminum", 508),
        ("surface-tests", 58),
        ("copper-fatigue", 117),
        ("nasa-rods", 252),
        ("dlr-tension", 413),
        ("cold-fatigue", 25),
        ("nasa-nickel", 32),
    ]:
        results = run(capsys, "observations", "--" + pack)
        assert len(results) == count and {r["pack_id"] for r in results} == {pack}
    assert not run(capsys, "observations", "--reference-temperature", "250")
    assert main(["observations", "--temperature", "RT", "--temperature-unit", "K"]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "ValueError"


def test_cli_explicit_inputs():
    with pytest.raises(SystemExit) as error:
        main(["evaluate", "ss316", "k", "77"])
    assert error.value.code == 2
    for command in (
        ["import", "mil-hdbk-5"],
        ["sync", "ntrs", "--since", "2025-01-01"],
        ["sync", "nist-cryo"],
    ):
        with pytest.raises(SystemExit):
            main(command)


@pytest.mark.parametrize(
    "command",
    [
        "search CuCrZr --route wrought --route=LPBF",
        "search --grade A --grade B",
        "coverage IN718 --temperature 300 --temperature 301",
        "observations --material SS316 --material SS316L",
        "observations --temperature-unit K --temperature-unit degF",
        "evaluate ss316 k 77 --purpose reference --policy raise --policy clamp",
        "sync ntrs --output first --output second --since 2025-01-01",
        "search CuCrZr --rou LPBF",
    ],
)
def test_no_implicit_overwrite_or_abbreviation(command, capsys):
    with pytest.raises(SystemExit) as exc:
        main(command.split())
    io = capsys.readouterr()
    assert exc.value.code == 2 and not io.out
    assert "only once" in io.err or "unrecognized arguments" in io.err


@pytest.mark.parametrize(
    "command",
    [
        "search CuCrZr --property k --temperature-unit degF",
        "search CuCrZr --temperature 25.0000000000000001 --temperature-unit degC",
        "coverage CuCrZr --temperature 298.15000000000001",
        "observations --temperature 1073.15000000000001",
        "observations --reference-temperature 293.00000000000000001",
        "evaluate ss316 k 300.000000000000001 --purpose reference",
        "evaluate ss316 k 3.0e1000 --purpose reference",
        "evaluate ss316 eps_th 77 --reference 1e-9999 --purpose reference",
        "evaluate cucrzr-lpbf-dat-zheng k 77.000000000000001 --temperature-unit degF --purpose reference",
    ],
)
def test_invalid_or_rounded_reading_cannot_select_result(command, capsys):
    assert main(command.split()) == 2
    io = capsys.readouterr()
    assert not io.out
    assert json.loads(io.err)["error"] == "ValueError"


def test_preserve_supported_decimal_spellings_and_repeatable_filters(capsys):
    temperatures = ["2.981500e2", "298.1500", "298.15"]
    result = run(
        capsys,
        "evaluate",
        "cucrzr-lpbf-dat-zheng",
        "k",
        *temperatures,
        "--purpose",
        "reference",
    )
    assert result["value"] == [326.53] * 3
    matches = run(
        capsys,
        "search",
        "SS316",
        "--temperature",
        "77",
        "--property",
        "k",
        "--property",
        "E",
    )
    assert [hit["id"] for hit in matches] == ["ss316"]


def test_redirected_cli_preserves_scientific_symbols_and_error_details():
    # Mirror pytest's selection of installed vs source modules in both child processes.
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(sys.path),
        "PYTHONIOENCODING": "cp1252",
    }
    python = [sys.executable, "-B", "-m", "opensolids"]
    ok = subprocess.run(
        [*python, "observations", "--expansion", "--get", "0108710c79a530a7d52a2bd2"],
        capture_output=True,
        env=env,
        check=True,
    )
    assert ok.stderr == b""
    assert json.loads(ok.stdout)["history"]["definition"] == "(ΔL/L0)/(T - 20 °C)"
    missing = subprocess.run(
        [*python, "describe", "Δø"],
        capture_output=True,
        env=env,
        check=False,
    )
    assert missing.returncode == 2 and missing.stdout == b""
    assert "Δø" in json.loads(missing.stderr)["message"]


def test_signed_scientific_notation_is_a_temperature(capsys):
    command = ("evaluate", "ss316", "k")
    options = ("--temperature-unit", "degC", "--purpose", "reference")
    result = run(capsys, *command, "-8e1", "-8.0E+01", "-.8E2", *options)
    assert result["temperature_K"] == [193.15] * 3
    cover = run(
        capsys,
        "coverage",
        "SS316",
        "--temperature",
        "-8.e1",
        "--temperature-unit",
        "degC",
    )
    assert (
        cover["temperature_input_magnitude"] == -80 and cover["temperature_K"] == 193.15
    )


def test_explore_offline_cli(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(
        "webbrowser.open", lambda url, new: not calls.append((url, new))
    )
    result = run(capsys, "explore", "--url-only", "Inconel 718 AM")
    assert result["url"].startswith("file:") and result["url"].endswith(
        "#AM?alloy=IN718"
    )
    assert not calls
    url = run(capsys, "explore", "Haynes 230", "--url-only")["url"]
    assert url.endswith("#all?alloy=Haynes+230")
    assert not calls
    result = run(capsys, "explore", "RAM 2")
    assert result["url"].endswith("#AM?alloy=A6061-RAM2")
    assert calls == [(result["url"], 2)]
    assert main(["explore", "T6511"]) == 2
    assert "AmbiguousMaterialError" in capsys.readouterr().err
    assert len(calls) == 1


def test_get_source_constraint(capsys):
    args = ["get", "718 AM", "--property", "k", "--temperature", "500"]
    assert main(args) == 2
    error = json.loads(capsys.readouterr().err)
    assert error["error"] == "AmbiguousMaterialError"
    assert "ref:in718-lpbf-bhandari" in error["candidates"]
    chosen = run(capsys, *args, "--source", "curated-public-src:bhandari")
    assert chosen["source"]["route"] == "LPBF" and not chosen["proxy"]
    assert chosen["condition_id"] == "ref:in718-lpbf-bhandari"
    book = run(
        capsys,
        "get",
        "718",
        "--source",
        "snp-718",
        "--temperature",
        "500",
        "--property",
        "k",
    )
    assert (
        book["method"] == "handbook"
        and not book["proxy"]
        and book["condition_id"] == "table:snp-718"
    )
    for command in (
        [*args, "--source", "nonexistent"],
        [*args, "--source", "snp-718"],
        ["get", "ref:in718-lpbf-as-deposited", "--source", "snp-718", "--describe"],
    ):
        assert main(command) == 2
        error = capsys.readouterr()
        assert (
            not error.out
            and json.loads(error.err)["error"] == "MaterialUnavailableError"
        )


def test_sweep_preserves_requests_and_json_gaps(capsys):
    args = ["sweep", "ref:grcop-42-lpbf-ht-k", "k", "200", "250", "400", "200"]
    assert main(args) == 2
    err = capsys.readouterr()
    assert not err.out and json.loads(err.err)["error"] == "NoEstimateError"
    reply = run(capsys, *args, "--missing", "none")
    assert (
        reply["temperatures"] == [200, 250, 400, 200]
        and reply["temperature_unit"] == "K"
    )
    cold, gap, hot, repeat = reply["results"]
    assert cold == repeat and gap is None
    assert hot is None and cold["condition_id"] == "ref:grcop-42-lpbf-ht-k"
    source = cold["source"]["identifier"]
    pinned = run(capsys, *args, "--missing", "none", "--source", source)
    assert pinned["source"] == source
    assert pinned["results"] == [cold, None, None, cold]
    converted = run(
        capsys,
        "sweep",
        "ref:in718-lpbf-as-deposited",
        "cp",
        "200",
        "--units",
        "J/(g*K)",
        "--temperature-unit",
        "degC",
    )
    assert (
        converted["temperatures"] == [200] and converted["temperature_unit"] == "degC"
    )
    (reading,) = converted["results"]
    assert reading["temperature_K"] == 473.15
    assert reading["value"] == pytest.approx(0.489665)


def test_sweep_conventional_and_strict_input_contract(capsys):
    assert run(capsys, "profiles", "--process", "conventional") == run(
        capsys, "profiles", "--process", "stock"
    )
    result = run(
        capsys,
        "sweep",
        "6061",
        "k",
        "298.15",
        "--process",
        "extruded",
        "--temper",
        "T6",
    )
    assert result["condition_id"] == "study:hydro19-6061-t6"
    for query in (
        ["sweep", "ref:al-6061-t6", "k", "RT"],
        ["sweep", "ref:al-6061-t6", "k", "nan"],
        ["sweep", "ref:al-6061-t6", "k", "300.00000000000001"],
        ["sweep", "ref:al-6061-t6", "k", "5000", "--units", "Pa", "--missing", "none"],
    ):
        assert main(query) == 2
        assert json.loads(capsys.readouterr().err)["error"]
    with pytest.raises(SystemExit):
        main(["sweep", "718", "k", "300", "--missing", "raise", "--missing", "none"])


def test_discover_by_analysis_or_multiple_property_keys(capsys):
    options = ["conditions", "IN718", "--process", "AM", "--range", "400", "700"]
    rows = run(capsys, *options, "--analysis", "transient_thermal")
    assert [r["id"] for r in rows] == ["ref:in718-lpbf-as-deposited"]
    assert (
        run(
            capsys, *options, "--property", "k", "--property", "rho", "--property", "cp"
        )
        == rows
    )
    assert (
        run(capsys, *options, "--analysis", "transient_thermal", "--property", "E")
        == []
    )
