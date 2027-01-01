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
    assert len(ids) == len(set(ids)) == 460 + 3161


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


def test_unprofiled_references_are_browsable_from_the_gallery(explorer):
    index = json.loads((MATERIALS / "profiles.json").read_bytes())
    extra = index["reference_only"]
    assert extra == explorer["gallery"]["reference_only"]
    profiled = {p["family"] for p in index["profiles"]}
    records = {r.id: r for r in osl.search() if r.family not in profiled}
    shown = [r["id"] for f in extra for r in f["records"]]
    assert len(extra) == 10
    assert len(shown) == len(set(shown)) == 19
    assert set(shown) == records.keys()
    for entry in extra:
        for row in entry["records"]:
            record = records[row["id"]]
            assert record.family == entry["family"]
            assert list(record.aliases) == row["aliases"]
            assert list(record.property_coverage) == row["properties"]
            assert record.grade == row["grade"]
            assert record.route == row["route"]
            assert record.process_variant == row["process_variant"]


def test_profile_recipes_match_the_api_and_embed_without_changes(explorer):
    index = json.loads((MATERIALS / "profiles.json").read_bytes())
    assert index["version"] == osl.__version__
    assert index["purpose"] == "estimate" and index["default_K"] == 298.15
    gallery = explorer["gallery"]
    assert index["process_aliases"] == gallery["process_aliases"]
    pages = index["profiles"]
    assert [p["name"] for p in pages] == osl.profiles()
    assert len({p["slug"] for p in pages}) == len(pages)
    references = {
        r["row_id"]
        for s in explorer["series"]
        for r in s.get("rows", [])
        if not r.get("holds")
    }
    available = {p["name"]: p for p in pages}
    for p, view in zip(pages, gallery["profiles"], strict=True):
        name = p["name"]
        profile = osl.get(name)
        assert p["revision"] == explorer["receipt"]["profiles"][name]
        for field, value in json.loads(json.dumps(profile.describe())).items():
            assert p[field] == value
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p["slug"])
        page = MATERIALS / "profiles" / (p["slug"] + ".md")
        assert page.is_file() and p["revision"][:16] in page.read_text(encoding="utf8")
        for key in p.keys() - {"series"}:
            assert p[key] == view[key]
        assert set(p["properties"]) == set(profile.available_properties())
        assert isinstance(p["surface"], int) and 0 <= p["surface"] < 18
        if p["variant_of"]:
            assert p["variant_of"] in p["related"]
        for other in p["related"]:
            assert name != other and name in available[other]["related"]
        for alias in p["aliases"]:
            assert osl.get(alias, process=p["process"]) is profile
        for i, (s, graphic) in enumerate(zip(p["series"], view["series"], strict=True)):
            assert all(graphic[k] == v for k, v in s.items()) and graphic["number"] == i
            assert all(set(group) <= references for group in s["row_ids"])
            assert s["key"] in p["properties"]
            assert s["input_basis"] and s["support"]
            link = urlsplit(s["source"]["url"])
            assert link.scheme == "https" and link.hostname and not link.username
            if s["original_temperatures"]:
                assert len(s["original_temperatures"]) == len(s["temperatures"])
                assert str(s["temperatures"][-1]) in s["support"]
                pairs = s["original_temperatures"]
                if s["method"] == "linear" and all(u == "degF" for _, u in pairs):
                    span = f"{pairs[0][0]:g}–{pairs[-1][0]:g} °F"
                    assert span in page.read_text(encoding="utf8")


def test_every_preview_has_the_selected_property_source_and_exact_basis(explorer):
    """A new preview can never present an unavailable property or the wrong donor."""
    from opensolids.units import convert_values

    gallery = explorer["gallery"]
    for p in gallery["profiles"]:
        profile = osl.get(p["name"])
        snap = p["samples"]
        coords = {float(t) for t in snap}
        assert p["initial_K"] in coords and len(coords) == len(snap)
        assert all(set(s["temperatures"]) <= coords for s in p["series"])
        assert {k for sample in snap.values() for k in sample} == set(p["properties"])
        for t, sample in snap.items():
            estimates = profile.at(float(t))
            assert set(sample) == set(estimates) and estimates
            for key, (value, i, method, basis) in sample.items():
                trace = estimates[key]
                s = p["series"][i]
                assert (
                    s["key"] == key
                    and trace.source.identifier == s["source"]["identifier"]
                )
                assert trace.source.condition == s["source"]["condition"]
                assert trace.proxy == s["proxy"] and trace.revision == s["revision"]
                assert trace.method == method and list(trace.basis_K) == basis
                target_unit = gallery["units"][key][1]
                expected = convert_values(trace.value, trace.units, target_unit)
                # Browser previews round to nine significant digits.
                assert value == pytest.approx(float(expected), rel=5.1e-9, abs=0)


def test_related_profiles_keep_the_same_preview_temperature_where_supported(explorer):
    gallery = explorer["gallery"]
    profiles = {p["name"]: p for p in gallery["profiles"]}
    for p in profiles.values():
        model = osl.get(p["name"])
        for other in p["related"]:
            for t in profiles[other]["samples"].keys() - p["samples"].keys():
                assert not model.at(float(t)), (p["name"], other, t)


def test_profile_charts_mark_points_without_joining_isolated_tests(explorer):
    from xml.etree import ElementTree as ET

    from opensolids.units import convert_values

    charts = MATERIALS / "profiles/plots"
    expected = set()
    gallery = explorer["gallery"]
    for p in gallery["profiles"]:
        count = 0
        lines = 0
        for s in p["series"]:
            points = s["points"]
            table = s["temperatures"]
            target = gallery["units"][s["key"]][1]
            if not table:
                assert s["method"] == "nominal" and not points
                assert s["nominal"] == pytest.approx(
                    float(convert_values(s["values"][0], s["unit"], target)),
                    rel=5.1e-9,
                    abs=0,
                )
                continue
            assert s["nominal"] is None
            temperatures = [t for t, _ in points]
            assert temperatures == sorted(set(temperatures))
            assert (temperatures[0], temperatures[-1]) == (table[0], table[-1])
            if s["method"] in ("linear", "point", "secant"):
                assert temperatures == table
                assert [v for _, v in points] == pytest.approx(
                    convert_values(s["values"], s["unit"], target), rel=5.1e-9, abs=0
                )
                count += len(table)
            if s["method"] == "secant":
                # The displayed curve follows the interpolated CTE, with
                # separate symbols only at the original 16 endpoints.
                series = s["line_points"]
                coords = [point[0] for point in series]
                assert set(table) < set(coords) and coords == sorted(set(coords))
                profile = osl.get(p["name"])
                expected_strain = profile.eps_th(
                    coords, units=target, source=s["source"]["identifier"]
                )
                assert [point[1] for point in series] == pytest.approx(
                    expected_strain, rel=5.1e-9
                )
            else:
                assert "line_points" not in s
            if s["method"] != "point":
                lines += 1
            if s["key"] in ("sigma_y", "sigma_uts"):
                assert s["method"] == "point"
        if not count and not lines:
            continue
        file = charts / (p["slug"] + ".svg")
        expected.add(file)
        svg = ET.fromstring(file.read_bytes())
        assert svg.tag == "{http://www.w3.org/2000/svg}svg"
        assert p["name"] in svg.find("{*}title").text
        assert len(svg.findall(".//{*}circle")) == count
        assert len(svg.findall('.//{*}path[@fill="none"]')) == lines
        for node in svg.iter():
            assert node.tag.rsplit("}", 1)[-1] in {
                "svg",
                "title",
                "desc",
                "rect",
                "g",
                "text",
                "path",
                "circle",
            }
            assert all(
                not k.lower().startswith("on") and "href" not in k and "url(" not in v
                for k, v in node.attrib.items()
            )
            assert not re.search(r"\b(?:NaN|Infinity)\b", node.get("d", ""))
    assert set(charts.glob("*.svg")) == expected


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


def test_gallery_surface_links_are_local_and_distinct():
    page = (MATERIALS / "profiles/README.md").read_text(encoding="utf8")
    cards = re.findall(
        r"\[!\[Open (.*?) plots and sources\]\(([^)]+)\)\]\(([^)]+)\)", page
    )
    assert {title for title, _, _ in cards} == {
        p["name"]
        for p in json.loads((MATERIALS / "profiles.json").read_bytes())["profiles"]
        if not p["variant_of"]
    }
    hashes = set()
    for name, path, url in cards:
        dest = MATERIALS / "profiles" / url
        assert f"# {name}\n" in dest.read_text(encoding="utf8")
        tile = (MATERIALS / "profiles" / path).resolve()
        assert tile.parent == MATERIALS.parent / "docs/assets/materials"
        raw = tile.read_bytes()
        assert raw.startswith(b"\xff\xd8") and raw.endswith(b"\xff\xd9")
        hashes.add(sha256(raw).digest())
    assert len(hashes) == len(cards) == 18


def test_field_guide_connections(explorer):
    """The home page, gallery and source table agree on each navigation target."""
    home = (MATERIALS.parent / "README.md").read_text(encoding="utf8")
    folder = MATERIALS / "profiles"
    gallery = (folder / "README.md").read_text(encoding="utf8")
    for p in explorer["gallery"]["profiles"]:
        path = p["slug"] + ".md"
        assert f"](materials/profiles/{path})" in home
        assert f"]({path})" in gallery
        body = (folder / path).read_text(encoding="utf8")
        assert ("[Plots](#temperature-plots)" in body) == any(
            s["points"] for s in p["series"]
        )
        for i, s in enumerate(p["series"], 1):
            target = f'<a name="s{i:02d}"></a>'
            (row,) = (line for line in body.splitlines() if target in line)
            assert f"**S{i:02d}** · `{s['key']}`" in row
            assert f"]({s['source']['url']})" in row
        for ref in osl.search(family=p["family"]):
            assert f"[{ref.id}](../material_sources.md#record-{ref.id})" in body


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


def test_property_directory_keeps_temperatures_and_basis(explorer):
    gallery = explorer["gallery"]
    guide = (MATERIALS / "profiles/properties.md").read_text(encoding="utf8")
    profiles = {p["slug"]: p for p in gallery["profiles"]}
    properties = {labels[0]: key for key, labels in gallery["units"].items()}
    pairs = []
    for section in guide.split("\n## ")[1:]:
        heading, _, rows = section.partition("\n")
        key = properties[heading]
        unit = gallery["units"][key][2] or "dimensionless"
        assert f"`{key}` · {unit}" in rows
        for line in rows.splitlines():
            if not line.startswith("| ") or "**[" not in line:
                continue
            _, value, detail, _ = (col.strip() for col in line.split("|"))
            slug = re.match(r"\*\*\[.+?\]\(([\w-]+)\.md\)\*\*", detail)[1]
            p = profiles[slug]
            pairs.append((slug, key))
            sample = p["samples"].get("298.15", {}).get(key)
            if sample is None:
                assert value == "—"
                assert f"({slug}.md#temperature-plots)" in detail
                t = min(
                    (t for t, v in p["samples"].items() if key in v),
                    key=lambda t: abs(float(t) - 298.15),
                )
                assert f"Preview at {float(t) - 273.15:g} °C" in detail
                sample = p["samples"][t][key]
            else:
                if p["series"][sample[1]]["source"]["identifier"] == "lt-weiss":
                    assert key == "eps_th" and value == "≈ 97.8"
                    assert (
                        sample[0] == pytest.approx(97.8) and "290 K reference" in detail
                    )
                else:
                    assert float(value) == pytest.approx(sample[0], rel=5.01e-6, abs=0)
                assert "Preview at" not in detail
            series = p["series"][sample[1]]
            assert ("**Proxy**" in detail) == bool(series["proxy"])
            assert f"({slug}.md#s{sample[1] + 1:02d})" in detail
    assert sorted(pairs) == sorted(
        (slug, k) for slug, p in profiles.items() for k in p["properties"]
    )


def test_comparison_gaps_match_python(explorer):
    gallery = explorer["gallery"]
    grid = gallery["comparison_K"]
    assert grid == sorted(set(grid))
    assert gallery["default_K"] == 298.15 and 298.15 in grid
    for p in gallery["profiles"]:
        model = osl.get(p["name"])
        samples = {float(t): set(row) for t, row in p["samples"].items()}
        for t in grid:
            assert set(model.available_properties(t)) == samples.get(t, set()), (
                p["name"],
                t,
            )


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
    for p in explorer["gallery"]["profiles"]:
        for s in p["series"]:
            if s["method"] == "equation":
                plot = rendered[s["material_ids"][0], s["key"]]
                assert s["points"] == plot["points"] and s["breaks"] == plot["breaks"]
            elif (
                s["method"] == "handbook"
                and s["source"]["identifier"] == "snp-718"
                and s["key"] == "rho"
            ):
                (boundary,) = s["breaks"]
                assert s["points"][boundary - 1][0] == 294
                assert s["points"][boundary][0] == math.nextafter(294, math.inf)
            else:
                assert not s["breaks"]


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
    for p in explorer["gallery"]["profiles"]:
        url = osl.explore(p["name"], open_browser=False)
        assert url == path.as_uri() + "#material/" + p["slug"]
    assert not list(tmp_path.iterdir())


def test_explorer_opens_bundled_references_by_family_and_record(explorer):
    from urllib.parse import parse_qsl

    def target(name):
        url = urlsplit(osl.explore(name, open_browser=False))
        assert url.scheme == "file" and url.fragment.startswith("data?")
        return dict(parse_qsl(url.fragment[5:]))

    for group in explorer["gallery"]["reference_only"]:
        expected = {"family": group["family"], "kind": "reference"}
        assert target(group["family"]) == expected
        for record in group["records"]:
            actual = target(record["id"])
            if record["id"].lower() == group["family"].lower():
                assert actual == expected
            else:
                assert actual == dict(expected, term=record["id"])
            for alias in record["aliases"]:
                assert target(alias) == actual
    assert target("17-4") == target("17-4, H1150")
    assert target("ofhc RRR 300")["term"] == "ofhc-rrr300"
    assert target("OFHC RRR50")["term"] == "ofhc-rrr50"
    assert target("Oxygen-free copper RRR 500")["term"] == "ofhc-rrr500"
    assert target("cucrzr-lpbf-dat-zheng")["term"] == "cucrzr-lpbf-dat-zheng"
    for name in ("Haynes", "OFHC RRR 999", "17-4?term=foo", "X", "316 AM"):
        with pytest.raises(osl.MaterialUnavailableError):
            osl.explore(name, open_browser=False)


def test_explorer_open_resolves_aliases_and_never_accepts_arbitrary_urls(monkeypatch):
    launches = []

    def observe(url, new):
        launches.append((url, new))
        return True

    monkeypatch.setattr("webbrowser.open", observe)
    url = osl.explore("3D printed 6061")
    assert launches == [(url, 2)]
    assert url.startswith("file:") and url.endswith("explorer.html#material/6061-am")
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


def test_source_previews_match_individual_lookups(explorer):
    gallery = explorer["gallery"]
    total = others = 0
    for profile in gallery["profiles"]:
        m = osl.get(profile["name"])
        for s in profile["series"]:
            key = s["key"]
            chosen = s["source"]["identifier"]
            assert s["readings"].keys() <= profile["samples"].keys()
            for t, rows in profile["samples"].items():
                if key not in rows:
                    assert t not in s["readings"]
                    continue
                if t not in s["readings"]:
                    with pytest.raises(osl.NoEstimateError):
                        m.estimate(key, float(t), source=chosen)
                    continue
                value, method, basis = s["readings"][t]
                trace = m.estimate(
                    key, float(t), units=gallery["units"][key][1], source=chosen
                )
                assert list(trace.basis_K) == basis
                assert value == pytest.approx(trace.value, rel=5.1e-9, abs=0)
                assert method == trace.method and trace.series_number == s["number"] + 1
                total += 1
                others += rows[key][1] != s["number"]
    assert (total, others) == (11001, 2176)
