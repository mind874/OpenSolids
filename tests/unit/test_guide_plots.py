"""Audit the reader-facing charts via row IDs and public lookups, independent of the renderer."""

from __future__ import annotations

import csv
import json
import math
import runpy
from collections import Counter
from itertools import pairwise
from pathlib import Path
from xml.etree import ElementTree

import pytest

import opensolids as osl

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "docs/assets"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def table(name):
    rows = read(ASSETS / f"tables/{name}.csv")
    assert {r["version"] for r in rows} == {osl.__version__}
    return rows


def point(uid):
    return osl.point(uid, purpose="reference")


def test_figures_have_captions_and_no_network_dependencies():
    gallery = (ROOT / "examples/plots.md").read_text(encoding="utf-8")
    assets = list((ASSETS / "plots").glob("*.svg"))
    titles = set()
    for path in assets:
        assert f"(../docs/assets/plots/{path.name})" in gallery
        svg = ElementTree.fromstring(path.read_bytes())
        assert svg.get("role") == "img" and svg.get("aria-labelledby") == "title desc"
        title = svg.findtext("{*}title")
        assert title and title not in titles and svg.findtext("{*}desc")
        titles.add(title)
        for node in svg.iter():
            assert node.tag.rsplit("}", 1)[-1] in {
                "svg",
                "title",
                "desc",
                "g",
                "text",
                "line",
                "polygon",
                "polyline",
                "circle",
                "rect",
                "path",
            }
            for attr, value in node.items():
                assert not attr.startswith("on") and not attr.endswith("href")
                assert "url(" not in value.lower()
    assert len(titles) == 26


def test_grcop_points_from_two_disjoint_studies():
    rows = table("grcop-42-gap")
    assert [r["condition_id"] for r in rows] == ["ref:grcop-42-lpbf-ht-k"] * 9 + [
        "ref:grcop-42-1-lpbf-bhandari"
    ] * 8
    assert (float(rows[8]["T_K"]), float(rows[9]["T_K"])) == (200, 298.15)
    for row in rows:
        record = point(row["row_ids"])
        assert record.material_id == row["condition_id"][4:]
        assert record.temperature_K == float(row["T_K"])
        assert record.units == "W/(m*K)"
        assert record.value == pytest.approx(float(row["k_W_mK"]), rel=1e-14)
        trace = osl.get(row["condition_id"]).estimate("k", record.temperature_K)
        assert trace.row_ids == (row["row_ids"],)
        assert trace.method == row["method"] == "point"
        assert trace.source.url == row["source"]
    svg = ElementTree.fromstring((ASSETS / "plots/grcop-42-gap.svg").read_bytes())
    cold, hot = svg.findall(".//{*}polyline")
    left, right = [line.get("points").split() for line in (cold, hot)]
    assert (len(left), len(right)) == (9, 8)
    assert float(left[-1].split(",")[0]) < float(right[0].split(",")[0])


def test_am_snapshot_has_one_id_per_row_and_no_proxies():
    rows = table("am-500k")
    profiles = {
        "obs:lc-akwaboa-4",
        "obs:lc-akwaboa-5",
        "obs:tm-lpbf-42-6",
        "ref:cucrzr-lpbf-bhandari",
        "ref:in718-lpbf-as-deposited",
        "ref:grcop-42-1-lpbf-bhandari",
        "ref:grcop-84-1-lpbf-bhandari",
        "ref:in625-ded-bhandari",
        "ref:ss316l-ded-bhandari",
    }
    assert profiles <= set(osl.profiles(process="AM"))
    keys = {"k", "cp", "rho", "diffusivity", "E"}
    assert {(r["profile"], r["property"]) for r in rows} == {
        (n, key) for n in profiles for key in keys
    }
    assert Counter(r["status"] for r in rows) == {"gap": 30, "AM": 15}
    for row in rows:
        metal = osl.get(row["profile"])
        assert row["T_K"] == "500" and row["profile_revision"] == metal.revision
        key = row["property"]
        if row["status"] == "gap":
            assert not any(
                row[k]
                for k in ("value", "method", "source_id", "row_ids", "proxy_reason")
            )
            assert key not in metal.available_properties(500)
            continue
        e = metal.estimate(key, 500, units=row["unit"])
        assert float(row["value"]) == pytest.approx(e.value, rel=5e-14)
        assert row["source_id"] == e.source.identifier
        assert row["row_ids"] == "|".join(e.row_ids)
        assert row["method"] == e.method
        assert row["input_basis"] == "|".join(e.input_basis)
        assert row["proxy_reason"] == e.proxy
        assert not e.proxy and row["status"] == "AM"


def test_strength_is_the_reported_standard_deviation_in_mpa():
    rows = table("alsi10mg-yield")
    assert len(rows) == 9
    assert {(r["T_C"], r["polar_deg"]) for r in rows} == {
        (t, angle) for t in ("125", "250", "450") for angle in ("0", "45", "90")
    }
    for row in rows:
        r = point(row["row_id"])
        assert r.material_id == f"alsi10mg-lpbf-sr-{row['polar_deg']}deg"
        assert r.property_key == "sigma_y" and r.units == "Pa"
        assert r.temperature_K == float(row["T_C"]) + 273.15
        (spread,) = r.uncertainty
        assert spread["kind"] == "standard deviation" and spread["units"] == "Pa"
        assert r.value / 1e6 == pytest.approx(float(row["yield_MPa"]), abs=1e-12)
        assert spread["value"] / 1e6 == pytest.approx(float(row["sd_MPa"]), abs=1e-12)


def test_in625_differences_match_reported_route_at_each_setpoint():
    rows = table("in625-routes")
    assert len({r["T_K"] for r in rows}) == len(rows) == 11
    for row in rows:
        for key, route in [
            ("wrought", "wrought"),
            ("LPBF", "lpbf"),
            ("powder_DED", "ded"),
        ]:
            r = point(row[key + "_row"])
            assert r.material_id == f"in625-{route}-bhandari"
            assert r.temperature_K == float(row["T_K"])
            assert r.units == "W/(m*K)" and r.value == float(row[key + "_W_mK"])
            if key != "wrought":
                delta = r.value - float(row["wrought_W_mK"])
                assert delta == pytest.approx(
                    float(row[key + "_minus_wrought_W_mK"]), abs=1e-12
                )


def test_expansion_uses_separate_blocks_at_the_original_endpoints(capsys):
    rows = table("grcop-expansion")
    assert len(rows) == 32
    db = osl.observations.bundled()
    for row in rows:
        results = [db.get(uid) for uid in row["row_ids"].split("|")]
        assert len(results) == 1
        assert row["profile"] in ("obs:sx-42-1", "obs:sx-84-1")
        assert results[0].condition_id == row["profile"][4:]
        assert all(r.property == "alpha_mean" and not r.held for r in results)
        assert all(
            r.source_id == "sx-chen" and r.reference_K == 293.15 for r in results
        )
        assert {r.T_K for r in results} == {float(row["T_K"])}
        mean = math.fsum(r.value_SI for r in results) / len(results)
        change = 100 * mean * (float(row["T_C"]) - 20)
        assert float(row["extension_mm"]) == pytest.approx(change, rel=1e-14)
    runpy.run_path(str(ROOT / "examples/17_free_expansion.py"), run_name="__main__")
    assert capsys.readouterr().out == (ASSETS / "tables/grcop-expansion.csv").read_text(
        encoding="utf-8"
    )


def test_series_index_preserves_discrete_and_nominal_support():
    records = read(ROOT / "materials/profile_sources.csv")
    index = {(r["profile"], int(r["series_number"])): r for r in records}
    assert (
        len(index)
        == len(records)
        == sum(len(osl.get(c.id).datasets) for c in osl.conditions())
    )
    profiles = {c.id for c in osl.conditions() if c.properties or c.nominal_properties}
    assert {p for p, _ in index} == profiles
    for name in profiles:
        data = osl.get(name).describe()
        for i, series in enumerate(data["series"], 1):
            row = index[name, i]
            assert row["profile_revision"] == data["revision"]
            assert row["source"] == series["source"]["identifier"]
            assert row["source_route"] == series["source"]["route"]
            assert row["support"] == series["support"]
            assert not series["room"] and not row["proxy_reason"]
            assert row["numerical_hash"] == series["numerical_hash"]
            assert row["dataset_hash"] == series["dataset_hash"]
            assert row["license_notes"] == series["rights"]
            assert row["locator"] == series["source"]["locator"]
            if row["method"] in ("point", "nominal"):
                assert not row["lower_K"] and not row["upper_K"]
            ids = json.loads(row["row_ids_by_temperature"] or "[]")
            assert ids == [list(group) for group in series["row_ids"]]


@pytest.mark.parametrize(
    ("name", "count", "options"),
    [("grcop-diffusivity", 40, []), ("316l-diffusivity", 9, ["--steel"])],
)
def test_diffusivity_plots_match_individual_measurements_and_script(
    name, count, options, monkeypatch, capsys
):
    import sys
    from collections import defaultdict

    records = table(name)
    assert len(records) == len({r["row_id"] for r in records}) == count
    db = osl.observations.bundled()
    inputs = defaultdict(list)
    for r in records:
        reading = db.get(r["row_id"])
        assert not reading.held and reading.property == "diffusivity"
        assert reading.condition_id == r["condition_id"] and reading.unit == "mm^2/s"
        assert "https://doi.org/" + reading.source.doi == r["source"]
        assert r["input_mm2_s"] == reading.original["value"]
        assert r["basis"] == reading.basis and reading.T_K == float(r["T_K"])
        assert r["locator"] == reading.locator
        if options:
            assert (
                r["chart_allowance_mm2_s"] == ""
                and int(r["table_row"]) == reading.history["table_data_row"]
            )
        else:
            assert r["chart_allowance_mm2_s"] == "0.4" and not r["table_row"]
        inputs[r["profile"], reading.T_K].append(r)
    for (profile, T), group in inputs.items():
        trace = osl.get(profile).estimate("diffusivity", T, units="mm^2/s")
        assert set(trace.row_ids) == {r["row_id"] for r in group}
        assert {float(r["profile_value_mm2_s"]) for r in group} == {trace.value}
        assert trace.value == pytest.approx(
            math.fsum(float(r["input_mm2_s"]) for r in group) / len(group), rel=1e-14
        )
    script = str(ROOT / "examples/18_diffusivity_inputs.py")
    monkeypatch.setattr(sys, "argv", [script, *options])
    runpy.run_path(script, run_name="__main__")
    assert capsys.readouterr().out == (ASSETS / f"tables/{name}.csv").read_text(
        encoding="utf-8"
    )
    svg = ElementTree.fromstring((ASSETS / f"plots/{name}.svg").read_bytes())
    markers = svg.findall(".//{*}circle/{*}title") + svg.findall(".//{*}rect/{*}title")
    assert len([m for m in markers if "mm²/s" in m.text]) == count
    assert len(svg.findall(".//{*}polyline")) == (0 if options else 5)


@pytest.mark.parametrize(
    ("name", "option", "count"),
    [
        ("cucrzr-cryogenic", [], 135),
        ("in718-cryogenic", ["--nickel"], 309),
        ("tension-cryogenic", ["--tension"], 20),
    ],
)
def test_cold_exports_are_reproducible_and_plotted_without_unstated_joins(
    name, option, count, monkeypatch, capsys
):
    import sys

    records = table(name)
    assert len(records) == count
    script = str(ROOT / "examples/19_cryogenic_properties.py")
    monkeypatch.setattr(sys, "argv", [script, *option])
    runpy.run_path(script, run_name="__main__")
    assert capsys.readouterr().out == (ASSETS / f"tables/{name}.csv").read_text(
        encoding="utf-8"
    )
    svg = ElementTree.fromstring((ASSETS / f"plots/{name}.svg").read_bytes())
    lines = [line.get("points").split() for line in svg.findall(".//{*}polyline")]
    markers = [
        e.text
        for e in svg.findall(".//{*}circle/{*}title")
        + svg.findall(".//{*}rect/{*}title")
    ]
    db = osl.observations.low_temperature()
    if name == "tension-cryogenic":
        assert not lines and len([s for s in markers if " MPa" in s]) == 16
        assert len({r["row_id"] for r in records}) == count
        for r in records:
            test = db.get(r["row_id"])
            assert (
                test.T_K == float(r["T_K"])
                and test.original["temperature"] == r["temperature"]
            )
            assert test.original["temperature_unit"] == r["scale"]
            assert test.original["value"] == r["value"] and test.unit == r["unit"]
            assert (
                test.source_id == r["source"] and test.condition_id == r["condition_id"]
            )
            assert not test.held and test.property == r["property"]
            assert test.statistic == r["statistic"] and test.basis == r["basis"]
            others = db.find(
                condition_id=test.condition_id,
                temperature=test.T_K,
                property=test.property,
            )
            assert math.fsum(item.value_SI for item in others) / len(
                others
            ) / 1e6 == pytest.approx(float(r["profile_MPa"]))
        return
    assert len({(r["source"], r["T_K"]) for r in records}) == len(records)
    for r in records:
        T = float(r["T_K"])
        trace = osl.get(r["material"]).estimate("k", T, source=r["source"])
        assert (
            not trace.proxy
            and trace.method == r["method"]
            and trace.input_basis == (r["basis"],)
        )
        assert trace.source.condition == r["condition"] and trace.source.url == r["url"]
        assert trace.revision == r["revision"] and trace.units == "W/(m*K)"
        assert trace.value == pytest.approx(float(r["k_W_mK"]), rel=5e-10)
        if r["row_id"]:
            assert trace.row_ids == (r["row_id"],)
            original = db.get(r["row_id"])
            assert (
                original.T_K == T
                and original.value == float(r["k_W_mK"])
                and not original.held
            )
        else:
            assert not trace.row_ids and r["basis"] in (
                "chart_estimate",
                "published_fit",
            )
    if name == "in718-cryogenic":
        assert list(map(len, lines)) == [270]
        assert len([s for s in markers if " W/(m·K)" in s]) == 39
        differences = [s for s in markers if s.endswith("%")]
        assert len(differences) == 38
        assert all("280 K" not in s for s in differences)
        by_T = {
            r["T_K"]: float(r["k_W_mK"]) for r in records if r["source"] != "lt-hust"
        }
        expected = [
            f"{r['T_K']} K, {100 * (float(r['k_W_mK']) / by_T[r['T_K']] - 1):+.2f}%"
            for r in records
            if r["source"] == "lt-hust" and r["T_K"] in by_T
        ]
        assert differences == expected
    else:
        assert list(map(len, lines)) == [31, 32, 31]
        assert sum("20% cold rolled" in s for s in markers) == 41
        assert sum("at 77 K" in s for s in markers) == 3


def test_printed_copper_plot_uses_one_treatment_per_trace(monkeypatch, capsys):
    import sys

    stem = "cucrzr-lpbf-cold"
    rows = table(stem)
    assert len(rows) == len({r["row_id"] for r in rows}) == 24
    script = str(ROOT / "examples/19_cryogenic_properties.py")
    monkeypatch.setattr(sys, "argv", [script, "--printed"])
    runpy.run_path(script, run_name="__main__")
    assert capsys.readouterr().out == (ASSETS / f"tables/{stem}.csv").read_text(
        encoding="utf-8"
    )
    svg = ElementTree.fromstring((ASSETS / f"plots/{stem}.svg").read_bytes())
    lines = [line.get("points").split() for line in svg.findall(".//{*}polyline")]
    assert list(map(len, lines)) == [4] * 4
    markers = [
        e.text
        for e in svg.findall(".//{*}circle/{*}title")
        + svg.findall(".//{*}rect/{*}title")
    ]
    assert sum("W/(m·K)" in m for m in markers) == 16
    assert sum(" MPa" in m for m in markers) == 8
    db = osl.observations.low_temperature()
    for line, code in zip(lines, ("SA+A", "SA", "DA", "AB"), strict=True):
        group = [r for r in rows if r["treatment"] == code]
        assert len(group) == 6 and len({r["profile"] for r in group}) == 1
        block = [r for r in group if r["property"] == "k"]
        assert [float(r["T_K"]) for r in block] == [20, 40, 77, 90]
        for xy, r in zip(line, block, strict=True):
            x, y = map(float, xy.split(","))
            assert x == pytest.approx(84 + 4.85 * (float(r["T_K"]) - 20), abs=0.006)
            assert y == pytest.approx(451 - 0.57 * float(r["value"]), abs=0.006)
        for r in group:
            reading = db.get(r["row_id"])
            assert reading.source_id == r["source"] == "lt-kim" and not reading.held
            assert (
                reading.condition_id == r["condition_id"]
                and reading.history["treatment_code"] == code
            )
            assert reading.original["value"] == r["value"] and reading.unit == r["unit"]
            assert reading.basis == r["basis"] and reading.statistic == r["statistic"]
            assert reading.T_K == float(r["T_K"]) and reading.property == r["property"]
            assert reading.locator == r["locator"] and reading.source.url == r["url"]
            assert reading.original.get("uncertainty", "") == r["reported_error"]
            assert reading.original.get("uncertainty_kind", "") == r["error_kind"]
            p = osl.get(r["profile"]).estimate(reading.property, reading.T_K)
            assert (
                not p.proxy
                and p.revision == r["revision"]
                and p.row_ids == (reading.row_id,)
            )
            if reading.property != "k":
                assert reading.T_K == 77 and reading.n == int(r["n"]) == 3
                assert any(m.endswith(" " + r["value"] + " MPa") for m in markers)


def test_aged_718_plot_and_export_follow_individual_cold_series(monkeypatch, capsys):
    import sys

    name = "in718-lpbf-cold"
    rows = table(name)
    script = str(ROOT / "examples/19_cryogenic_properties.py")
    monkeypatch.setattr(sys, "argv", [script, "--slm"])
    runpy.run_path(script, run_name="__main__")
    assert capsys.readouterr().out == (ASSETS / f"tables/{name}.csv").read_text(
        encoding="utf-8"
    )
    db = osl.observations.low_temperature()
    aged = osl.get("obs:in718-lpbf-aged-weiss")
    assert Counter(r["property"] for r in rows) == {"k": 19, "cp": 37, "eps_th": 19}
    assert len({r["row_id"] for r in rows}) == 75
    for row in rows:
        r = db.get(row["row_id"])
        key = row["property"]
        assert r.source_id == row["source"] == "lt-weiss" and not r.held
        assert r.condition_id == row["condition_id"] and r.T_K == float(row["T_K"])
        assert (
            r.property == key and r.basis == row["basis"] and r.method == row["method"]
        )
        assert row["revision"] == r.revision and r.source.url == row["url"]
        assert (
            r.original["value"] == row["original_value"]
            and r.unit == row["original_unit"]
        )
        assert row["orientation"] == r.condition.orientation
        assert row["reference_K"] == ("290.0" if key == "eps_th" else "")
        point = aged.estimate(key, r.T_K, units=row["unit"])
        assert point.row_ids == (r.row_id,) and point.value == pytest.approx(
            float(row["value"])
        )
    svg = ElementTree.fromstring((ASSETS / f"plots/{name}.svg").read_bytes())
    assert [len(s.get("points").split()) for s in svg.findall(".//{*}polyline")] == [
        19,
        37,
        19,
    ]
    values = [
        m.text
        for m in svg.findall(".//{*}circle/{*}title")
        if m.text.startswith("At 77 K")
    ]
    assert values == [
        "At 77 K · 6.04 W/(m·K)",
        "At 77 K · 178 J/(kg·K)",
        "At 77 K · −2,150 µm/m",
    ]


def test_grcop_cyclic_and_yield_plots_preserve_load_definition():
    for name, n in (("grcop-yield", 10), ("grcop-lcf", 18)):
        rows = table(name)
        assert len(rows) == n
        for row in rows:
            m = osl.get(row["condition_id"])
            t = float(row["T_K"])
            r = m.estimate(row["property"], t, units=row["unit"])
            assert r.method == "point" and r.value == pytest.approx(float(row["value"]))
            assert row["dataset_sha256"] == r.dataset_hash
            assert row["source"] == r.source.identifier and row["url"] == r.source.url
            if name == "grcop-lcf":
                assert "range" in row["definition"] and row["n"] == "3"
                assert (
                    row["test_setting"] == dict(m.identity.parameters)["strain_label"]
                )
                assert float(row["reported_pm"]) == r.evidence[0].uncertainty_SI
            else:
                assert row["definition"] == "0.2% offset" and "Fig. 9" in row["locator"]
                assert not row["reported_pm"]
        svg = (ASSETS / f"plots/{name}.svg").read_text()
        assert "<polyline" not in svg and "extrapolation" not in svg.split("<g ")[-1]


def test_tensile_plots_replay_all_specimen_ids_and_reported_spreads():
    rows = table("wrought-aluminum-hot")
    assert len(rows) == 22
    ids = set()
    for row in rows:
        m = osl.get(row["condition_id"])
        point = m.estimate("sigma_uts", float(row["T_K"]), units="MPa")
        assert point.dataset_hash == row["dataset_sha256"]
        assert [r.row_id for r in point.records()] == row["row_ids"].split("|")
        values = [r.value for r in point.records()]
        assert values == list(map(float, row["observations_MPa"].split("|")))
        assert len(values) == int(row["n"]) == 4
        assert (min(values), max(values), sum(values) / 4) == tuple(
            float(row[f"{key}_MPa"]) for key in ("min", "max", "mean")
        )
        ids.update(row["row_ids"].split("|"))
    assert len(ids) == 88
    cold = table("316l-cold-tension")
    assert len(cold) == 18
    for row in cold:
        m = osl.get(row["condition_id"])
        e = m.estimate(row["property"], float(row["T_K"]), units=row["units"])
        assert e.dataset_hash == row["dataset_sha256"]
        assert e.value == pytest.approx(float(row["value"]))
        assert e.evidence[0].uncertainty_SI == pytest.approx(
            float(row["reported_pm"]) * (0.01 if row["units"] == "%" else 1e6)
        )


def test_enthalpy_plot_disjoint_phase_fits_only():
    rows = table("srm1155a-fusion")
    assert [(r["phase"], int(r["T_K"])) for r in rows] == [
        ("Solid", 1350),
        ("Solid", 1675),
        ("Liquid", 1708),
        ("Liquid", 2100),
    ]
    for row in rows:
        m = osl.get(row["condition_id"])
        r = m.estimate("enthalpy", int(row["T_K"]), units="kJ/kg")
        assert float(row["fit_kJ_kg"]) == pytest.approx(r.value)
        assert r.dataset_hash == row["dataset_sha256"]
        assert float(row["relative_expanded_uncertainty"]) == r.relative_uncertainty
        with pytest.raises(osl.NoEstimateError):
            m.estimate("enthalpy", 1690)
    assert (
        len(
            ElementTree.parse(ASSETS / "plots/srm1155a-fusion.svg").findall(
                ".//{*}polygon"
            )
        )
        == 2
    )


def test_degroh_plot_links_each_fit_to_observations_and_lives():
    rows = table("cucrzr-creep")
    assert len(rows) == 18
    assert len({r["rate_row_id"] for r in rows}) == 18
    assert len({r["life_row_id"] for r in rows}) == 18
    assert Counter(r["T_K"] for r in rows) == {"773.15": 11, "923.15": 7}
    db = osl.observations.nasa_rods()
    for row in rows:
        m = osl.get(row["condition_id"])
        model = m.creep_rate_fit(float(row["T_K"]))
        s = float(row["initial_stress_Pa"])
        rate = db.get(row["rate_row_id"])
        life = db.get(row["life_row_id"])
        assert m.revision == row["revision"]
        assert rate.loading["case_id"] == life.loading["case_id"] == row["case_id"]
        assert s == float(rate.loading["stress_MPa"]) * 1e6
        assert float(row["observed_rate_per_s"]) == rate.value_SI
        assert float(row["observed_life_s"]) == life.value_SI
        assert model.snapshot()["sha256"] == row["fit_sha256"]
        assert model.rate(s) == pytest.approx(
            float(row["fitted_rate_per_s"]), rel=1e-11, abs=0
        )


def test_dlr_figure_recovers_every_experimental_coordinate_once():
    rows = table("cucrzr-tension")
    observed = {r.row_id: r for r in osl.observations.dlr_tension().find()}
    assert len(rows) == len(observed) == 413
    assert len({r["condition_id"] for r in rows}) == 6
    for row in rows:
        point = observed.pop(row["row_id"])
        assert row["condition_id"] == "obs:" + point.condition_id
        assert float(row["strain"]) == float(point.history["mechanical_strain"])
        assert float(row["true_stress_Pa"]) == point.value_SI
        assert int(row["prior_exposure_h"]) == point.history["exposure_h"]
        assert row["source_url"] == point.source.url
    svg = ElementTree.fromstring((ASSETS / "plots/cucrzr-tension.svg").read_bytes())
    assert not svg.findall(".//{*}polyline")
    marks = [g for g in svg.findall(".//{*}g") if g.findtext("{*}title")]
    assert len(marks) == len(rows) + 3


def test_cryogenic_life_plot_keeps_all_raw_markers_and_termination_conditions():
    rows = table("in718-cold-fatigue")
    runs = {
        t.row_id: t
        for c in ("obs:ono04-hcf-718", "obs:ono06-hcf-718")
        for t in osl.get(c).fatigue_tests()
    }
    assert len(rows) == len(runs) == 25
    for r in rows:
        t = runs.pop(r["row_id"])
        assert t.condition_id == r["condition_id"]
        assert t.count == int(r["cycles"]) and t.temperature_K == float(
            r["temperature_K"]
        )
        assert t.stress_amplitude_Pa == float(r["amplitude_Pa"])
        assert str(t.approximate) == r["approximate"]
        assert str(t.right_censored) == r["right_censored"]
        if t.approximate:
            assert t.log10_count_reading_allowance == float(
                r["log10_cycles_reading_allowance"]
            )
            assert t.stress_amplitude_reading_allowance_Pa == float(
                r["amplitude_reading_allowance_Pa"]
            )
    assert not runs
    svg = ElementTree.fromstring((ASSETS / "plots/in718-cold-fatigue.svg").read_bytes())
    assert "endurance limit" in "".join(svg.itertext())
    assert not svg.findall(".//{*}polyline")


def test_build_variation_is_between_build_reports_only(monkeypatch, capsys):
    path = ROOT / "examples/23_build_variation.py"
    rows = table("grcop-builds")
    assert len(rows) == 36
    assert {r["temperature"] for r in rows} == {"RT"}
    assert {r["specimens_per_build"] for r in rows} == {"4"}
    assert {r["statistic"] for r in rows} == {"build summary"}
    assert len({r["condition_id"] for r in rows}) == 12
    for row in rows:
        assert row["condition_id"] == "study:barnes22-42-tension-" + row["build"]
        factor = {"ksi": 6.894757293168, "%": 1.0}[row["original_unit"]]
        assert float(row["value"]) == pytest.approx(
            float(row["original_value"]) * factor, rel=1e-12
        )
        m = osl.get(row["condition_id"])
        r = m.nominal(row["property"], units=row["units"])
        assert r["value"] == float(row["value"])
        assert r["dataset_hash"] == row["dataset_hash"]
        assert m.statistics(row["property"], None)["sample_sd"] is None
        if row["property"] == "sigma_y":
            assert row["yield_definition"] == "unspecified"

    module = runpy.run_path(str(path))
    data = list(module["builds"]())
    stats = list(module["summarize"](data))
    assert [s["builds"] for s in stats] == [12] * 3
    assert [s["median"] for s in stats] == pytest.approx([203.39534, 368.86951, 30.15])
    for s in stats:
        v = [float(r["value"]) for r in rows if r["property"] == s["property"]]
        mean = sum(v) / len(v)
        assert s["sample_sd"] == pytest.approx(
            math.sqrt(sum((x - mean) ** 2 for x in v) / 11)
        )
    with pytest.raises(ValueError, match="one RT"):
        list(module["summarize"](data + data[:3]))
    with pytest.raises(ValueError, match="one RT"):
        list(module["summarize"](data[:-1]))

    svg = ElementTree.fromstring((ASSETS / "plots/grcop-builds.svg").read_bytes())
    assert not svg.findall(".//{*}polyline")
    assert len(svg.findall(".//{*}circle/{*}title")) == 24
    assert len(svg.findall(".//{*}rect/{*}title")) == 12
    monkeypatch.setattr("sys.argv", [str(path), "--csv"])
    module["main"]()
    assert capsys.readouterr().out == (ASSETS / "tables/grcop-builds.csv").read_text(
        encoding="utf-8"
    )


def test_cast_plate_sections_show_no_line_or_assumed_test_temperature():
    rows = table("alsi10mg-cast")
    assert len(rows) == 20
    assert Counter(row["condition_id"] for row in rows) == {
        c.id: 2 for c in osl.conditions(source="neuser22")
    }
    assert {r["test_temperature"] for r in rows} == {"unknown"}
    for r in rows:
        m = osl.get(r["condition_id"])
        params = dict(m.identity.parameters)
        assert m.identity.temper == r["temper"]
        assert params["section_mm"] == r["section_mm"]
        assert params["solidification_rate_K_per_s"] == r["solidification_rate_K_per_s"]
        k = r["property"]
        assert r["units"] == ("MPa" if k == "sigma_uts" else "%")
        s = m.statistics(k, None, units=r["units"])
        assert s["dataset_hash"] == r["dataset_hash"]
        assert s["value"] == pytest.approx(float(r["value"]))
        if k == "sigma_uts":
            assert s["uncertainty"] == pytest.approx(float(r["reported_spread"]))
            assert s["uncertainty_kind"] == r["spread_kind"]
        else:
            assert s["uncertainty"] is None and not r["reported_spread"]
    svg = ElementTree.fromstring((ASSETS / "plots/alsi10mg-cast.svg").read_bytes())
    assert not svg.findall(".//{*}polyline")
    assert len(svg.findall(".//{*}circle/{*}title")) == 11
    assert len(svg.findall(".//{*}rect/{*}title")) == 11


def test_transient_support_draws_only_intersections_and_splits_every_jump():
    """Recheck geometry against the independent analysis export for each condition."""
    svg = ElementTree.fromstring((ASSETS / "plots/transient-coverage.svg").read_bytes())
    rows = {
        r["condition_id"]: r
        for r in read(ROOT / "materials/analysis_coverage.csv")
        if r["analysis"] == "transient_thermal" and r["status"] != "unavailable"
    }
    groups = svg.findall(".//{*}g[@data-condition]")
    assert len(groups) == len(rows) == 15

    def kelvin(x):
        return (x - 318) * 820 / 446 + 80

    for group in groups:
        cid = group.get("data-condition")
        r = rows.pop(cid)
        jumps = json.loads(r["discontinuities_K"])
        assert [float(j.get("data-jump")) for j in group.findall("{*}path")] == jumps
        dots = group.findall("{*}circle")
        assert [kelvin(float(d.get("cx"))) for d in dots] == pytest.approx(
            json.loads(r["common_points_K"]), abs=0.002
        )
        bars = group.findall("{*}rect")
        expected = []
        for lo, hi in json.loads(r["common_intervals_K"]):
            cuts = [lo, *[k for k in jumps if lo < k < hi], hi]
            expected.extend(pairwise(cuts))
        for bar, (lo, hi) in zip(bars, expected, strict=True):
            x = float(bar.get("x"))
            end = x + float(bar.get("width"))
            a = kelvin(x - (3 if lo in jumps else 0))
            b = kelvin(end + (3 if hi in jumps else 0))
            assert (a, b) == pytest.approx((lo, hi), abs=0.002)
            assert all(not kelvin(x) <= t <= kelvin(end) for t in jumps)
        for shape in bars + dots:
            assert shape.get("fill") == ("#c54b15" if r["model_inputs"] else "#00736d")
            assert cid in shape.findtext("{*}title")
    assert not rows
