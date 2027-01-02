"""Exercise the shipped offline snapshot. The builder's --check separately verifies byte parity."""

import base64
import csv
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import pytest

import opensolids as osl


@pytest.fixture(scope="module")
def explorer():
    html = (Path(__file__).resolve().parents[2] / "materials/explorer.html").read_text(
        encoding="utf-8"
    )
    (attrs, raw), (app_attrs, app) = re.findall(
        r"<script([^>]*)>(.*?)</script>", html, re.DOTALL
    )
    assert 'id="data"' in attrs and 'type="application/json"' in attrs
    assert "<" not in raw and "src=" not in attrs + app_attrs
    digest = base64.b64encode(sha256(app.encode()).digest()).decode()
    assert f"script-src 'sha256-{digest}'" in html
    return json.loads(raw)


def test_sources_and_payload_identity(explorer):
    assert explorer["version"] == explorer["receipt"]["code_version"] == osl.__version__
    sources = explorer["sources"]
    assert {s["source"] for s in explorer["series"]} == sources.keys()
    for source in sources.values():
        assert source["authors"] and source["terms"] and source["title"]
        assert re.fullmatch("[a-f0-9]{64}", source["hash"])
        for url in {
            source["url"],
            source.get("license_url", source["url"]),
            source.get("identity_url", source["url"]),
        }:
            link = urlsplit(url)
            assert link.scheme == "https" and link.hostname
    ids = [r["row_id"] for s in explorer["series"] for r in s.get("rows", [])]
    assert len(ids) == len(set(ids)) == 460 + 4566


def test_priority_cells_match_selected_series(explorer):
    cells = explorer["matrix"]
    assert (
        len({(c["family"], c["route"], c["property"]) for c in cells})
        == len(cells)
        == 120
    )
    assert Counter(c["status"] for c in cells) == {
        "reference": 22,
        "observations_only": 31,
        "held_only": 5,
        "missing": 62,
    }
    for cell in cells:
        routes = explorer["am_routes"] if cell["route"] == "AM" else [cell["route"]]
        series = [
            s
            for s in explorer["series"]
            if s["family"] == cell["family"]
            and s["property"] == cell["property"]
            and s["route"] in routes
        ]
        refs = sum(s["kind"] in ("point", "fit") for s in series)
        rows = [r for s in series if s["kind"] == "observation" for r in s["rows"]]
        held = sum(bool(r.get("holds")) for r in rows)
        assert (refs, len(rows), held) == (
            cell["references"],
            cell["observations"],
            cell["held"],
        )
        if refs:
            expected = "reference"
        elif len(rows) > held:
            expected = "observations_only"
        else:
            expected = "held_only" if held else "missing"
        assert cell["status"] == expected
        ref_temperatures = {
            row["T_K"] for s in series if s["kind"] == "point" for row in s["rows"]
        }
        unheld = {
            r["T_K"] for r in rows if r.get("T_K") is not None and not r.get("holds")
        }
        held_coords = {
            r["T_K"] for r in rows if r.get("T_K") is not None and r.get("holds")
        }
        assert len(ref_temperatures) == cell["referenceTemperatures"]
        assert len(unheld) == cell["observationTemperatures"]
        assert len(held_coords - unheld) == cell["heldOnlyTemperatures"]


def test_exact_points_variants_and_published_fit_units(explorer):
    refs = {
        (s["id"], s["property"]): s
        for s in explorer["series"]
        if s["kind"] != "observation"
    }
    assert refs["in718-waam-horizontal", "sigma_y"]["process_variant"] == "WAAM"
    assert refs["in625-ded-bhandari", "k"]["process_variant"] == "LP-DED"
    assert 1273.15 not in {
        r["T_K"] for r in refs["in718-lpbf-as-deposited", "k"]["rows"]
    }
    rod = refs["al-6061-t6-rod-continuous-300f-100h", "sigma_y"]
    (row,) = rod["rows"]
    assert (row["temperature"], row["temperature_unit"], row["unit"]) == (
        "300",
        "degF",
        "psi",
    )
    assert row["T_K"] == 422.0388888888889
    result = osl.evaluate(rod["id"], rod["property"], row["T_K"], purpose="reference")
    assert result.row_ids == (row["row_id"],)
    assert result.value == row["value_SI"] and result.units == row["unit_SI"] == "Pa"
    alloy = explorer["sources"][refs["in718-nist", "k"]["source"]]
    assert "N07718" in alloy["identity_note"] and "N107718" in alloy["title"]
    assert "specialmetals.com/" in alloy["identity_url"]
    assert "-18.99640" in refs["ofhc", "cp"]["edition_note"]
    fit = refs["ss316", "E"]
    assert fit["domain"] == [8, 294] and fit["unit"] == "Pa" and "rows" not in fit
    assert [(c["unit"], c["equation_K"]) for c in fit["columns"]] == [
        ("GPa", [8, 50]),
        ("GPa", [50, 294]),
    ]


def test_observation_labels_and_holds_survive_export(explorer):
    rows = {
        r["row_id"]: r
        for s in explorer["series"]
        if s["kind"] == "observation"
        for r in s["rows"]
    }
    db = osl.observations.bundled()
    assert db.revision == explorer["receipt"]["observation_revision"]
    assert len(rows) == len(db)
    for obs in db.find():
        row = rows[obs.row_id]
        assert row.get("T_K") == obs.T_K
        if obs.T_K is None:
            assert (
                row["temperature"] == obs.temperature_kind
                and "temperature_unit" not in row
            )
        assert (row.get("value_SI"), row["unit_SI"]) == (obs.value_SI, obs.unit_SI)
        if obs.value_SI is None:
            assert "tm-tosto-cp" in row["holds"] and "uncertainty_SI" not in row
        assert row.get("holds", {}) == obs.holds
    fatigue = rows["f2bd19ae58cf6cff76a31db6"]
    assert fatigue["life_unit"] == "cycle" and "bam-interruption" in fatigue["holds"]
    assert fatigue["event_observed"] and fatigue["loading"]["broken"] == "No"


def test_temperature_browser_and_python_agree_on_every_coordinate(explorer):
    from opensolids.units import UREG

    db = osl.observations.bundled()
    for series in explorer["series"]:
        if series["kind"] == "fit":
            curve = osl.material(series["id"]).curve(series["property"])
            assert set(series["domains"]) == {"K", "degC", "degF"}
            for unit, bounds in series["domains"].items():
                assert curve.supports(UREG.Quantity(bounds, unit))
            continue
        points = series["kind"] == "point"
        if points:
            model = osl.material(series["id"])
        for r in series["rows"]:
            if r.get("T_K") is None:
                assert "coordinates" not in r and r["temperature"] in ("RT", "unknown")
                assert (
                    db.get(r["row_id"], temperature=r["temperature"]).row_id
                    == r["row_id"]
                )
                continue
            assert set(r["coordinates"]) == {"K", "degC", "degF"}
            for unit, t in r["coordinates"].items():
                q = UREG.Quantity(t, unit)
                if points:
                    result = model.evaluate(series["property"], q, purpose="reference")
                    assert result.row_ids == (r["row_id"],)
                else:
                    assert db.get(r["row_id"], temperature=q).row_id == r["row_id"]


def test_aliases_and_exact_fit_filters(explorer):
    scopes = explorer["search_scopes"]
    assert scopes["316"] == {"family": "SS316"}
    assert scopes["316l am"] == {"family": "SS316L", "route": "AM"}
    assert scopes["6061 t6"] == {"family": "Al6061-T6"}
    assert scopes["6061 t6511"] == {"family": "Al6061-T6511"}
    assert scopes["ram 2"] == scopes["a6061 ram2"] == {"family": "Al6061-modified"}
    assert scopes["ofhc rrr 50"]["id"] == "ofhc-rrr50"
    assert "t6511" in explorer["ambiguous"] and not set(
        explorer["ambiguous"]
    ).intersection(scopes)


MATERIALS = Path(__file__).resolve().parents[2] / "materials"


def test_each_identity_and_source_record_has_one_gallery_owner(explorer):
    g = explorer["gallery"]
    current = osl.conditions()
    assert len(g["grades"]) == len({r.alloy for r in current}) == len(g["aliases"])
    assert set(g["slugs"]) == {c.id for c in current}
    assert len(set(g["slugs"].values())) == len(current)
    registry = osl.default_registry()
    assert Counter(id for c in current for id in c.references) == Counter(
        registry.list_canonical_material_ids()
    )
    assert Counter(id for c in current for id in c.observations) == Counter(
        osl.observations.bundled().conditions.keys()
    )
    for grade, words in g["aliases"].items():
        expected = {r.id for r in current if r.alloy == grade}
        for alias in words:
            assert {r.id for r in osl.conditions(alias)} == expected, (grade, alias)


def test_frozen_json_and_gallery_snapshots_are_restorable(explorer):
    bundle = json.loads((MATERIALS / "profiles.json").read_bytes())
    g = explorer["gallery"]
    receipt = explorer["receipt"]
    assert bundle["schema"] == "opensolids.catalog/1"
    assert bundle["version"] == osl.__version__
    assert bundle["catalog_sha256"] == receipt["conditions"]["sha256"]
    assert bundle["units"] == g["si"] and bundle["analyses"] == g["analyses"]
    assert set(receipt["profiles"]) == set(osl.profiles())
    assert set(g["legacy"].values()) == set(receipt["historical_profiles"])
    for c, snapshot, text in zip(
        osl.conditions(), bundle["profiles"], g["snapshots"], strict=True
    ):
        m = osl.get(c.id)
        assert snapshot == json.loads(text) == m.snapshot()
        assert osl.restore(snapshot) == m
        assert snapshot["identity"] == c.as_dict()
        assert snapshot["revision"] == receipt["conditions"]["revisions"][c.id]
        if c.properties:
            assert receipt["profiles"][c.id] == m.revision
        assert not snapshot["design_allowable"] and "ambient_window_K" not in snapshot
        assert set(snapshot["properties"]) == set(c.properties)
        assert all(
            s["owner"] == c.id and not s["proxy"] and not s["room"]
            for s in snapshot["series"]
        )


def test_displayed_units_and_native_axes_follow_each_dataset(explorer):
    from opensolids.units import UREG, conversion_factor

    g = explorer["gallery"]
    expected = {c.id for c in osl.conditions(property="C11_dynamic", nominal=True)}
    assert expected and set(g["tensors"]) == expected
    for cid, view in g["tensors"].items():
        tensor = osl.get(cid).dynamic_stiffness()
        assert view["axis"] == tensor.axis_3
        assert view["matrix"] == tensor.matrix.tolist()
        values = tensor.young([[0, 0, 1], [1, 0, 1], [1, 0, 0]])
        assert view["young"] == [float(format(v, ".9g")) for v in values]
        assert view["young"] == pytest.approx(values.tolist(), rel=5e-9)
    for key, (_, unit, _) in g["units"].items():
        assert g["scale"][key] == conversion_factor(g["si"][key], unit)
    for text in g["snapshots"]:
        payload = json.loads(text)
        for d in payload["series"]:
            key = d["key"]
            assert g["factors"][key][d["unit"]] == conversion_factor(
                d["unit"], d["output_unit"]
            )
            if d["original_temperatures"]:
                original = g["originals"][d["dataset_hash"]]
                for k, (t, u), triple in zip(
                    d["temperatures"], d["original_temperatures"], original, strict=True
                ):
                    assert k == triple[0]
                    for actual, unit in zip(triple[1:], ["degC", "degF"], strict=True):
                        assert actual == pytest.approx(
                            UREG.Quantity(t, u).to(unit).magnitude, abs=1e-10
                        )


def test_visible_sources_and_holds_are_bound_to_real_records(explorer):
    published = {r["row_id"] for s in explorer["series"] for r in s.get("rows", [])}
    for raw in explorer["gallery"]["snapshots"]:
        snapshot = json.loads(raw)
        m = osl.get(snapshot["condition_id"])
        if m.identity.observations:
            assert (
                len(m.observations(include_held=True)) - len(m.observations())
                == m.identity.held
            )
        for s in snapshot["series"]:
            assert s["rights"] and s["source"]["url"].startswith("https://")
            assert s["source"]["identifier"] in m.identity.sources
            assert s["source"]["locator"] and s["numerical_hash"] and s["dataset_hash"]
            for group in s["row_ids"]:
                assert set(group) <= published
            if s["method"] == "nominal":
                assert (
                    not s["temperatures"] and s["key"] in m.identity.nominal_properties
                )
                assert m.nominal(s["key"])["temperature_K"] is None
            if s["method"] == "point" and len(s["temperatures"]) >= 2:
                a, b = s["temperatures"][:2]
                with pytest.raises(osl.NoEstimateError):
                    m.estimate(s["key"], (a + b) / 2)


def test_csv_coverage_matches_every_requested_condition_and_gap(explorer):
    with (MATERIALS / "condition_coverage.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        records = list(csv.DictReader(stream))
    keys = explorer["gallery"]["keys"]
    rows = {(r["condition_id"], r["property"]): r for r in records}
    assert len(rows) == len(records) == len(osl.conditions()) * len(keys)
    statuses = Counter()
    for c in osl.conditions():
        report = osl.get(c.id).check_coverage((80, 900), keys)
        for key, p in report["properties"].items():
            r = rows[c.id, key]
            assert (r["route"], r["treatment"], r["orientation"]) == (
                c.route,
                c.treatment,
                c.orientation,
            )
            assert (r["min_K"], r["max_K"]) == ("80", "900")
            assert r["condition_revision"] == report["revision"]
            assert r["status"] == p["status"] and r["reasons"] == "|".join(p["reasons"])
            assert r["sources"] == "|".join(p["sources"])
            assert r["basis"] == "|".join(p["basis"])
            assert int(r["simulation_input"]) == p["simulation_input"]
            # Catalog property lists count each reported quantity once. The
            # stricter offset view additionally requires a definition for every point.
            nominal = key in c.nominal_properties
            if key == "sigma_y_02":
                nominal = any(
                    d.key == "sigma_y"
                    and not d.temperatures
                    and d.evidence
                    and all(
                        panel
                        and all(
                            e.yield_definition in {"0.2% offset", "0.2% proof strength"}
                            for e in panel
                        )
                        for panel in d.evidence
                    )
                    for d in osl.get(c.id).datasets
                )
            assert int(r["nominal"]) == nominal
            for field in ("missing_K", "internal_gaps_K", "discontinuities_K"):
                assert json.loads(r[field]) == p[field]
            assert json.loads(r["full_intervals_K"]) == p["full_domain"]["intervals_K"]
            assert json.loads(r["all_points_K"]) == p["full_domain"]["points_K"]
            statuses[r["status"]] += 1
    assert set(statuses) == {"full", "partial", "unavailable"}


def test_gallery_surface_links_and_field_guide(explorer):
    g = explorer["gallery"]
    guide = MATERIALS / "profiles"
    index = (guide / "README.md").read_text(encoding="utf-8")
    cards = re.findall(
        r'<a href="([^"]+)#([^"]+)"><img src="([^"]+)".*?<strong>([^·]+) · (\d+) condition',
        index,
    )
    assert len(cards) == len({(grade, group) for _, group, _, grade, _ in cards})
    assert {grade for _, _, _, grade, _ in cards} == set(g["grades"])
    pages = {}
    for href, group, texture, alloy, n in cards:
        assert href.endswith(".md") and group in ("am", "conventional", "other")
        assert (guide / texture).read_bytes().startswith(b"\xff\xd8")
        page = pages.setdefault(alloy, (guide / href).read_text(encoding="utf-8"))
        selected = [
            c
            for c in osl.conditions(alloy)
            if (c.process.lower() if c.process in ("AM", "conventional") else "other")
            == group
        ]
        assert len(selected) == int(n)
        for c in selected:
            assert page.count("`" + c.id + "`") == 1
            assert page.count(f'<a name="{g["slugs"][c.id]}"></a>') == 1
            assert 0 <= g["textures"][c.id] < 18
            for d in osl.get(c.id).datasets:
                assert d.source.url in page
    for page in pages.values():
        anchors = re.findall(r'<a name="([^"]+)"></a>', page)
        assert len(anchors) == len(set(anchors))
        assert set(re.findall(r"\]\(#([^)]*-section-[^)]*)\)", page)) <= set(anchors)
    for slug, name in g["legacy"].items():
        page = (guide / (slug + ".md")).read_text(encoding="utf-8")
        if " in 0.8.0" in page:
            owners = {
                i for d in osl.migration(name)["inputs"] for i in d["condition_ids"]
            }
            assert all("`" + i + "`" in page for i in owners)
            assert "osl.get(" not in page


def test_explorer_queries_route_to_fixed_conditions_or_filtered_lists(explorer):
    from urllib.parse import parse_qs

    from opensolids._explorer import _fragment

    assert _fragment("17-4") == _fragment("17-4, H1150")
    assert _fragment("OFHC RRR50") == "#material/ref-ofhc-rrr50"
    assert _fragment("Oxygen-free copper RRR 500") == "#material/ref-ofhc-rrr500"
    assert _fragment("cucrzr-lpbf-dat-zheng") == "#material/ref-cucrzr-lpbf-dat-zheng"
    assert _fragment("Inconel 718 AM") == "#AM?alloy=IN718"
    assert _fragment("Copper") == "#all?family=Copper"
    for name in (
        "Al6061-T6",
        "AlSi10Mg LPBF stress relieved",
        "IN718 LPBF aged",
        "CuCrZr AM",
        "SS316",
        "SS316L",
        "C101",
        "C110",
    ):
        target, query = _fragment(name).split("?")
        args = parse_qs(query, strict_parsing=True)
        selected = osl.conditions(name)
        assert args["alloy"] == [selected[0].alloy]
        assert target in ("#all", "#AM", "#conventional")
        if "ids" in args:
            assert set(args["ids"][0].split(",")) == {
                explorer["gallery"]["slugs"][c.id] for c in selected
            }
    for name in ("Haynes", "OFHC RRR 999", "17-4?term=foo", "X", "316 AM"):
        with pytest.raises(osl.MaterialUnavailableError):
            osl.explore(name, open_browser=False)


def test_field_guide_artwork_travels_with_offline_explorer():
    from xml.etree import ElementTree as ET

    brand = MATERIALS.parent / "docs/assets/brand"
    cover = ET.parse(brand / "opensolids.svg")
    icon = (brand / "stripes.svg").read_bytes()
    html = (MATERIALS / "explorer.html").read_text(encoding="utf8")
    (encoded,) = re.findall(r'href="data:image/svg\+xml;base64,([^"]+)"', html)
    assert base64.b64decode(encoded, validate=True) == icon
    (header,) = re.findall(r"<header>.*?(<svg .*?</svg>).*?</header>", html, re.DOTALL)
    for name, embedded in [
        ("wordmark", ET.fromstring(header)),
        ("stripes", ET.fromstring(icon)),
    ]:
        selector = f".//{{*}}g[@id='{name}']"
        original = cover.find(selector)
        copy = embedded.find(selector)
        assert original is not None and copy is not None
        assert [e.attrib for e in copy.iter()] == [e.attrib for e in original.iter()]


def test_reference_directory_preserves_support_and_source():
    guide = (MATERIALS / "material_sources.md").read_text(encoding="utf8")
    with (MATERIALS / "property_coverage.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    links = re.findall(r'<a name="record-([^"]+)"></a>', guide)
    assert len(links) == len(set(links))
    assert set(links) == {r["material_id"] for r in rows}
    for r in rows:
        record = r["material_id"]
        prop = f"**{r['property']}**<br>{r['unit']} | `{record}`"
        (line,) = (line for line in guide.splitlines() if prop in line)
        assert r["support_K"] in line
        assert r["origin"] in line and r["yield_definition"] in line
        assert f"[{r['source_id']}]({r['url']})" in line


def test_every_fit_plot_matches_its_equation_and_respects_discontinuities(explorer):
    import math

    rendered = {}
    for g in explorer["series"]:
        if g["kind"] != "fit":
            assert "chart" not in g
            continue
        key = g["property"]
        series = g["chart"]
        rendered[g["id"], key] = series
        x, y = zip(*series["points"], strict=True)
        assert [x[0], x[-1]] == g["domain"] and list(x) == sorted(set(x))
        boundaries = {
            c["equation_K"][0] for c in g["columns"] if c["equation_K"][0] > x[0]
        }
        boundaries.update(c["below_K"] for c in g["columns"] if c.get("below_K"))
        assert [x[i] for i in series["breaks"]] == sorted(boundaries)
        assert all(
            x[i - 1] == math.nextafter(x[i], -math.inf) for i in series["breaks"]
        )
        exact = osl.evaluate(
            g["id"], key, list(x), purpose="reference", units=series["unit"]
        )
        assert y == pytest.approx(exact.value, rel=5.1e-9, abs=0)
    assert (
        len(rendered) == 21 and sum(bool(g["breaks"]) for g in rendered.values()) == 7
    )


def test_explorer_links_to_all_profiles_without_opening_a_browser(
    explorer, monkeypatch, tmp_path
):
    from opensolids import _explorer

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "webbrowser.open", lambda *a, **kw: pytest.fail("Unexpected launch")
    )
    path, digest = _explorer.verified_explorer()
    assert digest == osl.verify_installation()["explorer_sha256"]
    assert sha256((MATERIALS / "explorer.html").read_bytes()).hexdigest() == digest
    assert osl.explore(open_browser=False) == path.as_uri()
    for cid, slug in explorer["gallery"]["slugs"].items():
        url = osl.explore(cid, open_browser=False)
        assert url == path.as_uri() + "#material/" + slug
    assert not list(tmp_path.iterdir())


def test_explorer_open_resolves_aliases_and_never_accepts_arbitrary_urls(monkeypatch):
    launches = []

    def observe(url, new):
        launches.append((url, new))
        return True

    monkeypatch.setattr("webbrowser.open", observe)
    url = osl.explore("3D printed 6061")
    assert launches == [(url, 2)]
    assert url.startswith("file:") and url.endswith("explorer.html#AM?alloy=Al6061")
    with pytest.raises(osl.MaterialUnavailableError):
        osl.explore("https://example.org/?profile=6061")
    with pytest.raises(TypeError):
        osl.explore(open_browser="false")
    with pytest.raises(osl.AmbiguousMaterialError):
        osl.explore("T6511")
    assert launches == [(url, 2)]
    monkeypatch.setattr("webbrowser.open", lambda *a, **kw: False)
    with pytest.raises(RuntimeError, match="Open this URL locally file:"):
        osl.explore()


def test_changed_or_missing_offline_page_is_refused(tmp_path, monkeypatch):
    from opensolids import _explorer

    page = tmp_path / "explorer.html"
    monkeypatch.setattr(_explorer, "_location", lambda: page)
    monkeypatch.setattr(
        "webbrowser.open", lambda *a, **kw: pytest.fail("Unverified launch")
    )
    with pytest.raises(osl.DataIntegrityError, match="Cannot read"):
        osl.explore()
    page.write_bytes(b"<html></html>")
    with pytest.raises(osl.DataIntegrityError, match="reviewed snapshot"):
        osl.explore()
    with pytest.raises(osl.DataIntegrityError, match="reviewed snapshot"):
        osl.verify_installation()


def test_analysis_matrix_reports_joint_inputs_and_missing_contributions():
    with (MATERIALS / "analysis_coverage.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        records = list(csv.DictReader(stream))
    rows = {(r["condition_id"], r["analysis"]): r for r in records}
    total = 0
    for c in osl.conditions():
        report = osl.get(c.id).check_coverage((80, 900), ["k"])
        for k, a in report["analyses"].items():
            r = rows[c.id, k]
            assert r["condition_revision"] == report["revision"]
            assert r["status"] == a["status"]
            for field in ("required", "missing_properties", "model_inputs"):
                assert r[field] == "|".join(a[field])
            for key in (
                "intervals_K",
                "points_K",
                "internal_gaps_K",
                "missing_K",
                "discontinuities_K",
            ):
                assert (
                    json.loads(
                        r[
                            ("common_" if key in ("intervals_K", "points_K") else "")
                            + key
                        ]
                    )
                    == a[key]
                )
            total += 1
    assert len(rows) == len(records) == total


def test_published_models_preserve_loading_and_limits_outside_temperature_matrix():
    with (MATERIALS / "published_models.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        rows = list(csv.DictReader(stream))
    assert Counter(row["kind"] for row in rows) == {
        "creep_rate_fit": 4,
        "tensile_rate_fit": 4,
        "tmf_fit": 1,
    }
    models = {
        model.snapshot()["sha256"]: model.snapshot()
        for c in osl.conditions()
        for model in osl.get(c.id).published_models()
    }
    assert len(rows) == len(models) == len({r["model_sha256"] for r in rows})
    for row in rows:
        model = models[row["model_sha256"]]
        pub = model["publication"]
        assert row["code_version"] == osl.__version__
        assert row["condition_id"] == model["condition_id"]
        assert row["condition_revision"] == model["revision"]
        assert row["source_sha256"] == pub["source_sha256"]
        assert row["url"].startswith("https://ntrs.nasa.gov/")
        assert row["rights"] and row["locator"] == pub["locator"]
        assert row["design_allowable"] == "False"
        assert json.loads(row["assumptions"]) == pub["assumptions"]
        assert row["temperature_label"] == pub.get("temperature_label", "")
        assert row["temperature_K"] == str(pub.get("temperature_K") or "")
        assert row["frequency_Hz"] == str(pub.get("frequency_Hz") or "")
        for key, field in (
            ("cycle_temperatures_K", "temperature_range_K"),
            ("cycle_range", "cycle_range"),
            ("plastic_strain_amplitude_range", "plastic_strain_range"),
            ("initial_stress_range_Pa", "stress_range_Pa"),
            ("strain_rate_range_per_s", "rate_range_per_s"),
        ):
            assert json.loads(row[key]) == pub.get(field, [])
