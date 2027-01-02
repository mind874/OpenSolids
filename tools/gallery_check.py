"""Replay condition, comparison, chart, coverage and export behavior in offline Chromium."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
from pathlib import Path

from catalog_explorer import OUTPUT, ROOT, render
from condition_gate import probes
from explorer_check import explorer_url, require
from profile_catalog import KEYS, reports

import opensolids as osl
from opensolids._explorer import slug

KIM = "obs:lt-cucrzr-lpbf-da"
SAA = "obs:lt-cucrzr-lpbf-saa"
AL = "ref:alsi10mg-lpbf-sr-0deg"
WIDTHS = (1350, 1100, 1024, 861, 860, 800, 641, 620, 512, 390, 360, 320)


def replay(page):
    """Compare full JSON reports, points, midpoints and rejected neighboring floats."""
    js = (ROOT / "tools/explorer/conditions.js").read_text(encoding="utf-8")
    page.evaluate(
        "()=>{"
        + js
        + """
        const G=JSON.parse(document.getElementById("data").textContent).gallery;
        window.testConditionEngine=conditionEngine(G);
    }"""
    )
    ts = probes_count = 0
    for index, c in enumerate(osl.conditions()):
        m = osl.get(c.id)
        points = {
            k: probes(
                [d for d in m.datasets if k in d.selection_keys and d.temperatures]
            )
            for k in dict.fromkeys(
                key for d in m.datasets if d.temperatures for key in d.selection_keys
            )
        }
        observed = page.evaluate(
            """([i,keys,points])=>{
          const e=window.testConditionEngine,p=e.conditions[i];
          let checked=0;
          for(const d of p.series)for(const t of d.temperatures)for(const scale of ["K","degC","degF"]){
            const converted=e.read(p,d.key,e.display(t,scale,d),scale);
            if(!converted||converted.t!==t||converted.d.dataset_hash!==d.dataset_hash)
              throw Error([p.id,d.key,t,scale].join(" "));
            checked++;
          }
          const probes=Object.fromEntries(Object.entries(points).map(([key,ts])=>
            [key,ts.map(t=>{const r=e.read(p,key,t);return r?[r.si,r.lower95]:null})]));
          return {coverage:e.coverage(p,[80,900],keys),checked,probes};
        }""",
            [index, KEYS, points],
        )
        require(
            reports()[c.id] == observed["coverage"], f"Coverage report mismatch {c.id}"
        )
        ts += observed["checked"]
        for key, grid in points.items():
            expected = m.sweep(key, grid, missing="none")
            for t, reading, actual in zip(
                grid, expected, observed["probes"][key], strict=True
            ):
                if reading is None:
                    require(actual is None, f"Invented value {m.id} {key} {t}")
                else:
                    require(
                        actual is not None
                        and math.isclose(
                            actual[0], reading.value, rel_tol=3e-9, abs_tol=1e-16
                        ),
                        f"Browser probe {m.id} {key} {t} {actual} {reading.value}",
                    )
                    require(
                        (actual[1] is None and reading.lower_95 is None)
                        or (
                            actual[1] is not None
                            and reading.lower_95 is not None
                            and math.isclose(
                                actual[1], reading.lower_95, rel_tol=3e-9, abs_tol=1e-16
                            )
                        ),
                        f"Browser lower limit {m.id} {key} {t}",
                    )
                probes_count += 1
    print(
        f"Verified {ts} temperature conversions, {probes_count} browser probes and {len(reports())} full coverage reports"
    )


def download(page, selector):
    with page.expect_download() as pending:
        page.click(selector)
    result = pending.value
    content = result.path().read_text(encoding="utf-8")
    result.delete()
    return content


def route(page, ident, query=""):
    page.goto(explorer_url() + "#material/" + slug(ident) + query)
    page.wait_for_function(
        "id=>document.querySelector('#comparisonList')?.textContent.includes(id)",
        arg=ident,
    )


def public_links(page):
    # Navigate the shipped page using each public link. Check every property
    # view, including unlocated statements and point-only tables.
    routes = []
    for c in osl.conditions():
        url = osl.explore(c.id, open_browser=False)
        require(
            url == explorer_url() + "#material/" + slug(c.id),
            f"Invalid public link {c.id}",
        )
        routes.append((url.split("#")[1], c.id))
    result = page.evaluate(
        """routes=>{
      const el=id=>document.getElementById(id);
      const data=JSON.parse(el("data").textContent).gallery;
      const errors=[];
      let keys=0;
      for(const [i,[route,id]] of routes.entries()){
        history.replaceState(null,"","#"+route);
        dispatchEvent(new PopStateEvent("popstate"));
        const p=JSON.parse(data.snapshots[i]);
        const control=el("smallProperty");
        const check=(ok,reason)=>{if(!ok)errors.push([id,control.value,reason]);};
        check(!el("profileDetail").hidden&&el("quickSnippet").textContent.includes(id),"identity");
        check(p.condition_id===id&&el("profileName").textContent===p.name,"name");
        check(el("comparisonList").textContent===id,"single identity");
        const tests=p.tests?.stress_strain||[];
        const pick=el("testPickers").querySelector("select");
        check(el("stressSection").hidden===!tests.length,"stress section");
        check(el("rateSection").hidden===!(p.published_models||[]).some(m=>m.kind==="tensile_rate_fit"),"rate section");
        for(const t of tests){
          if(pick){pick.value=t.specimen_id; pick.dispatchEvent(new Event("change"));}
          const ids=[...el("stressPlot").querySelectorAll("[data-marker]")].map(d=>d.dataset.marker);
          check(JSON.stringify(ids)===JSON.stringify(t.row_ids),"test marker IDs");
        }
        for(const k of ["fatigue","creep"])
          check(Boolean(p.tests?.[k])===Boolean(el("testCases").querySelector('[data-cases="'+k+'"]')),k);
        for(const opt of [...control.options]){
          const key=opt.value;
          if(!key)continue;
          control.value=key;
          control.dispatchEvent(new Event("change"));
          const ds=p.series.filter(d=>d.selection_keys.includes(key));
          const curves=ds.reduce((n,d)=>n+(["point","nominal"].includes(d.method)?0:1+d.breakpoints_K.length),0);
          const dots=ds.reduce((n,d)=>n+(d.temperatures.length?d.values.length:0),0);
          const bounds=el("showUncertainty").checked?ds.filter(d=>d.lower_95_model).length:0;
          check(el("graph").querySelectorAll("[data-lower-limit]").length===bounds,"regression limits");
          check(el("graph").querySelectorAll("[data-curve]").length===curves,"discontinuous paths");
          check(el("graph").querySelectorAll("polyline").length===curves+bounds,"unaccounted paths");
          check(el("graph").querySelectorAll("[data-k]").length===dots,"markers");
          check(ds.every(d=>el("datasets").textContent.includes(d.source.identifier)),"source");
          if(ds.every(d=>d.method==="nominal")){
            check(el("propertyHeading").textContent.includes("Nominal"),"missing nominal");
            check(el("quickSnippet").textContent.includes('.nominal("'+key+'"'),"nominal snippet");
          }
          check(el("quickSnippet").textContent.includes(id),"python id");
          keys++;
        }
      }
      return {errors,keys};
    }""",
        routes,
    )
    require(not result["errors"], f"Gallery failures {result['errors'][:10]}")
    return result["keys"]


def mechanical_tests(page):
    """A plotted marker, a specimen result and a model input are different things."""

    def rows(selector):
        return list(csv.DictReader(io.StringIO(download(page, selector))))

    annealed = "study:ellis12-84-sheet-annealed"
    cold = "study:ellis12-84-sheet-cr47"
    page.click("#home")
    page.click('[data-branch="all"]')
    page.select_option("#shelfProperty", "tests:tensile_rate")
    page.click('[data-alloy="GRCop-84"]')
    require(page.locator("[data-open]").count() == 2, "Rate fits in another condition")
    page.locator(f'[data-open="{annealed}"]').click()
    page.select_option("#relatedProfile", cold)
    require(
        page.locator("#ratePlot [data-fit]").count() == 2, "Rate comparison missing"
    )
    for temp, label, count in ((None, "room", 8), (673.15, "hot", 6)):
        page.select_option("#rateTemp", label)
        exported = rows("#rateCSV")
        require(
            len(exported) == count
            and page.locator("#ratePlot [data-rate]").count() == count,
            "Tensile rate support",
        )
        for row in exported:
            law = osl.get(row["condition_id"]).tensile_rate_fit(temp)
            r = float(row["strain_rate_per_s"])
            require(
                row["model_sha256"] == law.snapshot()["sha256"]
                and all(
                    math.isclose(float(row[k + suffix]), law.value(k, r), rel_tol=1e-14)
                    for k, suffix in [
                        ("sigma_y_02", "_Pa"),
                        ("sigma_uts", "_Pa"),
                        ("elongation", ""),
                    ]
                ),
                "Tensile rate model mismatch",
            )
    page.fill("#rateProbe", str(math.nextafter(0.00083, math.inf)))
    require(
        "Outside fit" in page.inner_text("#rateResults")
        and page.is_disabled("#copyRate"),
        "Rate extrapolated",
    )
    page.select_option("#rateKey", "elongation")
    page.fill("#rateProbe", "0.0001")
    page.wait_for_function('location.hash.includes("rateProbe=0.0001")')
    page.reload()
    page.wait_for_selector("#rateSection")
    page.click("#rateSection summary")
    values = page.locator("#rateResults strong").all_inner_texts()
    require(
        values == ["11.78 %", "12.07 %"]
        and "tensile_rate_fit(673.15)" in page.inner_text("#rateSnippet"),
        "Rate link lost",
    )
    page.click("#checkCondition")
    rate_report = json.loads(download(page, "#saveCoverage"))
    require(
        rate_report
        == osl.check_coverage(
            annealed,
            rate_report["temperature_range_K"],
            rate_report["common"]["required"],
        ),
        "Published rate calibration missing",
    )
    dlr = "obs:dlr19-cucrzr-800k-20h"
    base = "obs:dlr19-cucrzr-800k-0h"
    page.click("#home")
    page.click('[data-branch="all"]')
    page.select_option("#shelfProperty", "tests:stress_strain")
    page.click('[data-alloy="CuCrZr"]')
    require(page.locator("[data-open]").count() == 6, "Missing test groups")
    page.locator(f'[data-open="{dlr}"]').click()
    require(page.locator("#stressPlot [data-marker]").count() == 82, "Tensile markers")
    page.select_option("#relatedProfile", base)
    traces = [osl.get(ident).stress_strain()[0] for ident in (dlr, base)]
    exported = rows("#saveStress")
    expected = [
        (r.condition_id, x, y, ident, r.numerical_hash)
        for r in traces
        for x, y, ident in zip(r.strain, r.stress_Pa, r.row_ids, strict=True)
    ]
    actual = [
        (
            r["condition_id"],
            float(r["strain"]),
            float(r["stress_Pa"]),
            r["row_id"],
            r["numerical_hash"],
        )
        for r in exported
    ]
    require(actual == expected, "Stress marker export differs")
    require(not page.locator("#stressPlot polyline").count(), "Joined plotted tests")
    saved = json.loads(download(page, "#saveSnapshot"))
    require(
        [osl.restore(s).id for s in saved] == [dlr, base], "Restoring digitized traces"
    )
    route(page, "obs:ni-625-b2-x-0")
    page.select_option("#testPickers select", "0-X.01-2")
    require("s0=0-X.01-2" in page.url, "Specimen link")
    page.reload()
    page.wait_for_selector("#stressPlot [data-marker]")
    require(
        page.input_value("#testPickers select") == "0-X.01-2",
        "Selected tensile bar changed",
    )
    require(
        "0-X.01-2" in page.text_content("#stressSnippet"), "Specimen Python snippet"
    )
    require(len(rows("#saveStress")) == 3, "Tensile test points")
    route(page, "obs:ni-625-b3-bd")
    page.select_option("#testPickers select", "V1")
    first = rows("#saveStress")[0]
    require(
        float(first["strain"]) == -0.01 and float(first["stress_Pa"]) == -675e6,
        "Signed compression",
    )
    route(page, "obs:dur-al-l1")
    fatigue = rows('[data-cases="fatigue"]')
    source = osl.get("obs:dur-al-l1").fatigue_tests()
    require(
        len(source) == len(fatigue) and any(t.right_censored for t in source), "Runouts"
    )
    for test, r in zip(source, fatigue, strict=True):
        require(
            (test.row_id, test.count, test.count_unit, test.right_censored)
            == (
                r["row_id"],
                float(r["count"]),
                r["count_unit"],
                r["right_censored"] == "true",
            ),
            "Fatigue count or endpoint changed",
        )
    route(page, "obs:bast95-718-tmf")
    label = page.text_content("#testCases")
    require(
        all(
            k in label
            for k in (
                "600–1200 °F",
                "in phase",
                "Calculated",
                "plastic",
                "tmf_fit()",
                "0.0056",
                "25.3 million",
            )
        ),
        "Thermomechanical waveform or fit warning",
    )
    fatigue = rows('[data-cases="fatigue"]')
    require(
        len(fatigue) == 4
        and fatigue[0]["stress_amplitude_Pa"] == ""
        and float(fatigue[0]["calculated_stress_amplitude_Pa"]) > 870e6,
        "Thermomechanical stress provenance",
    )
    route(page, "obs:bast95-718-rupture")
    require(
        "Rupture stress" in page.text_content("#testCases")
        and len(rows('[data-cases="creep"]')) == 28,
        "Rupture cases",
    )
    route(page, "obs:degroh07-cucrzr-935")
    require(
        "creep_rate_fit(773.15)" in page.text_content("#testCases"),
        "Published rate fit",
    )
    creep = rows('[data-cases="creep"]')
    for test, r in zip(
        osl.get("obs:degroh07-cucrzr-935").snapshot()["tests"]["creep"],
        creep,
        strict=True,
    ):
        require(
            test["results"] == json.loads(r["results"])
            and test["withheld"] == json.loads(r["withheld"]),
            "Creep case export",
        )


def flow(page, shots):
    def capture(name):
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=shots / f"{name}.png", animations="disabled")

    def check_layout(msg):
        require(page.evaluate("document.documentElement.scrollWidth<=innerWidth"), msg)

    def button(field, ident):
        return page.locator(f'[data-{field}="{ident}"]')

    capture("gallery")
    page.click('[data-branch="all"]')
    for analysis in (
        "transient_thermal",
        "thermoelastic",
        "linear_elastic",
        "yield_02",
        "steady_thermal",
    ):
        page.select_option("#shelfProperty", "analysis:" + analysis)
        expected = osl.conditions(analysis=analysis)
        cards = page.locator("[data-alloy]").evaluate_all(
            "els=>els.map(e=>e.dataset.alloy)"
        )
        require(
            set(cards) == {c.alloy for c in expected},
            f"Missing shared-temperature matches for {analysis}",
        )
    page.select_option("#shelfProperty", "analysis:transient_thermal")
    page.click("#refine")
    page.fill("#shelfMin", "400")
    page.fill("#shelfMax", "700")
    expected = osl.conditions(
        analysis="transient_thermal", temperature_range=(400, 700)
    )
    cards = page.locator("[data-alloy]").evaluate_all(
        "els=>els.map(e=>e.dataset.alloy)"
    )
    require(
        set(cards) == {c.alloy for c in expected}, "Analysis range did not match Python"
    )
    button("alloy", "IN718").click()
    listed = set(
        page.locator("[data-open]").evaluate_all("els=>els.map(e=>e.dataset.open)")
    )
    require(
        listed == {c.id for c in expected if c.alloy == "IN718"}
        and "theoretical density" in page.locator("#conditionList").inner_text(),
        "IN718 analysis scope",
    )
    capture("analysis")
    button("open", "ref:in718-lpbf-as-deposited").click()
    require(page.input_value("#sampleT") == "400", "Filtered range start")
    page.click("#checkCondition")
    require(
        page.input_value("#rangeMin") == "400"
        and page.input_value("#rangeMax") == "700",
        "Lost filtered window",
    )
    selected = set(
        page.locator("#checkKeys :checked").evaluate_all("els=>els.map(e=>e.value)")
    )
    require(selected == {"k", "cp", "rho"}, "Analysis request changed")
    page.click("#home")
    page.select_option("#shelfProperty", "nominal:rho")
    button("alloy", "Al6061").click()
    require(
        {
            c.id
            for c in osl.conditions(
                "Al6061", process="AM", property="rho", nominal=True
            )
        }
        == set(
            page.locator("[data-open]").evaluate_all(
                "els=>els.map(el=>el.dataset.open)"
            )
        ),
        "Nominal search differs",
    )
    page.click("#refine")
    page.fill("#shelfMin", "298")
    page.fill("#shelfMax", "298")
    require(
        "no test temperature" in page.inner_text("#shelfChange")
        and not page.locator("[data-open]").count(),
        "Nominal search assigned a temperature",
    )
    page.fill("#shelfMin", "")
    page.fill("#shelfMax", "")
    for id in [
        "study:yilmaz-6061-ab",
        "study:yilmaz-6061-da",
        "study:yilmaz-6061-hip",
        "table:yilmaz-6061",
    ]:
        button("add", id).click()
    page.click("#compareNow")
    require(
        page.is_hidden("#sampleT")
        and page.locator("[data-nominal]").count() == 4
        and page.locator("#graph [data-spread]").count() == 4,
        "Expected four nominal results",
    )
    page.uncheck("#showUncertainty")
    require(not page.locator("[data-spread]").count(), "Nominal spread off")
    page.check("#showUncertainty")
    capture("nominal")
    values = list(csv.DictReader(io.StringIO(download(page, "#saveCSV"))))
    require(
        len(values) == 4
        and all(
            not v["temperature_K"] and v["count"] == "5" and v["source_sha256"]
            for v in values
        ),
        "Nominal CSV lost context",
    )
    page.select_option("#smallProperty", "porosity")
    require("3.66" in page.inner_text("#propertyHeading"), "Nominal percent")
    page.click("#home")
    route(page, "study:hayward-316l-800-transverse", "?property=C11_dynamic")
    page.locator("details.tensor summary").click()
    require(
        "219" in page.inner_text("[data-directional]")
        and page.locator("details.tensor td").count() == 36,
        "Transverse matrix",
    )
    require(
        "dynamic_stiffness" in page.inner_text("#quickSnippet"),
        "Dynamic matrix snippet",
    )
    for width in (320, 390, 860, 1350):
        page.set_viewport_size({"width": width, "height": 900})
        check_layout("Tensor width")
    page.click("#home")
    page.click('[data-branch="all"]')
    for query in (
        "316",
        "316L",
        "6061 T6",
        "Al6061 T6511",
        "Aluminum 6061 RAM2",
        "Copper",
        "IN718 LPBF aged",
        "CuCrZr LPBF DA",
        "17-4",
        "Oxygen free copper RRR 500",
        "316 AM",
    ):
        page.fill("#profileSearch", query)
        expected = osl.conditions(query)
        cards = page.locator("[data-alloy]").evaluate_all(
            "nodes=>nodes.map(n=>n.dataset.alloy)"
        )
        require(
            set(cards) == {c.alloy for c in expected},
            f"Alloy mismatch for {query}: {cards}",
        )
        if len(cards) == 1:
            button("alloy", cards[0]).click()
            seen = set(
                page.locator("[data-open]").evaluate_all(
                    "nodes=>nodes.map(n=>n.dataset.open)"
                )
            )
            require(seen == {c.id for c in expected}, f"Condition mismatch for {query}")
            page.click("#backGrades")
    page.click("#home")
    page.click("#refine")
    page.select_option("#shelfProcess", "LPBF")
    page.select_option("#shelfProperty", "k")
    page.select_option("#shelfState", "direct_aged")
    page.fill("#shelfMin", "80")
    page.fill("#shelfMax", "293")
    button("alloy", "CuCrZr").click()
    expected = {
        c.id
        for c in osl.conditions(
            "CuCrZr",
            process="LPBF",
            condition="direct_aged",
            property="k",
            temperature_range=(80, 293),
        )
    }
    visible = lambda: set(
        page.locator("[data-open]").evaluate_all("nodes=>nodes.map(n=>n.dataset.open)")
    )
    require(visible() == expected, "Alloy filters differ")
    page.fill("#shelfMax", "293.01")
    require(KIM not in visible(), "Jumped to another treatment")
    page.click("#clearShelf")
    capture("conditions")
    for ident in (KIM, SAA):
        button("add", ident).click()
    page.click("#compareNow")
    page.fill("#sampleT", "77")
    require(
        "258.3" in page.inner_text("#propertyHeading")
        and "414.4" in page.inner_text("#propertyHeading"),
        "CuCrZr comparison",
    )
    require(page.locator("[data-curve]").count() == 2, "Joined treatments")
    capture("compare")
    page.fill("#sampleT", "293.01")
    require(
        page.locator(".big-value").all_text_contents() == ["—", "—"],
        "No support at 293.01 K",
    )
    page.fill("#sampleT", "293")
    require("347.8" in page.inner_text("#propertyHeading"), "Direct-aged endpoint")
    page.fill("#sampleT", "293.00000000000000001")
    require("finite" in page.inner_text("#previewChange"), "Rounded decimal")
    page.fill("#sampleT", "77")
    page.select_option("#profileScale", "degC")
    require(page.input_value("#sampleT") == "-196.15", "Celsius conversion")
    page.select_option("#profileScale", "K")
    exported = json.loads(download(page, "#saveSnapshot"))
    require([osl.restore(doc).id for doc in exported] == [KIM, SAA], "Snapshot exports")
    rows = list(csv.DictReader(io.StringIO(download(page, "#saveCSV"))))
    for row in rows:
        m = osl.get(row["condition_id"])
        r = m.estimate("k", float(row["temperature_K"]))
        require(
            float(row["value_SI"]) == r.value and r.dataset_hash == row["dataset_hash"],
            "CSV evidence or value",
        )
    require(
        len(rows)
        == sum(len(osl.get(k).curve("k")._datasets[0].values) for k in (KIM, SAA)),
        "CSV point count",
    )
    page.click("#checkCondition")
    page.fill("#rangeMin", "8")
    page.fill("#rangeMax", "293")
    actual = json.loads(download(page, "#saveCoverage"))
    require(actual == osl.check_coverage(KIM, (8, 293)), "Downloaded support differs")
    require(actual["analyses"]["steady_thermal"]["supported"], "Conduction blocked")
    capture("coverage")
    overview = list(csv.DictReader(io.StringIO(download(page, "#coverageCSV"))))
    require(
        {r["property"]: r["status"] for r in overview}
        == {k: v["status"] for k, v in actual["properties"].items()},
        "Coverage CSV differs",
    )
    page.uncheck("#checkContinuous")
    require(
        json.loads(download(page, "#saveCoverage"))
        == osl.check_coverage(KIM, (8, 293), require_continuous=False),
        "Endpoint mode",
    )
    page.fill("#rangeMax", "-1")
    require(not page.is_visible("#coverageDownloads"), "Stale report")
    pulse = "study:pichler20-srm1155a-pulse"
    route(page, pulse, "?property=cp&K=1600")
    page.click("#checkCondition")
    page.fill("#rangeMin", "1600")
    page.fill("#rangeMax", "1800")
    require(
        "solidus to liquidus" in page.inner_text(".phase-event"),
        "Missing phase warning",
    )
    phase = json.loads(download(page, "#saveCoverage"))
    require(phase == osl.check_coverage(pulse, (1600, 1800)), "Phase report differs")
    sheet = csv.DictReader(io.StringIO(download(page, "#coverageCSV")))
    require(
        json.loads(next(sheet)["phase_events"]) == phase["phase_events"],
        "CSV transition missing",
    )
    page.fill("#rangeMin", "1800")
    require(
        "Range above" in page.inner_text(".phase-event"),
        "Liquid support needs a phase warning",
    )
    route(page, AL, "?property=sigma_y&K=398.15")
    require(page.locator("#graph polyline").count() == 0, "Interpolated test")
    page.select_option("#profileScale", "degC")
    require(page.input_value("#sampleT") == "125", "Source coordinate")
    page.fill("#sampleT", "125.00000000000001")
    require(page.inner_text(".big-value") == "—", "Rounded onto a source point")
    page.fill("#sampleT", "125")
    require("154.98" in page.inner_text(".big-value"), "Yield reading")
    page.select_option("#unitScale", "si")
    require("Pa" in page.inner_text(".big-value"), "Missing unit conversion")
    page.evaluate(
        "()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:s=>window.copied=s}})&&true"
    )
    page.click("#copyQuick")
    require(
        page.evaluate("window.copied") == page.text_content("#quickSnippet"),
        "Copy Python",
    )
    route(page, "ref:ss316", "?property=E&K=50")
    require(page.locator("[data-curve]").count() == 2, "NIST branch ownership")
    require(
        osl.restore(json.loads(download(page, "#saveSnapshot"))).id == "ref:ss316",
        "Equation restore",
    )
    route(page, "ref:cucrzr-lpbf-dat-zheng")
    require(page.locator("#graph [data-spread]").count() == 1, "Reported spread")
    page.uncheck("#showUncertainty")
    require(page.locator("#graph [data-spread]").count() == 0, "Toggle uncertainty")
    page.check("#showUncertainty")
    route(page, "study:ellis12-84-extruded", "?property=sigma_uts&K=800")
    require(
        page.locator("#graph [data-curve]").count() == 2
        and page.inner_text(".big-value") == "—",
        "UTS exclusion",
    )
    require(page.locator("#graph [data-lower-limit]").count() == 2, "One-sided limits")
    page.uncheck("#showUncertainty")
    require(
        not page.locator("#graph [data-lower-limit]").count(), "Toggle lower bounds"
    )
    page.check("#showUncertainty")
    page.goto(explorer_url() + "#material/cuCrZr-am".lower())
    page.wait_for_selector("#shelfChange")
    require(
        "Historical" in page.inner_text("#shelfChange")
        and not page.is_visible("#profileName"),
        "Stale mixed profile",
    )
    mechanical_tests(page)
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 860})
        page.click("#home")
        check_layout(f"Shelf overflow {width}")
        if width == 390:
            capture("phone")
        button("alloy", "CuCrZr").click()
        check_layout(f"List overflow {width}")
        button("open", KIM).click()
        check_layout(f"Detail overflow {width}")
        page.click("#checkCondition")
        check_layout(f"Coverage overflow {width}")
        route(page, "obs:dlr19-cucrzr-800k-20h")
        check_layout(f"Tensile plot overflow {width}")
        route(page, "obs:dur-al-l1")
        check_layout(f"Test table overflow {width}")
    page.set_viewport_size({"width": 1350, "height": 900})


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path, help="Existing Chromium executable")
    parser.add_argument(
        "--shots", type=Path, help="Optional output directory for screenshots"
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
            page.on(
                "pageerror",
                lambda e: errors.append(getattr(e, "stack", None) or str(e)),
            )
            page.on(
                "console",
                lambda e: errors.append(e.text) if e.type == "error" else None,
            )
            page.on(
                "request",
                lambda r: (
                    errors.append(r.url)
                    if r.url.split("#")[0] != explorer_url()
                    else None
                ),
            )
            page.goto(explorer_url())
            page.wait_for_selector(".metal-card")
            flow(page, args.shots)
            replay(page)
            count = public_links(page)
            require(not errors, f"Browser errors or requests {errors[:8]}")
            print(
                f"Verified {len(osl.conditions())} conditions, {count} property pages, {len(WIDTHS)} viewport widths and offline navigation"
            )
        finally:
            browser.close()


if __name__ == "__main__":
    main()
