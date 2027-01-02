"""Exercise the standalone offline catalog in an existing Chromium installation."""

from __future__ import annotations

import argparse
from filecmp import cmp
from functools import cache
from pathlib import Path

from catalog_explorer import OUTPUT, payload, render

from opensolids._explorer import verified_explorer


def require(ok, message):
    if not ok:
        raise ValueError(message)


@cache
def explorer_url():
    """Check the installed copy against the repository, then browse that copy."""
    path, _ = verified_explorer()
    require(cmp(path, OUTPUT, shallow=False), "Bundled and repository explorers differ")
    return path.as_uri()


def exercise(page, browser_log, network_log, shots):
    page.on("pageerror", lambda error: browser_log.append(str(error)))
    page.on(
        "console",
        lambda msg: browser_log.append(msg.text) if msg.type == "error" else None,
    )
    page.on(
        "request",
        lambda req: network_log.append(req.url) if req.url != explorer_url() else None,
    )
    page.set_default_timeout(5_000)
    page.goto(explorer_url())
    page.click("#matrixTab")
    page.wait_for_selector("#matrix button")
    data = payload()
    labels = page.locator("#property option").all_text_contents()
    require(
        len(labels) == len(set(labels)), "Two properties have the same filter label"
    )
    if shots:
        shots.mkdir(exist_ok=True, parents=True)
        page.screenshot(path=str(shots / "overview.png"), full_page=True)
    actual = page.evaluate("""() => [...document.querySelectorAll('[data-cell]')].map(btn=>{
        btn.click()
        const get=id=>document.getElementById(id)
        const flags=[...document.querySelectorAll('#series .tag')].map(tag=>tag.textContent)
        const details={
            family:get("family").value,route:get("route").value,property:get("property").value,
            status:btn.className,
            label:btn.ariaLabel.startsWith(btn.textContent==="–"?"Missing":btn.textContent),
            count:flags.filter(t=>['Reference','Equation'].includes(t)).length,
            empty:!!get('otherRoutes'),
        }
        get("matrixTab").click()
        return details
    })""")
    require(len(actual) == len(data["matrix"]) == 120, "Missing coverage cell")
    for cell, expected in zip(actual, data["matrix"], strict=True):
        require(cell["label"], f"Missing coverage label {expected}")
        require(
            all(
                cell[k] == expected[k]
                for k in ("family", "route", "property", "status")
            ),
            f"Cell filter changed {expected}",
        )
        require(
            cell["count"] == expected["references"],
            f"Incorrect reference routing {expected}",
        )
        require(
            cell["empty"] == (expected["status"] == "missing"),
            f"Gap filled by a different route {expected}",
        )
    page.click("#browseAll")
    page.locator("[data-series]").nth(1).click()
    reading = page.inner_text("#snippet")
    page.click("#matrixTab")
    page.click("#lookupTab")
    require(
        page.get_attribute('[data-series="1"]', "aria-pressed") == "true"
        and reading == page.inner_text("#snippet"),
        "Switching tabs changed the selected series",
    )
    for saved in (
        "row=ffffffffffffffffffffffff",
        "fit=in718-nist&key=E",
        "fit=in718-nist",
        "property=no-such-property",
        "family=SS316&family=SS316L",
        "fit=in718-nist&key=k&row=97ccb8b22fe6fcb9f451eecf",
        "family=SS316&row=97ccb8b22fe6fcb9f451eecf",
    ):
        fragment = "#data?" + saved
        page.goto(explorer_url() + fragment)
        page.wait_for_selector("#detail .empty")
        page.click("#matrixTab")
        page.click("#lookupTab")
        require(
            page.url.endswith(fragment)
            and "Record unavailable" in page.inner_text("#detail")
            and not page.locator("#snippet,[data-series]").count(),
            f"Unavailable saved selection silently substituted {fragment}",
        )
    page.goto(explorer_url() + "#data?fit=in718-nist&key=k")
    page.wait_for_selector("#snippet")
    equation = page.inner_text("#snippet")
    require(
        '"in718-nist", "k"' in equation
        and "N07718" in page.inner_text("#detail .source"),
        "Invalid equation or missing alloy identity note",
    )
    page.click("#galleryTab")
    page.click("#lookupTab")
    require(page.inner_text("#snippet") == equation, "Lost saved equation")
    page.click("#clear")
    page.fill("#term", "PBF-LB/M 17")
    page.select_option("#property", "E")
    require(
        page.locator("[data-series]").count() == 1
        and "Elastic slope in tension" in page.inner_text("#detail"),
        "Lost the tensile slope definition",
    )
    page.click("#clear")
    page.fill("#term", "gc-mahtabi-s9")
    page.select_option("#property", "strain_hardening_exponent")
    require(
        page.locator("[data-series]").count() == 1
        and "Tensile group size" in page.inner_text("#selected"),
        "Fit count was conflated with group size",
    )
    page.click("#clear")
    result = page.evaluate(r"""() => {
      const all=document.querySelectorAll('[data-series]')
      const list=[]
      for(const b of all) {
        b.click()
        const code=()=>document.getElementById('snippet').textContent
        const rows=[]
        for (const button of document.querySelectorAll('tr[data-row] button')){
          button.click()
          const row=document.querySelector('#selected')
          rows.push([code().match(/[a-f0-9]{24}/)[0],!!row.querySelector('.warning'),
                    row.querySelector('.record h3').textContent, button.textContent,
                    button.closest("tr").querySelector("td small")?.textContent || "",
                    row.querySelector('.record')?.innerText || "", button.closest('td').textContent])
        }
        const title=document.querySelector('#detail .id').textContent
        if(document.querySelector('#detail').innerText.includes('undefined'))throw Error(title)
        const chart=document.getElementById("testGraph")
        const plotted=[...chart.querySelectorAll('[data-test]')].map(dot=>[Number(dot.dataset.test),!!dot.querySelector("path")])
        const branches=chart.querySelector('[data-fit]')?.getAttribute('d').split("M").length-1 || 0
        if(/undefined|Infinity|NaN/.test(chart.innerHTML)) throw Error("Bad plot for "+title)
        list.push([title,document.querySelector('#detail a').getAttribute('href'),rows,rows.length?'':code(),plotted,branches])
      }
      return list
    }""")
    require(len(result) == len(data["series"]), "Incorrect number of series")
    checked, held, charts, markers = 0, 0, 0, 0
    columns = {
        "k",
        "cp",
        "rho",
        "diffusivity",
        "E",
        "shear_modulus",
        "nu",
        "alpha_mean",
        "alpha",
        "eps_th",
        "sigma_y",
        "sigma_uts",
        "electrical_resistivity",
        "electrical_conductivity",
        "lorenz_number",
        "thermopower",
        "fracture_toughness",
        "bulk_modulus",
        "longitudinal_modulus",
        "elongation",
        "reduction_area",
        "reduction_of_area",
    }
    for series, item in zip(data["series"], result, strict=True):
        mid, href, rows, code, plotted, branches = item
        available = series.get("rows", [])
        temps = {r["T_K"] for r in available if "T_K" in r}
        graphable = series["property"] in columns and len(temps) > 1
        expected = (
            [[i, bool(r.get("holds"))] for i, r in enumerate(available) if "T_K" in r]
            if graphable
            else []
        )
        require(plotted == expected, f"Incorrect points for {mid}")
        require(
            branches
            == (len(series["chart"]["breaks"]) + 1 if series["kind"] == "fit" else 0),
            f"Incorrect equation branches for {mid}",
        )
        charts += bool(plotted or branches)
        markers += len(plotted)
        require(
            mid == series["id"] and href == data["sources"][series["source"]]["url"],
            "Incorrect link",
        )
        if series["kind"] == "fit":
            require(
                series["id"] in code
                and series["property"] in code
                and str(int(series["domain"][0])) in code,
                f"Fit snippet mismatch {mid}",
            )
        for row, (uid, warning, detail, button, converted, record, reading) in zip(
            series.get("rows", []), rows, strict=True
        ):
            require(
                row["row_id"] == uid and warning == bool(row.get("holds")),
                f"Wrong selected observation {uid}",
            )
            require(
                detail.startswith(button) and str(row["value"]) in button,
                f"Value mismatch {uid}",
            )
            if row.get("T_K") is not None and row.get("temperature_unit") != "K":
                require(
                    float(converted.removesuffix(" K")) == row["T_K"],
                    f"Rounded kelvin setpoint {uid}",
                )
            require(
                button.startswith("≥ ") == (row.get("event_observed") is False),
                f"Censoring label {uid}",
            )
            if "tm-tosto-cp" in row.get("holds", {}):
                require(
                    warning and "Withheld" in record and "0.54" in button,
                    "Disputed heat capacity must retain the printed value and suppress SI",
                )
            loading = row.get("loading", {})
            if "stress_psi" in loading:
                require(
                    loading["stress_psi"] + " psi rupture strength" in reading
                    and "MPa initial" not in reading,
                    uid,
                )
            elif "stress_MPa" in loading:
                require(loading["stress_MPa"] + " MPa initial" in reading, uid)
            if "max_stress_MPa" in loading:
                suffix = (
                    " amplitude"
                    if loading["mode"] == "rotating_beam_fatigue"
                    else " peak"
                )
                require(loading["max_stress_MPa"] + " MPa" + suffix in reading, uid)
            if row.get("life_unit") == "reversal":
                require("reversals" in reading and "cycles" not in button, uid)
                require(("runout" in reading) == (row["event_observed"] is False), uid)
            if row.get("life_unit") == "cycle":
                require("cycles" in button, f"Lost cycle units {uid}")
                hist = row["history"]
                if loading["mode"] == "panel_thermomechanical_fatigue":
                    require(
                        "Panel cracking during cyclic laser heating" in record
                        and "800 K surface target" in reading
                        and "strain amplitude" not in reading
                        and "T_K" not in row
                        and row["event_observed"] is True,
                        uid,
                    )
                elif loading["mode"] == "in_phase_thermomechanical_fatigue":
                    require(
                        "In-phase triangular temperature and strain" in record
                        and "600–1200 °F in phase" in reading
                        and "0.0056 Hz" in reading
                        and loading["plastic_strain_amplitude"]
                        + " plastic strain amplitude"
                        in reading
                        and "Calculated stress amplitude "
                        + loading["calculated_stress_amplitude_psi"]
                        + " psi"
                        in record
                        and "T_K" not in row
                        and row["event_observed"] is True,
                        uid,
                    )
                elif loading["mode"] == "uniaxial tension–tension":
                    frequency = loading.get("nominal_loading_frequency_Hz") or "4 or 5"
                    require(
                        loading["stress_amplitude_MPa"] + " MPa amplitude" in reading
                        and frequency + " Hz" in reading
                        and "R = 0.01" in reading,
                        uid,
                    )
                    require(
                        (
                            "Cycles to failure."
                            if row["event_observed"]
                            else "Unbroken specimen."
                        )
                        in record,
                        uid,
                    )
                    require(
                        ("≈" in button) == loading["approximate"]
                        and (
                            "±10 MPa in amplitude"
                            if loading["approximate"]
                            else "from the caption"
                        )
                        in record,
                        uid,
                    )
                elif "hold_per_extreme_s" in loading:
                    amplitude = (
                        loading["stress_amplitude_MPa"] + " MPa amplitude"
                        if loading["control"] == "load"
                        else loading["strain_amplitude_pct"] + "% strain amplitude"
                    )
                    require(
                        amplitude in reading
                        and loading["hold_per_extreme_s"] + " s at each extreme"
                        in reading,
                        uid,
                    )
                    require(
                        (
                            "Separation under fully reversed loading"
                            if row["event_observed"]
                            else "Lower bound."
                        )
                        in record,
                        uid,
                    )
                    require(
                        ("Possible duplicate" in reading)
                        == ("possible duplicate" in row.get("flags", [])),
                        uid,
                    )
                    require(
                        ("Check reported strain components" in reading)
                        == ("component conflict" in row.get("flags", [])),
                        uid,
                    )
                elif row["loading"]["endpoint"] == "load_drop_50pct":
                    if row["event_observed"]:
                        require(
                            "50% load drop criterion" in record
                            and "right-censored" not in record,
                            uid,
                        )
                    else:
                        label = (
                            "Inferred runout"
                            if hist["status_basis"] == "inferred_runout"
                            else "Reported runout"
                        )
                        require(
                            label in record
                            and label in reading
                            and "right-censored at 10,000,000" in record
                            and f"{hist['end_cycles']:,}" in record,
                            uid,
                        )
                else:
                    phrase = (
                        "Recorded as broken" if hist["broken"] else "remained unbroken"
                    )
                    require(
                        "10% change in maximum stress" in record
                        and phrase in record
                        and "strain amplitude" in reading,
                        uid,
                    )
            checked += 1
            held += warning
    require(checked == 460 + 4566 and held == 294, "Unexpected explorer inventory")
    page.fill("#term", "in718-lpbf-as-deposited")
    page.select_option("#property", "k")
    page.locator("#testGraph [data-test]").nth(4).click()
    reading = page.inner_text("#snippet")
    page.select_option("#scale", "degC")
    require(
        "400 °C" in page.inner_text("#testValue")
        and page.inner_text("#snippet") == reading,
        "Plot selection lost on scale change",
    )
    page.wait_for_function(
        "()=>location.hash.includes('row=')&&location.hash.includes('scale=degC')"
    )
    page.reload()
    require(
        page.inner_text("#snippet") == reading
        and "400 °C" in page.inner_text("#testValue"),
        "Reading deep link lost",
    )
    page.click("#matrixTab")
    page.click("#lookupTab")
    require(
        page.inner_text("#snippet") == reading
        and "400 °C" in page.inner_text("#testValue"),
        "Switching tabs changed selected temperature or row",
    )
    page.locator("#readings tr[data-row] button").first.focus()
    page.keyboard.press("Enter")
    require(
        page.locator("#testGraph .marked").get_attribute("data-test") == "0",
        "Keyboard chart selection",
    )
    page.click("#clear")
    page.select_option("#family", "C110")
    page.select_option("#route", "AM")
    page.select_option("#kind", "held")
    require(
        page.locator("[data-series]").count() == 1
        and "sup-cu-direction" in page.inner_text("#selected"),
        "C110 wire hold was lost",
    )
    page.click("#clear")
    for query, family in (
        ("SS316", "SS316"),
        ("UNS S31603", "SS316L"),
        ("316", "SS316"),
        ("AA6061-T6", "Al6061-T6"),
        ("6061T6511", "Al6061-T6511"),
        ("RAM 2", "Al6061-modified"),
        ("Al 6061 RAM2", "Al6061-modified"),
        ("C10100", "C101"),
        ("UNS C11000", "C110"),
        ("INCONEL 718", "IN718"),
    ):
        page.fill("#term", query)
        labels = page.locator("[data-series] strong").all_text_contents()
        require(
            len(labels) == sum(s["family"] == family for s in data["series"]) > 0
            and all(t.startswith(family + " · ") for t in labels),
            f"Grade/temper search leaked for {query}",
        )
    page.fill("#term", "T6511")
    require(
        page.locator("[data-series]").count() == 0
        and "Supply an alloy" in page.inner_text("#detail"),
        "Ambiguous temper selected a family",
    )
    page.fill("#term", "3A")
    ids = page.locator("[data-series]").evaluate_all("""buttons => buttons.map(b => {
        b.click()
        return [document.querySelector('#detail .id').textContent, document.querySelectorAll('#readings [data-row]').length]
    })""")
    require(
        ids == [["ss-nasa-3a", 30], ["ss-nasa-3a", 1]],
        "Specimen matched unrelated provenance",
    )
    page.fill("#term", "316L AM")
    require(
        all(
            i.startswith("SS316L · ")
            for i in page.locator("[data-series] strong").all_text_contents()
        )
        and "wrought" not in page.inner_text("#series").lower(),
        "Grade route scope changed",
    )
    page.fill("#term", "90-XY.17-4")
    require(page.locator("[data-series]").count() == 8, "Specimen query failed")
    page.select_option("#kind", "unheld")
    require(page.locator("[data-series]").count() == 0, "Held values in unheld filter")
    page.click("#clear")
    page.fill("#term", "3A")
    page.select_option("#scale", "degF")
    page.fill("#temperature", "33")
    require(
        page.locator("[data-series]").count() == 1
        and page.locator("#readings [data-row]").count() == 1
        and "33 °F" in page.inner_text("#readings"),
        "Fahrenheit coordinate lost",
    )
    page.fill("#temperature", "33.000000000000000001")
    require(
        page.locator("[data-series]").count() == 0
        and page.get_attribute("#temperature", "aria-invalid") == "true",
        "Rounded Fahrenheit input",
    )
    page.click("#clear")
    page.select_option("#family", "AlSi10Mg")
    page.select_option("#property", "E")
    page.select_option("#scale", "degC")
    page.fill("#temperature", "125")
    require(page.locator("[data-series]").count() == 3, "Missing AlSi10Mg 125 °C data")
    page.fill("#temperature", "124.99999999999999")
    require(
        page.locator("[data-series]").count() == 0,
        "Offset rounding selected a neighbor",
    )
    page.click("#clear")
    page.select_option("#family", "SS316")
    page.select_option("#property", "k")
    page.select_option("#kind", "fit")
    page.fill("#temperature", "77")
    require(
        'UREG.Quantity(77, "K")' in page.inner_text("#snippet"), "Incorrect fit copy"
    )
    page.select_option("#scale", "degC")
    page.fill("#temperature", "-2.6915e2")
    require(
        'UREG.Quantity(-269.15, "degC")' in page.inner_text("#snippet"), "Fit endpoint"
    )
    page.fill("#temperature", "-269.15000000000003")
    require(page.locator("[data-series]").count() == 0, "Out-of-range fit")
    page.fill("#temperature", "-274")
    require(
        "below absolute zero" in page.inner_text("#detail"),
        "Invalid absolute temperature",
    )
    page.click("#clear")
    for kind in ("RT", "unknown"):
        page.select_option("#scale", kind)
        require(
            page.locator("#temperature").is_disabled(),
            "Recorded label left numeric value active",
        )
        expected = sum(
            any(row["temperature"] == kind for row in g.get("rows", ()))
            for g in data["series"]
        )
        require(
            page.locator("[data-series]").count() == expected > 0,
            f"Incorrect {kind} selection",
        )
    page.click("#clear")
    require(
        page.input_value("#scale") == "K"
        and page.input_value("#temperature") == ""
        and page.locator("#temperature").is_enabled(),
        "Temperature reset",
    )
    page.fill("#term", '<img src="https://invalid.example" onerror="alert()">')
    require(page.locator("#detail img").count() == 0, "Input was interpreted as markup")
    page.fill("#term", "2b03e16b1def4d99b4af59eb")
    require("avila-rate-gap" in page.inner_text("#detail"), "Missing fitted-rate hold")
    page.click("#showCredits")
    require(page.inner_text("#notice") == data["notice"], "Attribution sheet mismatch")
    page.keyboard.press("Escape")
    for width in (1440, 1100, 1024, 830, 800, 641, 512, 390, 320):
        page.set_viewport_size({"width": width, "height": 800})
        page.click("#matrixTab")
        narrow = width <= 800
        if narrow:
            page.select_option("#matrixKey", "nu")
            page.click("#next")
            require(
                page.input_value("#matrixKey") == "sigma_y",
                "Narrow property navigation",
            )
            page.click("#previous")
            require(
                page.input_value("#matrixKey") == "nu", "Narrow property navigation"
            )
        visible = page.locator("#matrix button:visible").count()
        require(visible == (12 if narrow else 120), f"Wrong visible cells at {width}")
        for view in ("matrix", "detail"):
            if view == "detail":
                page.click("#lookupTab")
            require(
                page.evaluate("document.documentElement.scrollWidth<=innerWidth"),
                f"Overflow in {view} at {width}",
            )
            if shots and width in (1440, 390):
                page.screenshot(path=str(shots / f"{view}-{width}.png"), full_page=True)
    require(
        not browser_log and not network_log,
        f"Page errors or network requests {browser_log} {network_log}",
    )
    print(
        f"Verified {len(actual)} cells, {len(result)} series, {checked} rows and {held} holds, {charts} charts with {markers} discrete points, 9 viewport widths, no network"
    )


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path, help="Existing Chromium executable")
    parser.add_argument(
        "--shots", type=Path, help="Optional folder for rendered checks"
    )
    args = parser.parse_args()
    require(OUTPUT.read_bytes() == render(), "Stale catalog")
    with sync_playwright() as runner:
        browser = runner.chromium.launch(
            executable_path=str(args.browser) if args.browser else None, headless=True
        )
        try:
            page = browser.new_page(
                viewport={"width": 1350, "height": 900}, offline=True
            )
            exercise(page, [], [], args.shots)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
