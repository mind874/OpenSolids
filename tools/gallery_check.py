"""Test the offline material gallery in a local Chromium browser. Optionally capture GitHub tiles."""

from __future__ import annotations

import argparse
import ast
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

from catalog_explorer import OUTPUT, ROOT, render
from explorer_check import require
from profile_catalog import TILES, interactive

import opensolids as osl


def tiles(page):
    dest = ROOT / "docs/assets/materials"
    page.evaluate("""() => {
      const swatch=document.createElement("div");
      swatch.id="tile";
      swatch.className="swatch";
      Object.assign(swatch.style,{width:"378px",height:"121px"});
      document.body.prepend(swatch);
    }""")
    tile = page.locator("#tile")
    page.click('[data-branch="all"]')
    parents = [p for p in interactive()["profiles"] if not p["variant_of"]]
    by_surface = {p["surface"]: p["name"] for p in parents}
    require(len(by_surface) == len(parents) == len(TILES), "Duplicated surface")
    for i, name in enumerate(TILES):
        sample = page.locator(f'[data-profile="{by_surface[i]}"] .swatch')
        tile.evaluate(
            """(el,style)=>{el.style.cssText=style+";width:378px;height:121px";}""",
            sample.get_attribute("style"),
        )
        tile.screenshot(
            type="jpeg", quality=91, path=dest / f"{name}.jpg", animations="disabled"
        )
    tile.evaluate("el=>el.remove()")
    page.click('[data-branch="AM"]')
    print(f"Captured {len(TILES)} surface tiles for GitHub")


def check_reference_links(page):
    """Every public reference ID opens its own records or a named profile."""
    # Source runs and installed wheels have different file locations.
    # Verify both copies, then exercise every fragment on the same offline page.
    from opensolids._explorer import verified_explorer

    bundled, _ = verified_explorer()
    require(bundled.read_bytes() == OUTPUT.read_bytes(), "Installed explorer differs")

    def local_url(name):
        url = urlsplit(osl.explore(name, open_browser=False))
        require(
            url._replace(fragment="").geturl() == bundled.as_uri(),
            "Unexpected base URL",
        )
        return OUTPUT.as_uri() + "#" + url.fragment

    refs = osl.search()
    for record in refs:
        url = local_url(record.id)
        if "#material/" in url:
            require(record.family == osl.get(record.id).family, f"Profile {record.id}")
            continue
        page.goto(url)
        page.wait_for_selector("#lookupView #series button")
        presented = set(page.locator("#series button small").all_inner_texts())
        ids = {label.split(" / ")[-1] for label in presented}
        expected = {record.id}
        if record.id == record.family.casefold():
            expected = {r.id for r in refs if r.family == record.family}
        require(ids == expected, f"Reference target {record.id} showed {ids}")
    for entry in interactive()["reference_only"]:
        page.goto(local_url(entry["family"]))
        page.wait_for_selector("#lookupView #series button")
        labels = page.locator("#series button small").all_inner_texts()
        require(
            {s.split(" / ")[-1] for s in labels} == {r["id"] for r in entry["records"]},
            f"Reference family {entry['family']}",
        )
    return len(refs)


def matches_reading(text, value, symbol, identifier):
    """Enforce the approximation sign and rounding precision of a plotted source."""
    chart = identifier == "lt-weiss" and value != 0
    if text.startswith("≈ ") != chart:
        return False
    number, _, unit = text.removeprefix("≈ ").partition(" ")
    if unit != symbol:
        return False
    if chart:
        step = 10 ** (math.floor(math.log10(abs(value))) - 2)
        return abs(float(number) - value) <= 0.5001 * step and float(number) == float(
            f"{float(number):.3g}"
        )
    return math.isclose(float(number), value, rel_tol=5.01e-6)


def check_guide(page):
    """Keep every shelf reading, saved filter and condition link usable offline."""
    page.set_viewport_size({"width": 1350, "height": 880})
    page.click("#home")
    gallery = interactive()
    profiles = gallery["profiles"]
    require(
        page.get_by_role("button", name=f"OpenSolids home v{osl.__version__}").count()
        == 1,
        "Home button name must include the displayed version",
    )
    for branch in ("AM", "stock", "all"):
        page.click(f'[data-branch="{branch}"]')
        shown = page.locator("[data-profile]").evaluate_all(
            "items=>items.map(a=>a.dataset.profile)"
        )
        expected = [
            p["name"] for p in profiles if branch == "all" or p["process"] == branch
        ]
        require(sorted(shown) == sorted(expected), f"Missing treatments in {branch}")
    page.click('[data-branch="AM"]')
    page.click('.treatments [data-profile="A6061-RAM2 T6"]')
    require(
        page.inner_text("#profileName") == "A6061-RAM2 T6"
        and page.is_visible(".no-curve"),
        "Wrong treatment",
    )
    page.go_back()
    page.wait_for_selector(".metal-card")
    page.click('[data-branch="all"]')
    for key, (_, _, symbol) in gallery["units"].items():
        page.select_option("#shelfProperty", key)
        cards = page.locator(".metal-card").evaluate_all("""items=>items.map(card=>({
            name:card.dataset.profile,reading:card.querySelector(".card-reading strong")?.textContent,
            gap:!!card.querySelector(".card-reading.gap"),proxy:!!card.querySelector(".proxy")
        }))""")
        matches = [p for p in profiles if key in p["properties"]]
        for p, card in zip(matches, cards, strict=True):
            context = f"{p['name']} / {key}"
            sample = p["samples"].get("298.15", {}).get(key)
            require(
                card["name"] == p["name"] and card["gap"] == (sample is None), context
            )
            if sample:
                selected = p["series"][sample[1]]
                require(
                    matches_reading(
                        card["reading"],
                        sample[0],
                        symbol,
                        selected["source"]["identifier"],
                    )
                    and card["proxy"] == bool(selected["proxy"]),
                    context,
                )
        offered = page.locator("[data-reference]").evaluate_all(
            "items=>items.map(b=>b.dataset.reference)"
        )
        require(
            offered
            == [
                f["family"]
                for f in gallery["reference_only"]
                if any(key in r["properties"] for r in f["records"])
            ],
            f"Unexpected reference {key}",
        )
    page.select_option("#shelfProperty", "alpha_mean")
    require(page.is_visible("#nearestComparison"), "Missing alternative temperature")
    page.click("#nearestComparison")
    require(
        page.input_value("#shelfTemperature") == "373.15"
        and "11 of 13" in page.inner_text("#comparisonCount"),
        "Mean expansion comparison",
    )
    page.select_option("#shelfProperty", "k")
    page.select_option("#shelfTemperature", "77")
    page.click('[data-profile="CuCrZr AM"]')
    require(
        page.input_value("#sampleT") == "77"
        and "258.3" in page.inner_text("#propertyHeading")
        and "Proxy" not in page.inner_text("#propertyHeading")
        and "derived" in page.inner_text("#traceCard")
        and "CuCr1Zr, direct aged" in page.inner_text("#traceCard")
        and 'estimate("k", 77,' in page.inner_text("#quickSnippet"),
        "Missing printed conductivity at 77 K",
    )
    page.select_option("#sampleT", "5")
    require(
        "27.6" in page.inner_text("#propertyHeading")
        and "Proxy" in page.inner_text("#propertyHeading")
        and "chart estimate" in page.inner_text("#traceCard")
        and "CuCrZr-X" in page.inner_text("#traceCard"),
        "Missing cryogenic sheet proxy at 5 K",
    )
    page.select_option("#sampleT", "77")
    page.click('[data-prop="cp"]')
    require(
        page.input_value("#sampleT") == "77"
        and "No estimate" in page.inner_text("#propertyHeading")
        and "metal.at(77)" in page.inner_text("#quickSnippet")
        and page.is_visible("#traceCard.gap button"),
        "Gap changed to a reading at another temperature",
    )
    page.click('[data-prop="k"]')
    page.click("#nextProfile")
    require(
        page.inner_text("#profileName") == "Inconel 718 AM"
        and page.input_value("#sampleT") == "77",
        "Lost cryogenic comparison",
    )
    page.click("#prevProfile")
    require(
        page.inner_text("#profileName") == "CuCrZr AM"
        and page.input_value("#sampleT") == "77",
        "Previous profile",
    )
    page.click("#backShelf")
    page.keyboard.press("/")
    require(
        page.locator("#profileSearch").evaluate("e=>e===document.activeElement"),
        "Search shortcut",
    )
    page.fill("#profileSearch", "6061")
    page.reload()
    require(
        page.input_value("#profileSearch") == "6061"
        and page.input_value("#shelfProperty") == "k"
        and page.input_value("#shelfTemperature") == "77",
        "Bookmark lost comparison",
    )
    page.click('[data-profile="6061 AM"]')
    require(
        page.input_value("#sampleT") == "77"
        and page.input_value("#smallProperty") == "k",
        "Incorrect comparison drilldown",
    )
    page.click("#graphKey [data-graph-source='1']")
    require(
        page.locator("#source-1").evaluate(
            "el=>el.open && el.contains(document.activeElement)"
        ),
        "Legend did not reveal data",
    )
    page.go_back()
    page.wait_for_selector(".metal-card")
    require(
        page.input_value("#profileSearch") == "6061"
        and page.input_value("#shelfTemperature") == "77",
        "Lost search after Back",
    )
    page.fill("#profileSearch", "OFHC RRR 500")
    page.press("#profileSearch", "Enter")
    require(
        page.input_value("#property") == "k"
        and page.inner_text("#detail .id") == "ofhc-rrr500",
        "Dropped property on exact search",
    )
    page.goto(OUTPUT.as_uri() + "#all?property=k&K=300.000000000000001")
    page.wait_for_selector("#shelfChange")
    require(
        "unavailable" in page.inner_text("#shelfChange")
        and page.input_value("#shelfTemperature") == "298.15",
        "Silently rounded shelf temperature",
    )
    page.goto(OUTPUT.as_uri() + "#all?property=sigma_uts")
    for width in (1200, 1024, 861, 801, 800, 760, 620, 521, 440, 390, 360, 320):
        page.set_viewport_size({"width": width, "height": 820})
        require(
            page.evaluate("""() => {
                const box = s => document.querySelector(s).getBoundingClientRect();
                const mark = box('.brand #wordmark'), frame = box('.brand svg');
                const credits = box('#showCredits'), stripes = box('.stripes');
                return mark.width > 0 && mark.height > 0
                    && mark.left >= frame.left && mark.top >= frame.top
                    && mark.right <= frame.right && mark.bottom <= frame.bottom
                    && box('#home').right < credits.left && credits.right < stripes.left
                    && stripes.width > 0 && stripes.right <= innerWidth;
            }"""),
            f"Clipped wordmark or crowded navigation at {width}",
        )
        require(
            page.evaluate("document.documentElement.scrollWidth<=innerWidth"),
            f"Comparison overflow at {width}",
        )
    page.click("#home")


def check_flow(page, shots):
    def capture(name):
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.screenshot(
                path=shots / f"{name}.png", full_page=True, animations="disabled"
            )

    cards = page.locator(".metal-card")
    require(
        cards.count() == 9 and "CuCrZr" in cards.first.inner_text(),
        "Default additive search",
    )
    capture("additive")
    extra = page.locator("[data-reference]")
    require(extra.count() == 8, "Missing additive records")
    page.click("#moreMetals summary")
    capture("more-metals")
    page.click('[data-branch="stock"]')
    require(extra.count() == 2, "Wrought reference links")
    page.click('[data-branch="all"]')
    require(extra.count() == 10, "Missing exact families")
    for query, family, count, match in (
        ("17-4", "17-4, H1150", 1, "17-4-h1150-ded-bhandari"),
        ("Haynes 230 AM", "Haynes 230", 2, None),
        ("Haynes 230", "Haynes 230", 3, None),
        ("stock Haynes 230", "Haynes 230", 1, "haynes-230-wrought-bhandari"),
        ("OFHC RRR 300", "OFHC", 1, "ofhc-rrr300"),
        ("ofhc-rrr50", "OFHC", 1, "ofhc-rrr50"),
        ("RRR 50", "OFHC", 1, "ofhc-rrr50"),
        ("Oxygen-Free Copper RRR 500", "OFHC", 1, "ofhc-rrr500"),
        ("OFHC RRR 1", "OFHC", 2, None),
    ):
        page.fill("#profileSearch", query)
        require(
            extra.count() == 1 and cards.count() == 0 and extra.first.is_visible(),
            f"Unclear exact match {query}",
        )
        page.click(f'[data-reference="{family}"]')
        require(
            page.locator("[data-series]").count() == count, f"Dataset count {query}"
        )
        if match:
            require(page.inner_text("#detail .id") == match, f"Wrong exact ID {query}")
        page.click("#galleryTab")
    page.click('[data-branch="AM"]')
    page.goto(OUTPUT.as_uri() + "#material/retired-grade")
    page.wait_for_selector("#shelfChange")
    require(
        "unavailable" in page.inner_text("#shelfChange")
        and not page.is_visible("#profileName"),
        "Unrecognized profile link",
    )
    page.goto(OUTPUT.as_uri() + "#material/6061-am?K=300.000000000000001&scale=unknown")
    page.wait_for_selector("#previewChange")
    require(
        "Unrecognized scale" in page.inner_text("#previewChange")
        and "No preview" in page.inner_text("#previewChange")
        and page.input_value("#sampleT") == "298.15",
        "Silently rounded preview parameter",
    )
    page.click("#backShelf")
    require(not page.is_visible("#shelfChange"), "Stale unavailable profile warning")
    page.click('[data-branch="stock"]')
    require(
        cards.count() == 9 and "C10100" in page.inner_text("#metalCards"), "Stock view"
    )
    capture("stock")
    page.fill("#profileSearch", "6061")
    require(
        cards.count() == 7 and "A6061-RAM2" in page.inner_text("#metalCards"),
        "Cross-route search",
    )
    for query, target in (
        ("3D printed 6061", "6061 AM"),
        ("AM SS 316L", "SS316L AM"),
        ("machined copper", "C11000"),
        ("aluminium", "A6061-RAM2"),
        ("stock AL 6061 T6511", "6061-T6511"),
        ("conventional AL 6061 T6511", "6061-T6511"),
        ("IN 718 additively manufactured", "Inconel 718 AM"),
        ("copper", "GRCop-42 AM"),
    ):
        page.fill("#profileSearch", query)
        require(
            page.locator(f'[data-profile="{target}"]').count() == 1,
            f"Missing alias {query}",
        )
    for query, process in (("AM", "AM"), ("printed", "AM"), ("wrought", "stock")):
        page.fill("#profileSearch", query)
        require(
            cards.count()
            == sum(p["process"] == process for p in interactive()["profiles"]),
            f"Process {query}",
        )
    page.fill("#profileSearch", "<script>alert(1)</script>")
    require(
        cards.count() == 0 and page.locator("#metalCards script").count() == 0,
        "Unsafe search",
    )
    page.fill("#profileSearch", "6061 AM")
    page.click('[data-profile="6061 AM"]')
    require(
        "Proxy" in page.inner_text("#propertyHeading")
        and "T6" in page.inner_text("#traceCard")
        and "published fit" in page.inner_text("#traceCard"),
        "Undisclosed stock proxy",
    )
    capture("6061-am")
    page.click("#profileCompare summary")
    rows = page.locator(".comparison-row")
    require(
        rows.count() == 7
        and "Proxy" in rows.first.inner_text()
        and "Property unavailable" in page.inner_text("#compareRows")
        and "188" in page.inner_text("#compareRows"),
        "Related profiles missing values, proxy labels or gaps",
    )
    capture("comparison")
    page.click('[data-compare="6061-T6"]')
    require(
        page.input_value("#sampleT") == "298.15"
        and page.inner_text("#profileName") == "6061-T6"
        and not rows.first.locator(".proxy").count(),
        "Comparison changed temperature or source label",
    )
    page.click('[data-compare="6061 AM"]')
    page.click("#profileCompare summary")
    page.click('[data-prop="rho"]')
    require(
        "Room estimate" in page.inner_text("#propertyHeading")
        and "LPBF" in page.inner_text("#traceCard"),
        "Nominal density",
    )
    page.click('[data-prop="k"]')
    page.select_option("#sampleT", "300")
    page.select_option("#profileScale", "degF")
    require(
        "80.33 °F" in page.inner_text("#propertyHeading")
        and 'estimate("k", 300,' in page.inner_text("#quickSnippet"),
        "Incorrect scale",
    )
    page.click("#traceCard button")
    page.click("#datasets details[open] button[data-inspect]")
    require(
        "al-6061-t6" in page.inner_text("#snippet")
        and 'Quantity(300, "K")' in page.inner_text("#snippet"),
        "Missing NIST source or temperature",
    )
    page.go_back()
    require(
        page.input_value("#sampleT") == "300"
        and page.input_value("#profileScale") == "degF",
        "Lost profile state",
    )
    page.reload()
    require(
        page.input_value("#sampleT") == "300"
        and page.input_value("#profileScale") == "degF",
        "Deep link did not reload",
    )
    page.select_option("#profileScale", "K")
    page.select_option("#sampleT", "500")
    page.select_option("#relatedProfile", "6061-T6")
    require(
        page.input_value("#sampleT") == "500" and not page.is_visible("#previewChange"),
        "Dropped a supported preview temperature",
    )
    page.select_option("#relatedProfile", "A6061-RAM2 as-built")
    message = page.inner_text("#previewChange")
    require(
        "No preview at 500 K. Showing 298.15 K." in message
        and "Thermal conductivity is unavailable" in message
        and page.input_value("#smallProperty") == "E"
        and 'estimate("E", 298.15,' in page.inner_text("#quickSnippet"),
        "Silently changed property or temperature",
    )
    page.select_option("#profileScale", "degC")
    require(not page.is_visible("#previewChange"), "Stale change message")
    page.select_option("#relatedProfile", "A6061-RAM2")
    page.click('[data-prop="k"]')
    page.select_option("#sampleT", "298.15")
    require(
        "188" in page.inner_text("#propertyHeading")
        and "T62" in page.inner_text("#traceCard"),
        "Modified alloy collapsed",
    )
    capture("ram2")
    page.select_option("#relatedProfile", "A6061-RAM2 T6")
    require(
        page.locator(".no-curve").count() == 1
        and "162" in page.inner_text("#propertyHeading"),
        "Fictitious temperature",
    )
    page.click("#backShelf")
    page.click('[data-branch="AM"]')
    page.click('.treatments [data-profile="Inconel 718 LPBF aged"]')
    require(
        page.input_value("#sampleT") == "77"
        and "6.04" in page.inner_text("#propertyHeading")
        and "digitized" in page.inner_text("#traceCard")
        and "Proxy" not in page.inner_text("#traceCard"),
        "Printed 718 chart input at 77 K",
    )
    page.select_option("#profileScale", "K")
    page.click('[data-prop="eps_th"]')
    require("290 K" in page.inner_text("#traceCard"), "Missing strain reference")
    page.select_option("#profileScale", "degC")
    page.click("#backShelf")
    page.click('[data-profile="Inconel 718 AM"]')
    page.click('[data-prop="eps_th"]')
    require(
        "Weiss" in page.inner_text("#traceCard")
        and "N107718" in page.locator("#datasets").text_content()
        and "N07718" in page.locator("#datasets").text_content(),
        "Missing 718 designation clarification",
    )
    page.click('[data-prop="k"]')
    page.select_option("#sampleT", "473.15")
    capture("in718")
    page.click('[data-prop="sigma_y"]')
    require("No estimate" in page.inner_text("#propertyHeading"), "Invented yield data")
    page.click("#traceCard button")
    require(
        "No estimate" not in page.inner_text("#propertyHeading"),
        "Failed nearest selection",
    )
    page.click("#familyBrowser")
    require(
        page.input_value("#family") == "IN718"
        and page.locator("[data-series]").count() > 0,
        "Family lookup",
    )
    page.click("#galleryTab")
    page.click('[data-branch="AM"]')
    page.click('[data-profile="GRCop-42 AM"]')
    page.select_option("#sampleT", "373.15")
    source = page.locator("#datasets details[open]")
    require(
        "373.15" in page.inner_text("#quickSnippet")
        and "100 °C" in source.locator("option").first.inner_text(),
        "Incorrect grouped record",
    )
    selected = source.locator("select").input_value()
    source.locator("[data-inspect]").click()
    require(selected in page.inner_text("#snippet"), "Grouped record inspection")
    page.go_back()
    # Cryogenic samples keep their method and exact test temperature in both views.
    page.goto(
        OUTPUT.as_uri() + "#material/inconel-718?property=nu_dynamic&K=77&scale=K"
    )
    page.wait_for_selector("#datasets details[open] select")
    source = page.locator("#datasets details[open]")
    require(
        "0.2969" in page.inner_text("#propertyHeading")
        and "digitized fit" in page.inner_text("#traceCard")
        and "dynamic ultrasonic" in page.inner_text("#traceCard"),
        "Missing dynamic 718 provenance",
    )
    uid = source.locator("select").input_value()
    source.locator("[data-inspect]").click()
    require(uid in page.inner_text("#snippet"), "Ultrasonic Poisson ratio record")
    page.goto(
        OUTPUT.as_uri() + "#material/inconel-718-am?property=sigma_y&K=77&scale=K"
    )
    require(
        page.input_value("#sampleT") == "77"
        and "No estimate" in page.inner_text("#propertyHeading"),
        "A nearby tensile test was treated as an exact match",
    )
    page.select_option("#sampleT", "78.15")
    require(
        "LP-DED" in page.inner_text("#traceCard")
        and "Chart reading" in page.inner_text("#propertyHeading")
        and "78.15" in page.inner_text("#quickSnippet"),
        "Missing LP-DED test or chart warning",
    )
    # Alternative sources need their own exact row or pair of bracketing rows.
    page.goto(OUTPUT.as_uri() + "#material/inconel-718-am?K=373.15&scale=degC")
    alternate = page.locator("#datasets details").filter(
        has_text="curated-public-src:bhandari"
    )
    alternate.locator("summary").click()
    basis = "68d35925e26256f1ad393d1c"
    require(
        alternate.locator("select").input_value() == basis,
        "Alternative study at 100 °C",
    )
    alternate.locator("[data-inspect]").click()
    require(basis in page.inner_text("#snippet"), "Alternative inspection temperature")
    page.go_back()
    page.select_option("#sampleT", "400")
    alternate.locator("summary").click()
    require(
        alternate.locator("option").evaluate_all(
            "options => options.slice(0,2).map(o => o.value)"
        )
        == [basis, "c09707b6a13ab156efc57fef"],
        "Interpolated alternative basis",
    )
    # Keep the user's clipboard untouched and verify the exact copied string.
    page.evaluate("""() => Object.defineProperty(navigator,'clipboard',{configurable:true,
           value:{writeText:async value=>{window.captured=value;}}}) && true""")
    page.click("#copyQuick")
    require(
        page.evaluate("window.captured") == page.text_content("#quickSnippet"),
        "Incorrect clipboard data",
    )
    require("copied" in page.inner_text("#feedback").lower(), "Copy feedback")
    page.goto(OUTPUT.as_uri() + "#material/grcop-42-am?property=eps_th&K=500&scale=K")
    trace = page.inner_text("#traceCard")
    require(
        "Mean expansion interpolated" in trace
        and "293.15 K" in trace
        and "derived" in trace
        and "From mean expansion" in page.inner_text("#propertyHeading")
        and page.locator("#graph circle title").count() == 16
        and page.locator('#graph path[stroke-linejoin="round"]')
        .first.get_attribute("d")
        .count("L")
        >= 150,
        "Thermal strain curve, endpoints or reference temperature",
    )
    page.click('[data-prop="diffusivity"]')
    require(
        "digitized" in page.inner_text("#traceCard")
        and "±0.4" in page.inner_text("#traceCard")
        and page.locator("#graph circle title").count() == 8,
        "GRCop chart precision",
    )
    page.goto(
        OUTPUT.as_uri() + "#material/ss316l-am?property=diffusivity&K=333.35&scale=degC"
    )
    require(
        "LP-DED" in page.inner_text("#traceCard")
        and "60.2 °C" in page.inner_text("#traceCard")
        and "three measured entries" in page.inner_text("#traceCard")
        and page.locator("#graph circle title").count() == 3,
        "Incorrect 316L build or temperature",
    )
    page.select_option("#sampleT", "500")
    require(
        "No estimate" in page.inner_text("#propertyHeading"),
        "Unsupported 316L diffusivity",
    )
    page.goto(OUTPUT.as_uri() + "#material/6061-am?property=k&K=300&scale=K")
    page.wait_for_selector("#source-9")
    require(
        "155.319" in page.inner_text("#source-1 .series-reading")
        and "163.402" in page.inner_text("#source-9 .series-reading"),
        "Overlapping data sources at 300 K",
    )
    page.click("#source-9 summary")
    page.click("#source-9 [data-code]")
    page.click("#source-9 [data-copy-source]")
    pinned = page.text_content("#use-9 pre")
    require(
        page.evaluate("window.captured") == pinned and 'source="rong-6061"' in pinned,
        "Missing source restriction on copy",
    )
    capture("source-choice")
    page.click("#source-9 [data-code]")
    require(not page.is_visible("#use-9 pre"), "Dataset code collapse")
    page.select_option("#sampleT", "500")
    require(
        "No estimate at 500 K" in page.inner_text("#source-1 summary")
        and not page.locator("#source-1 [data-code]").count(),
        "Unavailable source offered a result",
    )
    page.click("#source-1 summary")
    page.click("#source-1 [data-near]")
    require(
        page.input_value("#sampleT") == "300"
        and page.is_visible("#source-1 [data-code]"),
        "Jump to a supported source temperature",
    )
    page.evaluate(
        "() => Object.defineProperty(navigator,'clipboard',{value:undefined}) && true"
    )
    page.click("#copyQuick")
    require("selected" in page.inner_text("#feedback").lower(), "Clipboard fallback")
    page.click("#galleryTab")
    for width in (1350, 1100, 1024, 861, 860, 800, 641, 620, 512, 390, 360, 320):
        page.set_viewport_size({"width": width, "height": 820})
        page.click('[data-branch="all"]')
        require(
            page.evaluate("document.documentElement.scrollWidth<=innerWidth"),
            f"Overflow on shelf at {width}",
        )
        if width == 390:
            capture("phone-shelf")
        for name in (
            "Inconel 718 as-deposited",
            "6061 AM",
            "A6061-RAM2",
            "GRCop-42 AM",
        ):
            page.click(f'[data-profile="{name}"]')
            if width <= 860:
                require(
                    page.locator("#smallProperty").is_visible(),
                    "Missing phone property selector",
                )
            require(
                page.evaluate("document.documentElement.scrollWidth<=innerWidth"),
                f"Overflow in {name} at {width}",
            )
            if width == 390 and name == "A6061-RAM2":
                capture("phone-ram2")
            if name == "A6061-RAM2":
                page.click("#profileCompare summary")
                require(
                    page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    and page.locator(".comparison-row").count() == 7,
                    f"Comparison overflow at {width}",
                )
                if width == 390:
                    capture("phone-compare")
                page.click("#profileCompare summary")
            page.click("#backShelf")


def check_profiles(page):
    # Check all dataset links, display units, graph labels, and snippets once per key.
    page.goto(OUTPUT.as_uri() + "#all")
    page.set_viewport_size({"width": 1350, "height": 880})
    page.wait_for_selector(".metal-card")
    count = 0
    gallery = interactive()
    for p in gallery["profiles"]:
        name = p["name"]
        actual = page.evaluate(
            """name => {
          const get=id=>document.getElementById(id);
          const card=[...get('metalCards').querySelectorAll('.metal-card')].find(el=>el.dataset.profile===name);
          card.click();
          const results=[];
          for(const key of [...get("smallProperty").options].map(o=>o.value)){
            get("smallProperty").value=key;
            get("smallProperty").dispatchEvent(new Event("change"));
            const sources=[...get('datasets').querySelectorAll('details')].map(d=>({
                url:d.querySelector('a').getAttribute('href'),
                ids:[...d.querySelectorAll("option")].map(o=>o.value),
                reading:d.querySelector('.series-reading').textContent,
                code:d.querySelector('pre')?.textContent,
                nearest:d.querySelector('[data-near]')?.dataset.k,
                selected:d.querySelector('summary').textContent.includes('Selected')
            }));
            const plot=get("graph").querySelector("svg");
            results.push({
              key, name:get('profileName').textContent, sources,
              code:get('quickSnippet').textContent,
              heading:get('propertyHeading').textContent, trace:get("traceCard").textContent,
              graph:plot?plot.outerHTML:null,
              valid:!(/undefined|NaN|Infinity/.test(get("profileDetail").innerText)),
              choices:[...get("sampleT").options].map(o=>Number(o.value)),
            })
          }
          get("backShelf").click();
          return results;
        }""",
            name,
        )
        for key, r in zip(p["display_order"], actual, strict=True):
            count += 1
            context = f"{name} / {key}"
            require((r["key"], r["name"], r["valid"]) == (key, name, True), context)
            require(
                r["choices"] == sorted(map(float, p["samples"])),
                f"Temperature keys {context}",
            )
            datasets = [s for s in p["series"] if s["key"] == key]
            require(
                bool(r["graph"]) == any(s["points"] for s in datasets),
                f"Plot presence {context}",
            )
            if r["graph"]:
                require(
                    not re.search("undefined|NaN|Infinity", r["graph"]),
                    f"Bad coordinates {context}",
                )
            sample = p["samples"][f"{p['initial_K']:g}"].get(key)
            for data, source in zip(datasets, r["sources"], strict=True):
                require(
                    source["url"] == data["source"]["url"], f"Source link {context}"
                )
                basis = data["readings"].get(f"{p['initial_K']:g}")
                if basis is not None:
                    text = source.get("code", "")
                    require(
                        f'source="{data["source"]["identifier"]}"' in text,
                        f"Wrong dataset {context}",
                    )
                    compile(text, "<dataset>", "exec")
                    require(
                        "No estimate" not in source["reading"],
                        f"Unmarked dataset {context}",
                    )
                else:
                    require(
                        "No estimate" in source["reading"]
                        and source.get("nearest") in data["readings"]
                        and not source.get("code"),
                        f"Missing temperature jump {context}",
                    )
                if basis and data["row_ids"]:
                    anchors = [
                        rid
                        for i, ids in enumerate(data["row_ids"])
                        if not data["temperatures"]
                        or data["temperatures"][i] in basis[2]
                        for rid in ids
                    ]
                    require(
                        anchors and source["ids"][: len(anchors)] == anchors,
                        f"Inspect record does not match the reading {context}",
                    )
                rows = [uid for group in data["row_ids"] for uid in group]
                require(
                    sorted(source["ids"]) == sorted(rows or data["material_ids"]),
                    f"Source records {context}",
                )
                require(
                    source["selected"] == bool(sample and sample[1] == data["number"]),
                    f"Source selection {context}",
                )
            snippet = r["code"]
            require(f'osl.get("{name}")' in snippet, f"Profile lookup {context}")
            compile(snippet, "<browser>", "exec")
            if sample:
                display = gallery["units"][key][1]
                require(
                    f'estimate("{key}", {p["initial_K"]:g}, units="{display}")'
                    in snippet,
                    f"Missing call {context}",
                )
                s = p["series"][sample[1]]
                require(
                    s["source"]["condition"] in r["trace"], f"Test conditions {context}"
                )
                require(
                    ("Proxy" in r["heading"]) == bool(s["proxy"]),
                    f"Proxy label {context}",
                )
            else:
                require(
                    "No estimate" in r["heading"] and "metal.at(" in snippet,
                    f"Gap {context}",
                )
    return count


def check_preview(metal, profile, gallery, row):
    key, t, code, label, proxy, inputs = row
    name = metal.name
    context = f"{name} / {key} / {t} K"
    _, units, symbol = gallery["units"][key]
    start = f"import opensolids as osl\nmetal = osl.get({name!r})\n"

    def same_example(actual, expression):
        return ast.dump(ast.parse(actual)) == ast.dump(ast.parse(start + expression))

    def check_reading(snippet, shown, source=None):
        trace = metal.estimate(key, float(t), units=units, source=source)
        pin = "" if source is None else f", source={source!r}"
        expression = (
            f"result = metal.estimate({key!r}, {t}, units={units!r}{pin})\n"
            "print(result)\nprint(result.source)"
        )
        require(same_example(snippet, expression), f"Python call {context}")
        require(
            matches_reading(shown, trace.value, symbol, trace.source.identifier),
            f"Displayed value or unit {context}",
        )
        return trace

    if label == "No estimate":
        require(
            not inputs
            and not proxy
            and key not in metal.at(float(t))
            and same_example(code, f"print(metal.at({t}))"),
            f"False gap or wrong example {context}",
        )
        return 0
    result = check_reading(code, label)
    require(proxy == bool(result.proxy), f"Proxy label {context}")
    available = [
        s["number"] for s in profile["series"] if s["key"] == key and t in s["readings"]
    ]
    require([r[0] for r in inputs] == available, f"Missing datasets {context}")
    require(
        [i + 1 for i, _, _, active in inputs if active] == [result.series_number],
        f"Selected dataset {context}",
    )
    for i, snippet, shown, active in inputs:
        source = profile["series"][i]["source"]["identifier"]
        pinned = check_reading(snippet, shown, source)
        require(
            pinned.series_number == i + 1 and (not active or result == pinned),
            f"Source mismatch {context} / {source}",
        )
    return len(inputs)


def check_previews(page):
    """Match every rendered example to the Python API without executing page text."""
    page.goto(OUTPUT.as_uri() + "#all")
    page.wait_for_selector(".metal-card")
    cells = readings = gaps = 0
    gallery = interactive()
    for profile in gallery["profiles"]:
        name = profile["name"]
        metal = osl.get(name)
        rows = page.evaluate(
            """name => {
              const el = id => document.getElementById(id);
              const choose = (id,v) => {
                el(id).value = v;
                el(id).dispatchEvent(new Event("change"));
              };
              [...el("metalCards").querySelectorAll(".metal-card")].find(b=>b.dataset.profile===name).click();
              const rows = [];
              for(const key of [...el("smallProperty").options].map(o=>o.value)){
                choose("smallProperty",key);
                for(const t of [...el("sampleT").options].map(o=>o.value)){
                  choose("sampleT",t);
                  const heading = el("propertyHeading");
                  const inputs = [...el("datasets").querySelectorAll("details")]
                    .filter(d=>d.querySelector("pre")).map(d=>[
                      Number(d.querySelector("[data-code]").dataset.code),
                      d.querySelector("pre").textContent,
                      d.querySelector(".series-reading").textContent.split(" at ")[0],
                      d.querySelector("summary").textContent.includes("Selected")
                    ]);
                  rows.push([key,t,el("quickSnippet").textContent,
                      heading.querySelector(".big-value").textContent.trim(),
                      !!heading.querySelector(".proxy"),inputs]);
                }
              }
              el("backShelf").click();
              return rows;
            }""",
            name,
        )
        expected = {
            (key, t) for key in profile["properties"] for t in profile["samples"]
        }
        require(
            {(k, t) for k, t, *_ in rows} == expected and len(rows) == len(expected),
            name,
        )
        for row in rows:
            count = check_preview(metal, profile, gallery, row)
            cells += 1
            gaps += count == 0
            readings += count
    print(
        f"Verified {cells} previews including {gaps} gaps and {readings} dataset calls"
    )


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path, help="Existing Chromium executable")
    parser.add_argument(
        "--shots", type=Path, help="Optional output directory for screenshots"
    )
    parser.add_argument(
        "--tiles", action="store_true", help="Refresh GitHub thumbnail images"
    )
    args = parser.parse_args()
    require(OUTPUT.read_bytes() == render(), "Regenerate the explorer first")
    errors = []
    with sync_playwright() as runner:
        browser = runner.chromium.launch(
            executable_path=str(args.browser) if args.browser else None, headless=True
        )
        try:
            page = browser.new_page(
                viewport={"width": 1350, "height": 900}, offline=True
            )
            page.set_default_timeout(5000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "console",
                lambda e: errors.append(e.text) if e.type == "error" else None,
            )
            page.on(
                "request",
                lambda r: (
                    errors.append(r.url)
                    if r.url.split("#")[0] != OUTPUT.as_uri()
                    else None
                ),
            )
            page.goto(OUTPUT.as_uri())
            page.wait_for_selector(".metal-card")
            if args.tiles:
                tiles(page)
            check_flow(page, args.shots)
            check_guide(page)
            count = check_profiles(page)
            records = check_reference_links(page)
            check_previews(page)
            require(not errors, f"Browser errors or requests {errors}")
            print(
                f"Verified {len(interactive()['profiles'])} profiles, {count} property pages, {records} reference links, 12 viewport widths and offline navigation"
            )
        finally:
            browser.close()


if __name__ == "__main__":
    main()
