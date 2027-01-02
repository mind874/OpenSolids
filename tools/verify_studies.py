"""Recheck newly transcribed studies against optional, hash-named original documents.

Run with --originals DIR. Supply hash-named PDFs, XML, DOCX and XLSX files, see
docs/studies.md. This script does not fetch or redistribute original documents.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import zipfile
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree

import numpy as np

import opensolids as osl


def check(condition, detail):
    if not condition:
        raise ValueError(str(detail))


def image(doc, object_number):
    import pymupdf

    pix = pymupdf.Pixmap(doc, object_number)
    return (
        np.frombuffer(pix.samples, dtype=np.uint8)
        .reshape(pix.height, pix.width, pix.n)[:, :, :3]
        .astype(int)
    )


def published(code):
    return {
        r.id: osl.get(r.id)
        for r in osl.conditions(source=code)
        if r.id.startswith("study:")
    }


def _text(doc, page):
    return " ".join(doc[page - 1].get_text().split())


def _chart_gradl(doc):
    """Independent axis calibration in page coordinates and raster masks."""
    import pymupdf

    specs = {
        "sigma_uts": (7, 349.0, 184.6, 531.6, 77.2, 450, 3),
        "sigma_y": (7, 343.7, 362.4, 534.4, 252.9, 250, 2),
        "elongation": (8, 104.6, 187.3, 291.8, 77.4, 45, 1),
        "reduction_of_area": (8, 104.3, 365, 290.4, 255.8, 70, 1),
        "k": (8, 364.8, 180.8, 533.7, 79.5, 300, 3),
    }
    scale = 8
    n = 0
    for profile in published("gradl-iac19").values():
        for d in profile.datasets:
            pg, x0, y0, x1, y1, top, limit = specs[d.key]
            page = doc[pg - 1]
            clip = pymupdf.Rect(x0 - 1, y1 - 1, x1 + 1, y0 + 1)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip)
            a = (
                np.frombuffer(pix.samples, dtype=np.uint8)
                .reshape(pix.height, pix.width, pix.n)
                .astype(int)
            )
            diff = a[:, :, 0] - a[:, :, 2]
            orange = profile.identity.alloy == "GRCop-42"
            mask = diff > 80 if orange else diff < -65
            if d.key == "k":
                mask[mask.shape[0] // 2 :] = False
            # Find the colored cubic path instead of assuming a drawing index.
            paths = [
                path
                for path in page.get_drawings()
                if path["rect"].intersects(clip)
                and len(path["items"]) == len(d.values) - 1
                and all(x[0] == "c" for x in path["items"])
                and path["color"]
                and ((path["color"][0] > 0.8) == orange)
            ]
            check(len(paths) == 1, (profile.id, d.key, "paths"))
            points = paths[0]["items"]
            vertices = [points[0][1], *(x[-1] for x in points)]
            for (t, unit), v, (x, y) in zip(
                d.original_temperatures, d.values, vertices, strict=True
            ):
                col = round(scale * (x0 + t / 800 * (x1 - x0))) - pix.x
                ys = np.where(mask[:, col - 6 : col + 7])[0]
                read = top * (y0 - (np.median(ys) + pix.y) / scale) / (y0 - y1)
                check(
                    unit == "degC"
                    and abs(800 * (x - x0) / (x1 - x0) - t) < 2
                    and abs(top * (y0 - y) / (y0 - y1) - v) < limit
                    and abs(read - v) <= limit,
                    (d.source.locator, t, v, read),
                )
                n += 1
    check(n == 56, "NASA plotted coordinates")
    return n


def _chart_oschwald(doc):
    page = doc[2]
    paths = page.get_drawings()
    series = next(iter(published("oschwald").values())).datasets[0]
    # The first descending group of hollow symbols, excluding runs of
    # repeated abscissae. The red approximation and legend are separate paths.
    indices = (
        155,
        154,
        144,
        143,
        140,
        137,
        135,
        130,
        126,
        121,
        116,
        113,
        94,
        87,
        81,
        58,
        50,
        40,
        32,
        24,
        19,
    )
    import pymupdf

    s = 10
    pix = page.get_pixmap(
        matrix=pymupdf.Matrix(s, s), clip=pymupdf.Rect(103, 507, 258, 622)
    )
    a = (
        np.frombuffer(pix.samples, dtype=np.uint8)
        .reshape(pix.height, pix.width, 3)
        .astype(int)
    )
    ink = (a.max(axis=2) < 132) & (np.ptp(a, axis=2) < 25)
    for idx, t, val in zip(indices, series.temperatures, series.values, strict=True):
        path = paths[idx]
        r = path["rect"]
        x, y = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        check(path["type"] == "fs" and len(path["items"]) == 4 and r.width < 1.5, idx)
        check(
            abs((x - 104.22) * 300 / 151.86 - t) < 0.06
            and abs((620.64 - y) * 400 / 112.38 - val) < 0.51,
            idx,
        )
        col = round(s * (104.2 + t * 151.9 / 300)) - pix.x
        row = round(s * (620.6 - val * 112.3 / 400)) - pix.y
        check(
            ink[row - 9 : row + 10, col - 9 : col + 10].sum() > 10,
            ("missing dark ring", idx),
        )
    return len(indices)


def _chart_biffi(doc):
    a = image(doc, 125)
    red = (a[:, :, 0] > 135) & (a[:, :, 1] < 125) & (a[:, :, 2] < 125)
    dark = (a.max(axis=2) < 121) & (np.ptp(a, axis=2) < 40)
    count = 0
    for ident, m in published("biffi24").items():
        d = m.datasets[0]
        mask = red if "-ht-" in ident else dark
        for (t, _), value in zip(d.original_temperatures, d.values, strict=True):
            x = round(150 + t * 1002 / 350)
            y = round(1493 - value * 733 / 400)
            xs, ys = mask[y - 12 : y + 13, x - 14 : x + 15].nonzero()
            check(
                len(xs) > 15
                and abs(np.median(xs) - 12) < 5.5
                and abs(np.median(ys) - 14) < 7,
                (ident, t, value),
            )
            count += 1
    return count


def _chart_sadek(doc):
    a = image(doc, 44)
    count = 0
    for ident, m in published("sadek26").items():
        xy = ident.endswith("-xy")
        # Temperature calibration per panel, and separate left and right scales.
        x0, x1, y0, y1, ytop = (
            (78, 466, 313, 15, 1000) if xy else (74, 458, 704, 410, 900)
        )
        r, g, b = a.transpose(2, 0, 1)
        masks = {
            "sigma_y": b - r > 45,
            "sigma_uts": r - b > 55,
            "elongation": ((np.ptp(a, axis=2) < 22) & (r > 120) & (r < 208))
            if xy
            else g - b > 46,
        }
        for d in m.datasets:
            for (t, _), value in zip(d.original_temperatures, d.values, strict=True):
                check(t not in (500, 540), "conflicting x")
                x = round(x0 + t / 800 * (x1 - x0))
                y = round(
                    y0 - value / (100 if d.key == "elongation" else ytop) * (y0 - y1)
                )
                yy, _xx = masks[d.key][y - 6 : y + 7, x - 5 : x + 6].nonzero()
                check(
                    len(yy) >= 4
                    and abs(np.median(yy) - 6)
                    <= (4.5 if d.key == "elongation" else 3.5),
                    (ident, d.key, t, value),
                )
                count += 1
    return count


def _chart_alsi(doc):
    a = image(doc, 109)
    keys = ("sigma_y", "sigma_uts", "elongation")
    colors = ((255, 0, 0), (68, 114, 196), (146, 208, 80))
    n = 0
    for j, (key, color) in enumerate(zip(keys, colors, strict=True)):
        mask = np.max(abs(a - color), axis=2) < 25
        for i, suffix in enumerate(
            ("ab-xy", "ab-z", "da-xy", "da-z", "sr-xy", "sr-z", "ph-z", "ac-unknown")
        ):
            x = (208, 356, 506, 654, 803, 951, 1100, 1249)[i] + (0, 36, 18)[j]
            # Bar tops away from black error marks. Left and right scales
            # have different upper ticks despite the common box.
            y = 65 + np.where(mask[65:665, x - 15 : x + 16].sum(axis=1) > 6)[0][0]
            value = (668.5 - y) * (35 / 609 if j == 2 else 450 / 595)
            model = osl.get("study:van-cauwenbergh21-" + suffix)
            reported = model.nominal(key, units="%" if j == 2 else "MPa")["value"]
            check(
                abs(reported - value) <= (0.2 if j == 2 else 4),
                (suffix, key, reported, value),
            )
            n += 1
    return n


def _supplement(path, main):
    with zipfile.ZipFile(path) as doc:
        root = ElementTree.fromstring(doc.read("word/document.xml"))
    table = root.find(".//{*}tbl")
    rows = {}
    for tr in table.findall(".//{*}tr"):
        row = [
            "".join(t.text or "" for t in cell.findall(".//{*}t"))
            for cell in tr.findall(".//{*}tc")
        ]
        if row[0] in ("AB", "DA", "SR"):
            rows[row[0]] = tuple(float(t) for t in row[-4:-1])
    check(len(rows) == 3, "Supplementary Table A1")
    for code, values in rows.items():
        m = osl.get("study:van-cauwenbergh21-" + code.lower())
        for key, expected in zip(
            ("E_dynamic", "G_dynamic", "nu_dynamic"), values, strict=True
        ):
            if key == "E_dynamic" and code == "DA":
                check(
                    key not in m.identity.nominal_properties
                    and expected == 70.3
                    and "70.2" in _text(main, 3),
                    "DA discrepancy",
                )
            else:
                actual = m.nominal(key, units="1" if key == "nu_dynamic" else "GPa")
                check(actual["value"] == expected, (key, actual))
    text = _text(main, 5)
    for code in ("ab", "da", "sr", "ph"):
        m = osl.get("study:van-cauwenbergh21-" + code)
        for key, scale in (("k", 1), ("electrical_conductivity", 1e6)):
            report = m.nominal(key)
            err = report["evidence"][0]["uncertainty_SI"]
            pair = f"{report['value'] / scale:g}±{err / scale:g}"
            check(pair in text.replace(" ", ""), (key, pair))
    return 16


def _tables(docs):
    # Optical scans in the certificates are pinned by hash and manually
    # transcribed a second time in the unit tests. Compare text tables here.
    n = 0
    for m in published("li24").values():
        for i, p in enumerate((8, 10)):
            text = _text(docs["li24"], p).replace(" ", "")
            fields = []
            for d in m.datasets:
                e = d.evidence[i][0]
                fields.append(
                    f"{d.values[i]:g}±{e.uncertainty_SI / (1e6 if d.unit == 'MPa' else 0.01):g}"
                )
                n += 1
            check("".join(fields) in text, (m.id, fields))
    text = _text(docs["lim25"], 11)
    check("Kqf" in text, "Lim yield unit")
    for m in published("lim25").values():
        uts, elong = m.datasets
        check(re.search(rf" {uts.values[0]} [0-9]+ {elong.values[0]:.2f} ", text), m.id)
        n += 2
    text = _text(docs["gradl-aiaa19"], 14)
    for m in published("gradl-aiaa19").values():
        check(" ".join(f"{d.values[0]:g}" for d in m.datasets) in text, m.id)
        n += 3
    page = _text(docs["thiede19"], 73).replace(" ", "")
    m = osl.get("study:thiede19-cucrzr-plate")
    panel = osl.get("study:thiede19-cucrzr-tmf")
    mech = _text(docs["thiede19"], 83)
    check("ν = 0.3" in _text(docs["thiede19"], 82), "assumed nu")
    for temp, modulus, initial in [
        (300, 115, 226),
        (500, 105, 198),
        (700, 105, 130),
        (900, 87.5, 42),
        (1000, 65, 22),
    ]:
        check(f"{temp} {modulus} {initial} " in mech, ("DLR 4.2", temp))
        for key, ref in [
            ("E", modulus * 1e9),
            ("nu", 0.3),
            ("sigma_y_model", initial * 1e6),
        ]:
            check(panel.estimate(key, temp).value == ref, (key, ref, temp))
            n += 1
    expected = [
        (300, 8811.86, 16.8157, 424.30, 300.96),
        (500, 8721.30, 17.1470, 418.80, 301.34),
        (600, 8674.25, 17.3974, 416.04, 299.71),
        (700, 8626.02, 17.6871, 413.29, 295.16),
        (800, 8576.60, 18.0034, 410.54, 286.44),
        (900, 8526.01, 18.3334, 407.78, 272.26),
        (1000, 8474.24, 18.6643, 405.03, 251.37),
    ]
    for t, density, alpha, cp, k in expected:
        check(f"{t}{density:.2f}{alpha:.4f}{cp:.2f}{k:.2f}" in page, ("DLR", t))
        for key, expected_si, tolerance in (
            ("rho", density, 0.0051),
            ("alpha_mean", alpha * 1e-6, 5.1e-11),
            ("cp", cp, 0.0051),
            ("k", k, 0.0051),
            ("eps_th", alpha * 1e-6 * (t - 293.15), 4e-8),
        ):
            check(
                math.isclose(panel.estimate(key, t).value, expected_si, rel_tol=1e-12),
                (key, t, expected_si),
            )
            n += 1
            x = m.estimate(key, t)
            check(
                math.isclose(x.value, expected_si, rel_tol=0, abs_tol=tolerance),
                (key, x.value, expected_si),
            )
            n += 1
    return n


def _transport(doc):
    """Check the vector marks, minus/plus caps, rendered centers and strain independently."""
    import pymupdf

    from opensolids.units import UREG, conversion_factor

    config = {
        "arcs": (
            15,
            271,
            None,
            212.46,
            427.74,
            -200,
            1000,
            371.70,
            260.82,
            13,
            21,
            0.09,
        ),
        "alpha_mean": (
            15,
            253,
            235,
            212.46,
            427.74,
            -200,
            1000,
            371.70,
            260.82,
            13,
            21,
            0.09,
        ),
        "rho": (16, 46, 24, 226.38, 440.88, 0, 500, 192.12, 80.64, 8.55, 8.95, 0.002),
        "cp": (17, 46, 24, 206.28, 423.18, 0, 500, 192.96, 80.52, 390, 450, 0.8),
        "diffusivity": (
            20,
            49,
            19,
            206.28,
            423.18,
            0,
            500,
            192.96,
            80.52,
            80,
            110,
            0.2,
        ),
        "k": (21, 49, 19, 227.64, 440.64, 0, 500, 213.06, 103.56, 280, 380, 0.85),
    }
    check("T0 = 20" in _text(doc, 4) and "450 °C" in _text(doc, 5), "Pintsuk CTE range")
    for ident, m in published("pintsuk10").items():
        cold = ident.endswith("-arcs")
        for d in m.datasets:
            if d.key == "eps_th":
                for (t, _), v in zip(d.original_temperatures, d.values, strict=True):
                    x = m.estimate(
                        "alpha_mean", UREG.Quantity(t, "degC"), units="micrometer/(m*K)"
                    )
                    check(abs((t - 20) * x.value - v) < 1e-8, ("secant", t))
                continue
            params = config["arcs" if cold else d.key]
            pg, mark, caps, x0, x1, left, right, bottom, top, y0, y1, tol = params
            page = doc[pg - 1]
            paths = page.get_drawings()
            scale = 5
            clip = pymupdf.Rect(x0 - 6, top - 8, x1 + 6, bottom + 8)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip)
            rgb = (
                np.frombuffer(pix.samples, dtype=np.uint8)
                .reshape(pix.height, pix.width, pix.n)
                .astype(int)
            )
            mask = (rgb[:, :, 2] - rgb[:, :, 1] > 18) if cold else rgb.max(axis=2) < 64
            for i, ((t, unit), v) in enumerate(
                zip(d.original_temperatures, d.values, strict=True)
            ):
                path = paths[mark + 2 * i]
                rect = path["rect"]
                x, y = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
                temp = left + (right - left) * (x - x0) / (x1 - x0)
                value = y0 + (y1 - y0) * (bottom - y) / (bottom - top)
                check(
                    unit == "degC" and abs(temp - t) < 2 and abs(value - v) < tol,
                    (ident, d.key, t, temp, value, v),
                )
                check(
                    (cold and len(path["items"]) == 3)
                    or (
                        not cold
                        and max(path["fill"]) < 0.01
                        and len(path["items"]) == 1
                    ),
                    ("wrong mark", mark),
                )
                xi = (
                    round((x0 + (t - left) * (x1 - x0) / (right - left)) * scale)
                    - pix.x
                )
                yi = (
                    round((bottom - (v - y0) * (bottom - top) / (y1 - y0)) * scale)
                    - pix.y
                )
                # Some individual coloured symbols sit above the IC square in
                # the rendered figure. Check both nearby black ink and the
                # midpoint of the independent error-bar caps in the vector data.
                if cold:
                    check(
                        mask[yi - 6 : yi + 7, xi - 6 : xi + 7].sum() > 20,
                        ("missing ARCS marker", t),
                    )
                else:
                    check(
                        mask[yi - 16 : yi + 17, xi - 16 : xi + 17].sum() > 20,
                        ("missing IC ink", t, d.key),
                    )
                if caps is not None:
                    bar = paths[caps + 2 * i]["items"][0][1]
                    check(
                        abs((bar.y0 + bar.y1) / 2 - y) < 0.7, ("offset bar", d.key, t)
                    )
                    half = bar.height / 2 * (y1 - y0) / (bottom - top)
                    reading = d.evidence[i][0].uncertainty_SI / conversion_factor(
                        d.unit, d.units
                    )
                    check(abs(half - reading) < tol, (d.key, t, reading, half))
                if cold:
                    # Independent scale in panel a. The rounded coefficient is
                    # more legible than the compact vertical scale in that panel.
                    r = paths[10 + 2 * i]["rect"]
                    eps = (173.25 - (r.y0 + r.y1) / 2) * 0.02 / (173.25 - 80.89)
                    check(abs(eps - (t - 20) * v * 1e-6) < 0.00015, ("panel a", eps))
                yield 1


def _gen3csp(book):
    """Decode the numeric cells independently of any spreadsheet engine."""
    with zipfile.ZipFile(book) as z:
        sheet = ElementTree.fromstring(z.read("xl/worksheets/sheet1.xml"))
        strings = ElementTree.fromstring(z.read("xl/sharedStrings.xml"))
    strings = [s.find("{*}t").text for s in strings]
    cells = {
        c.get("r"): c.find("{*}v").text
        for c in sheet.iterfind(".//{*}c")
        if c.find("{*}v") is not None
    }
    for col, unit in zip(
        "ABCDEFG",
        ("C", "W/m-K", "W/m-K", "J/g-K", "J/g-K", "mm^2/s", "mm^2/s"),
        strict=True,
    ):
        header = strings[int(cells[col + "1"])]
        check(
            f"({unit})" in header and (("95%" in header) == (col in "CEG")),
            (col, header),
        )
    model = osl.get("study:gen3csp-in625")
    checks = 0
    for i in range(2, 22):
        t, k, dk, cp, dc, a, da = (float(cells[f"{col}{i}"]) for col in "ABCDEFG")
        check(math.isclose(k, a * cp * 8.44, rel_tol=1e-13), ("IN625 transport", i))
        for key, val, u, factor in (
            ("k", k, dk, 1.0),
            ("cp", cp, dc, 1000.0),
            ("diffusivity", a, da, 1e-6),
        ):
            sample = model.estimate(key, float(f"{t + 273.15:.2f}"))
            check(
                sample.method == "point"
                and math.isclose(sample.value, val * factor, rel_tol=1e-14)
                and math.isclose(
                    sample.evidence[0].uncertainty_SI, u * factor, rel_tol=1e-14
                ),
                (key, i),
            )
            checks += 2
    return checks


def _grcop_tension(docs):
    """Read by page position, independently of PDF content stream ordering."""
    from statistics import mean, stdev

    n = 0
    d = docs["cooper18"]
    page = d[14].get_text("words")
    seen = set()
    for y in (145, 238, 329, 421, 512):
        for x in range(100, 501, 100):
            row = [w for w in page if abs((w[0] + w[2]) / 2 - x) < 45]
            (sid,) = [w[4] for w in row if abs(w[1] - (y - 49)) < 3]
            vals = sorted([w for w in row if abs(w[1] - y) < 3])
            power, uts, elong = (w[4] for w in vals)
            m = osl.get("study:cooper18-42-" + sid.lower())
            seen.add(m.id)
            params = dict(m.identity.parameters)
            check(
                params["power_W"] == power.split("/")[0] and params["position"] == sid,
                sid,
            )
            if sid != "NE1-2":
                check(params["speed_mm_s"] == power.split("/")[1], sid)
            else:
                check(
                    "speed_mm_s" not in params and "875 NW2-1 NE1-2" in _text(d, 13),
                    sid,
                )
            check((m.identity.treatment == "hip") == (sid != "NW1-1"), sid)
            check(
                math.isclose(
                    m.nominal("sigma_uts")["value"],
                    float(uts) * 6894757.293168,
                    rel_tol=1e-10,
                ),
                sid,
            )
            n += 1
            if sid != "SE2-1":
                check(
                    math.isclose(m.nominal("elongation")["value"], float(elong) / 100),
                    sid,
                )
                n += 1
            else:
                check(elong == "0" and m.identity.held == 1, sid)
    check(
        seen == published("cooper18").keys()
        and "inadvertently excluded from the HIP cycle" in _text(d, 14),
        "Cooper positions",
    )

    d = docs["landes20"]
    data = _text(d, 6)
    for axis, num in (("x", 3), ("z", 4)):
        t = data.split(f"TABLE {num}:")[-1].split("AVG")[0].split("(mm2)")[-1].split()
        check(len(t) == 30, t)
        m = osl.get("study:landes20-42-" + axis)
        for k, index, scale in (("sigma_uts", 1, 1e6), ("E", 3, 1e9)):
            vals = [float(x) for x in t[index::6] if x != "N/A"]
            r = m.nominal(k)
            e = r["evidence"][0]
            check(
                e["n"] == len(vals) and abs(r["value"] / scale - mean(vals)) < 0.0051, k
            )
            # Rounded specimen values give 10.2351 vs printed 10.23 MPa.
            check(abs(e["uncertainty_SI"] / scale - stdev(vals)) < 0.011, k)
            n += 1
    d = docs["barnes22"]
    for j in range(1, 13):
        rows = published("barnes22")
        m = rows[f"study:barnes22-42-tension-{j}"]
        u, y, e = (
            m.nominal(k, units=unit)["value"]
            for k, unit in (
                ("sigma_uts", "ksi"),
                ("sigma_y", "ksi"),
                ("elongation", "%"),
            )
        )
        check(f" {j} {u:.1f} {y:.1f} {e:.1f} " in _text(d, 8), j)
        n += 3
        if j <= 9:
            intervals = _text(d, 9).split("Completion ")[-1].split()
            a = rows[f"study:barnes22-42-lcf-{j}"].nominal("fatigue_cycles")
            check([str(j), str(int(a["value"]))] == intervals[j * 2 - 2 : j * 2], j)
            n += 1
    return n


def _grcop_lcf(doc):
    """Compare the numerical table on slide 17 with the broken-axis plot on slide 10."""
    pix = image(doc, 64)
    check(pix.shape[:2] == (618, 772), "Nf chart changed")
    check(
        "Strain amplitude" in _text(doc, 4) and "R = -1" in _text(doc, 4), "Nf matrix"
    )
    count = 0
    for ts, cases in zip(
        (-195, 20, 200, 400, 600, 800),
        (
            ((7442, 3471), (2503, 1900), (280, 97)),
            ((6758, 2882), (2644, 1457), (610, 40)),
            ((6163, 1203), (3496, 381), (649, 187)),
            ((2468, 787), (1131, 175), (237, 156)),
            ((2290, 283), (843, 160), (244, 49)),
            ((1793, 31), (500, 6), (163, 68)),
        ),
        strict=True,
    ):
        for i, (cycles, spread) in enumerate(cases):
            key = ("0p7", "1p0", "2p0")[i]
            m = osl.get("study:demeneghi24-42-lcf-" + key)
            record = m.statistics("fatigue_cycles", (ts * 100 + 27315) / 100)
            check(
                (record["value"], record["uncertainty"], record["n"])
                == (cycles, spread, 3),
                key,
            )
            # Independently locate every marker. The lower axis uses 200
            # cycle ticks, the upper axis uses 2000. The two meet near 1200.
            x = round(115 + (ts + 200) * 0.6375)
            y = round(
                533.6 - cycles * 0.2155 if cycles < 1200 else 303.9 - cycles * 0.02397
            )
            subset = pix[y - 3 : y + 4, x - 3 : x + 4]
            rgb = np.array(((0, 0, 0), (255, 0, 0), (0, 0, 255))[i])
            check(
                np.sum(np.max(abs(subset - rgb), axis=-1) < 55) >= 7,
                (key, ts, cycles, x, y),
            )
            count += 1
    return count


def _steel(docs):
    printed = _text(docs["bidulsky20"], 7).split("RA 1 (%) ")[1].split(" 1 YS")[0]
    check("195 20 800 0.09 80" in _text(docs["bidulsky20"], 3), "LPBF settings")
    n = 0
    for suffix, name in (("ab", "As-built"), ("sr", "Stress-relieved")):
        m = osl.get("study:bidulsky20-316l-" + suffix)
        rows = [name]
        for T in (298, 77, 4.2):
            rows.append(str(T))
            for k, u in (
                ("sigma_y", "MPa"),
                ("sigma_uts", "MPa"),
                ("uniform_elongation", "%"),
                ("elongation", "%"),
                ("reduction_of_area", "%"),
            ):
                row = m.statistics(k, T, units=u)
                rows.append(f"{row['value']:.0f} ± {row['uncertainty']:.1f}")
                n += 1
        check(" ".join(rows) in printed, suffix)
    doc = docs["weeks22"]
    check("defined as the stress at 0.5 % strain" in _text(doc, 16), "0.5% convention")
    for page, fields in (
        (17, (("E", "GPa"), ("stress_at_005", "MPa"), ("sigma_uts", "MPa"))),
        (18, (("elongation", "%"), ("reduction_of_area", "%"))),
    ):
        text = _text(doc, page)
        for index in range(1, 5):
            m = osl.get(f"study:weeks22-316l-w{index}")
            body = text.split(f" {index} T1 77 ")[1].split(" Δ ")[0]
            rows = ("T1 77 " + body).split()
            while rows:
                specimen, T, *numbers = rows[: 2 + len(fields)]
                rows = rows[2 + len(fields) :]
                for (k, u), v in zip(fields, numbers, strict=True):
                    r = m.estimate(k, int(T), units=u)
                    if specimen == "Avg":
                        value = r.value
                        computed = m.statistics(k, int(T), units=u)
                        check(computed["n"] == (3 if T == "77" else 2), (index, T))
                        check(
                            abs(computed["mean"] - value)
                            <= (0.501 if page == 17 else 0.051),
                            (index, T, k, computed),
                        )
                    else:
                        (evidence,) = (
                            e
                            for e in r.evidence
                            if e.specimen_id == f"W{index}" + specimen
                        )
                        check(evidence.original_unit == u, (specimen, u))
                        value = float(evidence.original_value)
                    check(
                        math.isclose(value, float(v), rel_tol=1e-12),
                        (page, index, T, k, specimen, v),
                    )
                    n += 1
    check(n == 170, "incomplete cryogenic tests")
    return n


def _nickel(docs):
    """Independently extract rows by physical coordinates, including blank and superscript cells."""
    from decimal import Decimal
    from functools import cache

    from opensolids.units import UREG

    prefix = "study:special-metals-"
    n = 0

    @cache
    def words(alloy, page):
        return docs["special-metals-" + str(alloy)][page - 1].get_text("words")

    def row(alloy, page, y, left=0, right=612):
        return [
            r[4]
            for r in sorted(words(alloy, page))
            if left < r[0] < right and abs(r[1] - y) < 3.5
        ]

    def compare(m, k, t, v, u, tu="degF"):
        nonlocal n
        if t == "Room":
            got = m.nominal(k, units=u)["value"]
        else:
            t = int(t)
            kelvin = (
                (Decimal(t) + Decimal("459.67")) * 5 / 9
                if tu == "degF"
                else Decimal(t) + Decimal("273.15")
            )
            r = m.estimate(k, UREG.Quantity(t, tu), units=u)
            check(
                r.temperature_K == float(kelvin) and r.method == "point",
                (m.id, k, t, r),
            )
            got = r.value
        check(math.isclose(got, float(v), rel_tol=1e-11), (m.id, k, t, got, v))
        n += 1

    def expansion(m, t, v):
        compare(m, "alpha_mean", t, float(v) * 1.8, "ppm/K")
        compare(m, "eps_th", t, (int(t) - 70) * float(v), "ppm")

    s = osl.get(prefix + "718-sheet")
    for i in range(8):
        t, e, g, nu = row(718, 1, 633 + 12 * i, 290)
        for key, v, u in (
            ("E_unspecified", e, "Mpsi"),
            ("G_unspecified", g, "Mpsi"),
            ("nu_unspecified", nu, "1"),
        ):
            compare(s, key, t, v, u)

    flat = osl.get(prefix + "718-flat")
    for x0, x1, count in [(50, 300, 13), (305, 570, 8)]:
        for i in range(count):
            t, e, g, nu = row(718, 2, 141 + 12 * i, x0, x1)
            compare(flat, "E_dynamic", t, float(e) * 1e3, "ksi")
            compare(flat, "G_dynamic", t, float(g) * 1e3, "ksi")
            compare(flat, "nu_dynamic", t, nu, "1")

    for i in range(11):
        t, k1, k2, r1, r2, a = row(718, 2, 364 + 12 * i)
        for slug, k, r in (("ann1800", k1, r1), ("aged1800", k2, r2)):
            m = osl.get(prefix + "718-" + slug)
            compare(
                m,
                "k",
                t,
                float(k) * 1055.056 * 0.0254 * 1.8 / (0.3048**2 * 3600),
                "W/(m*K)",
            )
            compare(
                m,
                "electrical_resistivity",
                t,
                float(r) * math.pi * (0.0000254 / 2) ** 2 / 0.3048,
                "ohm*m",
            )
        if a != "-":
            expansion(osl.get(prefix + "718-expansion"), t, a)
    check(
        "(435)" in row(718, 1, 467) and "21°C" in _text(docs["special-metals-718"], 1),
        "cp 718",
    )
    compare(osl.get(prefix + "718-typical"), "cp", 21, 435, "J/(kg*K)", "degC")

    generic = osl.get("table:special-metals-625-nominal")
    check("8.44" in _text(docs["special-metals-625"], 2), "625 density")
    compare(generic, "rho", "Room", 8440, "kg/m^3")
    for i in range(12):
        _, label, value = row(625, 2, 249.4 + 9.2 * i, 105, 310)
        compare(generic, "cp", label[1:].split("°")[0], value[1:-1], "J/(kg*K)", "degC")
    ann = osl.get(prefix + "625-anneal2100")
    for i in range(17):
        f, alpha, _, _, c, _, k, r = row(625, 2, 467.6 + 12.92 * i)
        if k != "-":
            compare(ann, "k", c, k, "W/(m*K)", "degC")
        if r != "-":
            compare(ann, "electrical_resistivity", c, float(r) * 1e-8, "ohm*m", "degC")
        if alpha != "-":
            expansion(osl.get(prefix + "625-expansion"), f, alpha)
    for i in range(9):
        nu1, nu2, t, e1, e2, g1, g2 = row(625, 3, 134.5 + 12.9 * i, 254)
        for name, e, g, nu in (
            (prefix + "625-rod-annealed", e1, g1, nu1),
            ("table:special-metals-625", e2, g2, nu2),
        ):
            m = osl.get(name)
            compare(m, "E_dynamic", t, e, "GPa", "degC")
            compare(m, "G_dynamic", t, g, "GPa", "degC")
            compare(m, "nu_dynamic", t, nu, "1", "degC")

    def tensile(m, t, data, metric=False):
        for k, v in zip(
            ("sigma_uts", "sigma_y", "elongation", "reduction_of_area"),
            data,
            strict=False,
        ):
            u = ("MPa" if metric else "ksi") if k.startswith("sigma_") else "%"
            compare(m, k, t, v, u, "degC" if metric else "degF")

    for j in range(4):
        f, c, _, u, _, s, e, _, ut, _, st, et = row(625, 4, 415.6 + j * 10.8)
        m = osl.get(prefix + "625-bar-" + (f if j else "baseline"))
        tensile(m, "Room", (u, s, e), True)
        if j:
            tensile(m, c[1:-1], (ut, st, et), True)
    for slug, y, rows in (
        ("round-4", 274, 7),
        ("round-5-8", 446, 5),
        ("forging-1800", 608, 4),
        ("forging-1950", 668, 4),
    ):
        for i in range(rows):
            t, *cells = row(718, 10, y + 12 * i)
            tensile(osl.get(prefix + "718-" + slug), t, cells[:4])
    for i in range(17):
        t, u, s, e = row(718, 13, 411 + i * 12, 145, 362)
        if u == "-":
            continue
        slug = ("aa" if i < 8 else "a") + ("-exposed" if t.endswith("b") else "")
        tensile(osl.get(prefix + "718-reduced-" + slug), t.rstrip("b"), (u, s, e))
    for suffix, y, points in (
        ("1-ann", 169, 6),
        ("1-aa", 253, 6),
        ("2-aa", 337, 8),
        ("2-20", 445, 6),
        ("3-30", 529, 8),
        ("3-50", 637, 3),
    ):
        for i in range(points):
            cells = row(718, 14, y + 12 * i, 59, 409)
            if len(cells) == 5:
                t = cells.pop(0)
            orient, *data = cells
            check(orient in ("L", "T") and len(data) == 3, cells)
            tensile(osl.get(prefix + "718-h" + suffix + "-" + orient.lower()), t, data)
    check(n == 518, n)
    return n


def _wires(doc):
    body = _text(doc, 2)
    count = 0
    for suffix, section in (("l", "6.7x11"), ("s", "0.8x1.2")):
        m = osl.get("obs:lt-cucrzr-ccz" + suffix)
        mech, electrical = body.split("TABLE II ELECTRICAL")
        first, second = (
            mech.split("TABLE I TENSILE")[1].split("Al60")[0].split(section + " ")[1:]
        )
        conductivity = electrical.split(section + " ")[1]
        for row in (first, second):
            t, elastic, ys, uts, _, elong = row.split()[:6]
            for key, unit, pair in (
                ("E", "GPa", elastic),
                ("sigma_y", "MPa", ys),
                ("sigma_uts", "MPa", uts),
                ("elongation", "%", elong),
            ):
                v, e = map(float, pair.split("±"))
                stats = m.statistics(key, int(t), units=unit)
                check(
                    math.isclose(stats["value"], v)
                    and math.isclose(stats["uncertainty"], e),
                    (section, key, v, e),
                )
                count += 1
        for t, pair in zip((295, 77), conductivity.split()[:2], strict=True):
            v, e = map(float, pair.split("±"))
            stats = m.statistics("electrical_conductivity", t)
            check(
                math.isclose(stats["value"], 580000 * v)
                and math.isclose(stats["uncertainty"], 580000 * e),
                (section, t, pair),
            )
            count += 1
    return count


def _srm(docs):
    """Recheck fits against the independently tabulated values, including the held conflict."""
    cert = docs["srm-certificate"]
    paper = docs["pichler20"]
    check(
        "(AISI 316)" in _text(cert, 1) and "316L" in _text(paper, 1), "SRM designations"
    )
    chem = " ".join(_text(cert, i + 1) for i in range(len(cert)))
    for cell in (
        "(C) 0.0260",
        "(Mo) 2.188",
        "(Mn) 1.593",
        "(Ni) 12.471",
        "(Cr) 17.803",
        "(Si) 0.521",
    ):
        check(cell in chem, cell)
    dsc = osl.get("study:pichler20-srm1155a-dsc")
    pulse = osl.get("study:pichler20-srm1155a-pulse")
    shape = osl.get("study:pichler20-srm1155a-cylinder")
    check(
        "1675 15" in _text(paper, 6) and "1708 30" in _text(paper, 6),
        "phase temperatures",
    )
    (tr,) = pulse.identity.transitions
    check((tr.minimum_K, tr.maximum_K) == (1675, 1708), "transition")
    check(
        "7904" in _text(paper, 9) and shape.nominal("rho")["value"] == 7904,
        "room density",
    )
    check(
        "822 kJ" in _text(paper, 10)
        and "1112 kJ" in _text(paper, 10)
        and pulse.nominal("latent_heat")["value"] == (1112 - 822) * 1000,
        "latent heat",
    )
    count = 2
    vals = _text(paper, 12).split(" 473 0.528 ")[1].split(" Dcp")[0]
    cells = ("473 0.528 " + vals).split()
    check(len(cells) == 120, "Table 7")
    for i in range(0, len(cells), 3):
        t, cp, err = map(float, cells[i : i + 3])
        s = dsc.statistics("cp", t)
        check(
            math.isclose(s["value"], 1000 * cp)
            and math.isclose(s["uncertainty"], 1000 * err),
            (t, s),
        )
        count += 1
    vals = _text(paper, 11).split("V0 /1 ")[1].split(" D is")[0].split()
    check(len(vals) == 24 * 6, "Table 6")
    mismatch = []
    for j in range(0, len(vals), 6):
        t, h, _, r, rho, _ = map(float, vals[j : j + 6])
        if t < 1700:
            check(abs(pulse.rho(t) - rho) < 1, (t, rho))
            count += 1
        if t >= 1800:
            mismatch.append(8065 - 0.661 * t - rho)
            check(
                not pulse.check_coverage((t, t), ["rho"])["supported"],
                "unreviewed liquid density",
            )
        if t <= 1250 or 1350 <= t <= 1675 or t >= 1708:
            source = dsc if t <= 1250 else pulse
            check(abs(source.value("enthalpy", t, units="kJ/kg") - h) < 1.5, (t, h))
            count += 1
        if 1350 <= t <= 1675 or t >= 1708:
            check(
                abs(pulse.value("electrical_resistivity", t, units="microohm*m") - r)
                < 0.001,
                (t, r),
            )
            check(math.isclose(pulse.cp(t), pulse.derivative("enthalpy", t)), t)
            count += 1
    check(
        len(mismatch) == 11 and min(mismatch) > 17 and max(mismatch) < 19,
        "revisit held density",
    )
    return count


def _alpowder(docs):
    """Check tensile protocol, actual power/speed pair and post-treatment for each group."""
    s = docs["naeem-supplement"]
    check(
        "changed the alloy designation to Al10SiMg" in _text(docs["naeem-review"], 9),
        "alloy designation",
    )
    check(
        "10.3 0.38 0.13 0.114" in _text(s, 3)
        and "perpendicular to BD and along ND" in _text(s, 4),
        "powder or direction",
    )
    table = _text(docs["naeem25"], 2)
    count = 0
    for i in range(1, 5):
        m = osl.get("study:naeem25-hip-" + str(i))
        params = dict(m.identity.parameters)
        p = params["power_W"]
        speed = float(params["speed_mm_s"]) / 1000
        check(f"{i} {p} 140 {speed}" in _text(s, 2), params)
        y, u, e, elastic = [
            m.nominal(k, units=v)["value"]
            for k, v in (
                ("sigma_y", "MPa"),
                ("sigma_uts", "MPa"),
                ("elongation", "%"),
                ("E", "GPa"),
            )
        ]
        check(
            f"{p.zfill(3)} W | {speed} m/s {y:.0f} {u:.0f} {e:.1f} {elastic:.0f}"
            in table,
            i,
        )
        count += 4
    m = osl.get("study:naeem25-hip-insitu")
    check(dict(m.identity.parameters)["parameter_set"] == "3", "selected set")
    for t in (15, 293):
        y, u, eu, et, elastic = [
            m.estimate(k, t, units=v).value
            for k, v in (
                ("sigma_y", "MPa"),
                ("sigma_uts", "MPa"),
                ("uniform_elongation", "%"),
                ("elongation", "%"),
                ("E", "GPa"),
            )
        ]
        check(
            f"{t} K {y:.0f} {u:.0f} {eu:.1f} {et:.1f} {u - y:.0f} {elastic:.0f}"
            in _text(docs["naeem25"], 4),
            t,
        )
        count += 5
    paper = docs["ruzickova22"]
    table = _text(paper, 8).split("HV 10 ")[1]
    check("486 ± 1" in _text(paper, 5) and "488 ± 1" in table, "as-built conflict")
    for code in ("AB", "P", "T", "E", "Z"):
        m = osl.get("study:ruzickova22-alsi-" + code.lower())
        prefix = code + " As-built"
        if code != "AB":
            (op,) = m.identity.steps
            path = "WQ" if op.cooling == "water quench" else "FC to 100 ◦C then AC"
            prefix = f"{code} {op.temperature_K - 273.15:.0f} ◦C/{op.duration_s / 3600:g} h; {path}"
        check(prefix in table, code)
        cells = table.split(prefix)[1].strip().split()
        for j, (key, scale) in enumerate(
            (("sigma_y", 1e6), ("sigma_uts", 1e6), ("vickers_hardness", 9806650))
        ):
            if code == "AB" and key == "sigma_uts":
                continue
            report = m.nominal(key)
            v, _, err = cells[3 * j : 3 * j + 3]
            check(
                math.isclose(report["value"], float(v) * scale)
                and math.isclose(
                    report["evidence"][0]["uncertainty_SI"], float(err) * scale
                ),
                (code, key, v, err),
            )
            count += 1
    return count


def _allen(doc):
    """Compare every original cell by printed location, independently of PDF stream order."""
    b = osl.observations.elevated_aluminum()
    rows = {(r.locator, r.property): r for r in b.find()}
    check(len(rows) == len(b) == 508, "Allen duplicate rows")
    for page, header, code, minimum in (
        (80, "A-1", "5083-h116", 195),
        (81, "A-2", "6061-t651", 145),
        (82, "B-1", "5083-h116", 199),
        (84, "B-3", "6061-t651", 108),
    ):
        tensile = header[0] == "A"
        groups = defaultdict(list)
        for x, y, _, _, v, *_ in doc[page - 1].get_text("words"):
            if minimum < y < 730 and re.fullmatch(r"[0-9.]+(?:E-\d+)?", v):
                groups[next((a for a in groups if abs(a - y) < 2), y)].append((x, v))
        groups = [
            sorted(entries) for _, entries in sorted(groups.items()) if len(entries) > 1
        ]
        check(len(groups) == (44 if tensile else 39), header)
        cols = (
            (
                ("E", 1e9),
                ("sigma_y", 1e6),
                ("sigma_uts", 1e6),
                ("reduction_of_area", 0.01),
            )
            if tensile
            else (("creep_rate_excel", 1), ("creep_rate_matlab", 1))
        )
        for index, entries in enumerate(groups, 1):
            numbers = [v for _, v in entries]
            loc = f"Table {header}, p. {page - 9}, row {index}"
            for (prop, scale), value in zip(
                cols, numbers[1 if tensile else 2 :], strict=True
            ):
                r = rows.pop((loc, prop))
                check(
                    r.condition_id == "allen12-" + code
                    and r.original["value"] == value
                    and r.original["temperature"] == numbers[0]
                    and math.isclose(r.T_K, 273.15 + float(numbers[0]))
                    and math.isclose(r.value_SI, float(value) * scale, rel_tol=1e-14),
                    (loc, prop, value),
                )
                if not tensile:
                    check(r.loading["stress_MPa"] == numbers[1], loc)
    check(
        not rows and all("0.02%" in _text(doc, i) for i in (36, 41)),
        "Allen offset or incomplete verification",
    )
    return len(b)


def _tmf(doc):
    """A property of a panel test, with no single isothermal temperature."""
    rows = osl.observations.surface_tests().find(source_id="kringe23")
    check(
        len(rows) == 2 and "Laser-heated wall thickness 1 mm" in _text(doc, 2),
        "panel thickness",
    )
    settings = _text(doc, 5)
    check(
        "800 ± 3 K" in settings and "24.25 MW/m2" in settings and "200 s" in settings,
        "panel targets",
    )
    for r in rows:
        n = int(r.value)
        alloy = r.condition.material
        after = (
            _text(doc, 10)
            .rsplit("the beginning", 1)[-1]
            .replace("10 DOI: 10.13009/EUCASS2023-922", "")
        )
        if alloy == "Cu-HCP":
            check(
                after.endswith("Cu-HCP withstood ")
                and "151 laser cycles" in _text(doc, 11)
                and n == 151,
                "Cu-HCP",
            )
            check("last cycle 151" in _text(doc, 9), n)
        else:
            check(
                f"{alloy} withstood {n} cycles" in _text(doc, 11)
                and f"Cycle {n} after crack" in _text(doc, 9),
                alloy,
            )
        check(
            r.T_K is None
            and r.loading["nominal_flow_per_channel_g_per_s"] + " ± 0.5 g/s"
            in settings,
            alloy,
        )
    return len(rows)


def _hemispherical(doc):
    # Fig. 9, independent raster control using ink extents and physical tick separations.
    pixels = image(doc, 539)
    check(
        pixels.shape == (790, 946, 3) and "hemispherical" in _text(doc, 15),
        "Fig. 9 image",
    )
    R, G, B = pixels.transpose(2, 0, 1)
    count = 0
    for code, mask, lo in (
        ("LMD1", (B > R + 80) & (B > G + 40), 1),
        ("LMD2", (R > G + 64) & (G > B + 65), 1),
        ("AR", (G > R + 65) & (G > B + 50), 2),
        ("MAC", (R > G + 84) & (G < 99), 2),
    ):
        m = osl.get("study:gabirondo25-718-" + code.lower())
        printed = (
            _text(doc, 7).rsplit("Table 3", 1)[1].split(" " + code + " ")[1].split()[:3]
        )
        check(
            [
                float(dict(m.identity.parameters)[key + "_um"])
                for key in ("Sa", "Sq", "Sz")
            ]
            == list(map(float, printed)),
            code,
        )
        (d,) = m.datasets
        check(len(d.values) == 10 - lo and len(d.temperatures) == len(d.values), code)
        for i in range(lo, 10):
            # x = 0, 200, ..., 1000 C. y = 0.2, 0.4, ... 1.0.
            x = round(159 + i * (908.5 - 159) / 10)
            bar = np.nonzero(mask[150:600, x - 1 : x + 2].any(axis=1))[0] + 150
            check(len(bar) > 3, (code, i))
            base = 522 + (522 - 117) / 4
            sy = (522 - 117) / 0.8
            point = m.estimate("emissivity", (10000 * i + 27315) / 100)
            v = point.value
            lower = (base - (bar.max() + 0.5)) / sy
            upper = (base - (bar.min() - 0.5)) / sy
            if code == "LMD1" and i in (1, 2):
                line = np.where(mask[150:600, x + 5 : x + 8])[0] + 150
                middle = (base - line.mean()) / sy
                u = middle - lower
            else:
                middle = (upper + lower) / 2
                u = (upper - lower) / 2
            check(abs(v - middle) < 0.006, (code, i, v, middle))
            actual = point.evidence[0].uncertainty_SI
            if actual is None:
                check(code == "MAC" and i == 4 and len(bar) <= 8, "unresolved bar")
            else:
                check(abs(actual - u) < 0.006, (code, i, u, actual))
            count += 1
    return count


def _ir_camera(doc):
    # Match arbitrary-order observation records to all centres and both vertical arms.
    # Plot coordinates calibrated from major ticks. Mask the three-series legend.
    page = doc[10]
    paths = page.get_drawings()
    check("56 emissivity measurements" in _text(doc, 11), "Song Fig. 8")
    x0 = paths[6]["rect"].x0
    y0 = paths[23]["rect"].y0
    sx = (paths[18]["rect"].x0 - x0) / 600
    sy = (y0 - paths[40]["rect"].y0) / 0.08
    check(0.548 < sx < 0.551 and 2610 < sy < 2625, "Fig. 8 axes")
    n = 0
    for code, color, total in (
        ("beam1", (0, 0, 0), 32),
        ("beam2", (0, 0, 1), 16),
        ("plate", (0, 1, 0), 8),
    ):
        m = osl.get("obs:song26-cucrzr-" + code)
        marks = [
            p["rect"]
            for p in paths
            if p["type"] == "f"
            and p["fill"] == color
            and not paths[315]["rect"].contains(p["rect"])
        ]
        bars = [
            p["rect"]
            for p in paths
            if p["type"] == "s"
            and p["color"] == color
            and p["rect"].y0 > 133
            and p["rect"].y1 < 270
            and p["rect"].x0 > 166
            and abs(p["rect"].x0 - 368.76) > 0.01
        ]
        pending = list(m.observations())
        check(len(marks) == len(pending) == total, (code, len(marks), len(pending)))
        for rect in marks:
            x, y = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
            t = (x - x0) / sx
            e = 0.02 + (y0 - y) / sy
            # Identical centres can have distinct uncertainty bars. Pair arms
            # around this centre and test both independently of the mark order.
            pairs = []
            for h, r in enumerate(bars[:-1]):
                up, down = r, bars[h + 1]
                if (
                    up.width == down.width == 0
                    and abs(up.x0 - x) < 0.05
                    and abs(down.x0 - x) < 0.05
                    and abs(up.y1 - y + rect.height / 2) < 0.25
                    and abs(down.y0 - y - rect.height / 2) < 0.25
                ):
                    pairs.append((h, (down.y1 - up.y0) / 2 / sy))
            check(pairs, (code, t, "bar"))
            h, dy = pairs[0]
            matches = [
                r
                for r in pending
                if abs(float(r.original["temperature"]) - t) < 0.75
                and abs(r.value - e) < 0.0008
                and abs(r.uncertainty - dy) < 0.00035
            ]
            check(len(matches) == 1, (code, t, e, dy))
            row = matches[0]
            pending.remove(row)
            dx = row.history["temperature_half_bar_K"]
            if dx is not None:
                # The vector arms start on the symbol edge. Very short bars
                # point inward, so the extrema of their *boxes* are misleading.
                sides = [
                    p["items"][0][-1].x
                    for p in paths
                    if p["type"] == "s"
                    and p["color"] == color
                    and p["rect"].height == 0
                    and abs(p["rect"].y0 - y) < 0.1
                    and abs(
                        abs(p["items"][0][1].x - x)
                        - rect.width / (4 if code == "plate" else 2)
                    )
                    < 0.35
                ]
                check(
                    any(
                        abs((b - a) / 2 / sx - dx) < 0.4
                        for a in sides
                        for b in sides
                        if a < x < b
                    ),
                    (code, t, sides, dx),
                )
            del bars[h : h + 2]
            n += 1
        check(not pending, code)
    return n


def _kasperovich(doc):
    text = _text(doc, 28)
    check(
        "0° (horizontal)" in text
        and "90° (vertical)" in text
        and "vertically (0◦) and horizontally (90◦)" in _text(doc, 15),
        "revisit Table 3 conflict",
    )
    check(
        "720 ◦C for 8 h" in _text(doc, 3) and "0.1 GPa for 4 h" in _text(doc, 4),
        "check heat cycles",
    )
    rows = re.findall(r"(?<![0-9])(0|45|90)° ((?:[\d.]+ ± [\d.]+\s*){4})", text)
    check(len(rows) == 18, len(rows))
    count = 0
    for j, group in enumerate(("AB", "DA", "H", "H+DA", "HIP", "HIP+DA")):
        check(group + " 0° " + rows[3 * j][1].strip() in text, group)
        for i, angle in enumerate((0, 45, 90)):
            a, values = rows[3 * j + i]
            check(a == str(angle), a)
            m = osl.get(
                f"study:kasperovich25-718-{group.lower().replace('+', '-')}-{angle}"
            )
            expected = re.findall(r"([\d.]+) ± ([\d.]+)", values)
            for (key, scale), (v, u) in zip(
                (
                    ("sigma_y", 1e6),
                    ("sigma_uts", 1e6),
                    ("E", 1e9),
                    ("elongation", 0.01),
                ),
                expected,
                strict=True,
            ):
                r = m.nominal(key)
                (ev,) = r["evidence"]
                check(
                    math.isclose(r["value"], float(v) * scale)
                    and math.isclose(ev["uncertainty_SI"], float(u) * scale)
                    and ev["n"] == 3,
                    (m.id, key, r["value"], v, u),
                )
                count += 1
    return count


def _copper_heat(docs):
    doc = docs["singh04"]
    check(
        "at 50 and 300oC" in _text(doc, 7)
        and "0.2% engineering stress" in _text(doc, 9),
        "Risø control selection",
    )
    rows = _text(doc, 9).split("εt Temp. (%) ")[1].split(" 1360 ")[0].split()
    check(len(rows) == 14 * 9 and rows[58:60] == ["60", "60"], "Risø control columns")
    count = 0
    tag = None
    temperature = None
    for i in range(14):
        if rows[i + 14] in ("PA", "HT1", "HT2"):
            tag = rows[i + 14]
        if rows[i + 56].isdigit():
            temperature = int(rows[i + 56])
        if temperature == 60:
            check(rows[i] in {"1382", "1384"}, rows[i])
            continue
        check(rows[i + 28] == rows[i + 42] == "-", rows[i])
        m = osl.get("study:singh04-cucrzr-" + tag.lower())
        for j, (key, scale) in enumerate(
            (
                ("sigma_y", 1e6),
                ("sigma_uts", 1e6),
                ("uniform_elongation", 0.01),
                ("elongation", 0.01),
            ),
            5,
        ):
            r = m.estimate(key, 273.15 + temperature)
            cells = {e.specimen_id: e.original_value for e in r.evidence}
            check(
                cells[rows[i]] == rows[i + j * 14]
                and math.isclose(
                    r.value, scale * sum(map(float, cells.values())) / len(cells)
                ),
                (m.id, key, rows[i], cells),
            )
            count += 1
    doc = docs["zhang26"]
    check(
        "ten indentations" in _text(doc, 5) and "gauge length of 1 mm" in _text(doc, 5),
        "Zhang methods",
    )
    source = _text(doc, 9).split("Outer Medial Inner ")[1]
    positions = re.findall(
        r"(?:(\d+) MW m−2 for (\d+) cycles |As-HIPed )?(/|Top|Mid|Bot) ((?:[\d.]+ ± [\d.]+\s*){3})",
        source,
    )
    check(len(positions) == 13, len(positions))
    tag = "hip"
    for flux, n, loc, values in positions:
        if flux:
            tag = f"{flux}-{n}"
        loc = "all" if loc == "/" else loc.lower()
        for depth, (v, u) in zip(
            ("outer", "medial", "inner"),
            re.findall(r"([\d.]+) ± ([\d.]+)", values),
            strict=True,
        ):
            m = osl.get(f"study:zhang26-cucrzr-{tag}-{loc}-{depth}")
            r = m.nominal("vickers_hardness")
            (ev,) = r["evidence"]
            check(
                ev["n"] == 10
                and math.isclose(r["value"], float(v) * 9806650)
                and math.isclose(ev["uncertainty_SI"], float(u) * 9806650),
                (m.id, v, u),
            )
            count += 1
    top = _text(doc, 11).split("UEL,% ")[1]
    cases = re.findall(
        r"(?:As-HIPed|(\d+) MW m−2–(\d+) cycles) ([\d.]+) ([\d.]+) ([\d.]+)", top
    )
    check(len(cases) == 4, len(cases))
    for flux, n, ys, uts, uel in cases:
        tag = f"{flux}-{n}" if flux else "hip"
        m = osl.get(f"study:zhang26-cucrzr-{tag}-top-tensile")
        for key, v, scale in (
            ("sigma_y", ys, 1e6),
            ("sigma_uts", uts, 1e6),
            ("uniform_elongation", uel, 0.01),
        ):
            check(
                math.isclose(m.nominal(key)["value"], float(v) * scale), (m.id, key, v)
            )
            count += 1
    return count


def _bond_charts(doc):
    # Locate marker ink in the final publisher artwork. Figure 11 uses
    # independent abscissas and different ordinates in its two panels.
    ref = osl.get("study:pianese21-cucrzr-ph")
    cu = osl.get("study:pianese21-bond-cucrzr")
    ss = osl.get("study:pianese21-bond-316l")
    a, b, c = image(doc, 73).transpose(2, 0, 1)
    r, g, u = image(doc, 90).transpose(2, 0, 1)
    count = 0
    for m, key, mask, x0, x1, tmax, y0, y1, low, high in (
        (ref, "k", (a > c + 100) & (b > 80), 133, 966, 300, 212, 15, 340, 380),
        (
            cu,
            "joint_k",
            (a < 105) & (c > a + 12) & (b < 120),
            133,
            966,
            300,
            212,
            15,
            340,
            380,
        ),
        (ss, "joint_k", (b > c + 40) & (b > a + 20), 133, 972, 300, 458, 293, 0, 60),
        (ref, "sigma_y", (u > r + 42) & (u > g + 13), 109, 978, 400, 437, 16, 0, 360),
        (ref, "sigma_uts", (r > u + 90) & (r > g + 45), 109, 978, 400, 437, 16, 0, 360),
    ):
        (d,) = (d for d in m.datasets if d.key == key and d.temperatures)
        for (t, unit), v in zip(d.original_temperatures, d.values, strict=True):
            x = round(x0 + t * (x1 - x0) / tmax)
            y = round(y0 + (v - low) * (y1 - y0) / (high - low))
            yy, xx = mask[y - 8 : y + 9, x - 6 : x + 7].nonzero()
            check(
                unit == "degC"
                and len(xx) >= 12
                and abs(np.median(yy) - 8) * abs((high - low) / (y1 - y0))
                <= (2 if tmax == 400 else 1)
                and abs(np.median(xx) - 6) * tmax / (x1 - x0) < 2,
                (m.id, key, t, v, len(xx)),
            )
            count += 1
    check(count == 31, count)
    return count


def _bond_tables(doc):
    raw = _text(doc, 3).split("TABLE III.")[1]
    cells = re.findall(r"([\d.]+) MS/m (\d+) HB", raw)
    check("105 MPa" in _text(doc, 4) and "180 min" in _text(doc, 4), "HIP conditions")
    for suffix, (e, h) in zip(("hip", "hip-sa", "hip-saa"), cells, strict=True):
        m = osl.get("study:pianese21-cucrzr-" + suffix)
        check(
            math.isclose(m.nominal("electrical_conductivity")["value"], float(e) * 1e6)
            and m.nominal("brinell_hardness")["value"] == float(h),
            suffix,
        )
    raw = _text(doc, 7).split("TABLE V.")[1]
    check(
        "standard deviation" in raw and "proportionality" in _text(doc, 6),
        "Check basis",
    )
    rows = re.findall(r"(\d{3}) . (\d)\b", raw)
    for code, (v, s) in zip(
        ("bond-316l", "bond-cucrzr", "cucrzr-ph"), rows, strict=True
    ):
        prop = "joint_uts" if "bond" in code else "sigma_uts"
        r = osl.get("study:pianese21-" + code).nominal(prop)
        check(
            r["value"] == float(v) * 1e6
            and r["evidence"][0]["uncertainty_SI"] == float(s) * 1e6,
            code,
        )
    return 9


def _zeng_density(docs):
    for tag, page in (("zeng21", 2), ("zeng-manuscript", 2)):
        text = _text(docs[tag], page)
        cells = re.findall(r"(8\.\d+) *± *(0\.\d+)", text)
        for axis, (rho, u) in zip(
            ("horizontal", "angled", "vertical"), cells, strict=True
        ):
            m = osl.get(f"study:zeng21-{axis}-run1")
            r = m.nominal("rho")
            check(
                math.isclose(r["value"], float(rho) * 1000)
                and math.isclose(r["evidence"][0]["uncertainty_SI"], float(u) * 1000),
                axis,
            )
    return 3


def _zeng_paths(docs):
    # Independent tick calibrations from the NSF final and NTRS manuscript.
    # x at 0/1000 °C, y at the low/high tick, tick values in the chart units.
    axes = (
        {
            "cp": (169.5, 944.5, 628.5, 31.5, 0.15, 0.65),
            "diffusivity": (166, 946, 1308, 787, 20, 120),
            "k": (163.5, 942.5, 2105, 1476, 0, 500),
            "age1": (178.5, 869.5, 582.5, 67, 40, 120),
            "age2": (1124.5, 1818.5, 583, 67, 40, 120),
        },
        {
            "cp": (133.5, 742.5, 503.5, 35, 0.15, 0.65),
            "diffusivity": (130.5, 743, 1037.5, 628.5, 20, 120),
            "k": (128.5, 740, 1663.5, 1168.5, 0, 500),
            "age1": (136.5, 657, 443, 55.5, 40, 120),
            "age2": (848.5, 1371.5, 443.5, 55.5, 40, 120),
        },
    )
    colors = {
        "vertical1": (0, 0, 0),
        "angled1": (255, 0, 0),
        "horizontal1": (0, 0, 255),
        "vertical2": (128, 128, 0),
        "angled2": (128, 128, 128),
        "horizontal2": (128, 0, 0),
        "420": (255, 0, 0),
        "500": (0, 0, 255),
        "575": (0, 128, 128),
        "650": (255, 0, 255),
    }
    scales = {"cp": 0.007, "k": 5, "diffusivity": 1.5}
    sources = (
        (image(docs["zeng21"], 3), image(docs["zeng21"], 8)),
        (image(docs["zeng-manuscript"], 36), image(docs["zeng-manuscript"], 42)),
    )
    count = 0
    for ident, m in published("zeng21").items():
        group, run = ident.split("-")[-2:]
        aged = group.isdigit()
        color = colors[group if aged else group + run[-1]]
        for d in m.datasets:
            if not d.temperatures:
                continue
            for (t, unit), v in zip(d.original_temperatures, d.values, strict=True):
                for i, art in enumerate(sources):
                    x0, x1, y0, y1, low, high = axes[i][
                        "age" + run[-1] if aged else d.key
                    ]
                    x = round(x0 + t / 1000 * (x1 - x0))
                    y = round(y0 + (v - low) / (high - low) * (y1 - y0))
                    window = art[aged][y - 9 : y + 10, x - 7 : x + 8]
                    yy, _xx = (np.max(abs(window - color), axis=2) < 55).nonzero()
                    check(
                        unit == "degC"
                        and len(yy) > (15 if i else 25)
                        and abs(np.median(yy) - 9) * (high - low) / (y0 - y1)
                        <= scales[d.key],
                        (
                            i,
                            ident,
                            d.key,
                            t,
                            v,
                            len(yy),
                            np.median(yy) if len(yy) else "-",
                        ),
                    )
                count += 1
    return count


def _fracture_and_shear(doc, manuscript):
    check(
        "Update 1" in _text(doc, 1)
        and "Out of 43 specimens tested, only in 8 cases (all at 77 K)"
        in _text(doc, 52),
        "TN 2230 errata update",
    )
    check(
        "same four lots" in _text(doc, 9)
        and "NIST.TN.2229" in _text(doc, 55)
        and "NQ" in _text(doc, 12),
        "cross-report plate identity",
    )
    count = 0
    for n in (2, 3):
        text = _text(doc, 18 + n).split("(MPa) invalidity ")[-1]
        # Check JIc cells only, explicitly requiring N/A in the adjacent JQ column.
        cells = re.findall(r"(W\d-F\d+) (?:\d+\.\d+ ){7}N/A (\d+\.\d+) ", text)
        m = osl.get(f"study:benzing23-316l-w{n}-nq")
        result = m.estimate("J_Ic", 77)
        check(
            len(cells) == 4
            and dict(cells)
            == {e.specimen_id: e.original_value for e in result.evidence},
            cells,
        )
        check(
            math.isclose(result.value, sum(float(v) * 1000 for _, v in cells) / 4), m.id
        )
        count += len(cells)
    root = ElementTree.parse(manuscript)
    text = " ".join(" ".join(root.find(".//body").itertext()).split())
    check(
        "10 cycles" in text
        and "10hrs hold time at 500°C" in text
        and "All tests were performed at room temperature" in text
        and "0.33mm/min" in text,
        "LENS history",
    )
    rows = [" ".join(" ".join(row.itertext()).split()) for row in root.iter("tr")]
    check(
        rows[1:3] == ["Inconel 718 450 0.5 530 250", "GRCop-84 450 0.4 530 100"],
        "LENS parameters",
    )
    for j, (suffix, row) in enumerate(
        zip(("718", "84", "as", "cycled"), rows[4:], strict=True)
    ):
        if j >= 2:
            check(
                row.startswith("Bimetallic joint (" + ("T" if j == 3 else "A") + ")"),
                row,
            )
            props = ("joint_shear", "joint_compressive_yield", "joint_E_compression")
        else:
            check(row.startswith("Inconel 718" if j == 0 else "GRCop-84"), row)
            props = ("shear_strength", "compressive_yield", "E_compression")
        m = osl.get("study:onuike19-lens-" + suffix)
        for k, (v, u), scale in zip(
            props, re.findall(r"([\d.]+) ± ([\d.]+)", row), (1e6, 1e6, 1e9), strict=True
        ):
            r = m.nominal(k)
            check(
                math.isclose(r["value"], float(v) * scale)
                and r["evidence"][0]["n"] == 3
                and math.isclose(r["evidence"][0]["uncertainty_SI"], float(u) * scale),
                (suffix, k),
            )
            count += 1
    calibration = text.split("rods were measured as ")[1].split("respectively")[0]
    for suffix, v in zip(
        ("316l", "360", "6061"), re.findall(r"(\d+) *MPa", calibration), strict=True
    ):
        check(
            osl.get("study:onuike19-rod-" + suffix).nominal("shear_strength")["value"]
            == float(v) * 1e6,
            suffix,
        )
        count += 1
    return count


def _liang_table(doc):
    actual = re.findall(r"([\d.]+)℃", _text(doc, 4).split("Table 1.")[-1])
    check(actual == ["102.87", "201.98", "300.9"], actual)
    rows = re.findall(
        r"(\d\.\d\d) (\d{4,5})\b", _text(doc, 5).split("The TCC results")[0]
    )
    check(
        len(rows) == 15 and "measurement errors are less than 10%" in _text(doc, 6),
        "pressure table",
    )
    for j, (p, h) in enumerate(rows):
        pa = round(float(p) * 1000000)
        m = osl.get("SS316L / CuCrZr", pressure_Pa=pa)
        r = m.estimate(
            "contact_conductance", osl.units.UREG.Quantity(float(actual[j % 3]), "degC")
        )
        check(
            r.value == int(h)
            and dict(m.identity.parameters)["pressure_original"] == p + " MPa",
            (p, h, r),
        )
    return len(rows)


def _liang_errors(doc):
    r, g, b = image(doc, 79).transpose(2, 0, 1)
    colors = (
        (r > g + 85) & (r > b + 85),
        (b > r + 58) & (b > g + 30),
        (g > r + 39) & (g > b + 48),
    )
    count = 0
    for j in range(3):
        group = sorted(
            (
                m
                for m in published("liang19").values()
                if round(m.datasets[0].temperatures[0] - 273.15, -1) == 100 * (j + 1)
            ),
            key=lambda m: m.identity.pressure_Pa,
        )
        for p, m in zip((1, 2.5, 5, 7.5, 10), group, strict=True):
            (d,) = m.datasets
            ev = d.evidence[0][0]
            if j == 1 and p in (5, 7.5):
                check(ev.uncertainty_SI is None, m.id)
                continue
            x = round(134 + 674 * p / 10)
            y, _ = colors[j][80:397, x - 7 : x + 8].nonzero()
            error = (443 - (np.median(y) + 80)) * 12 / 407
            check(
                len(y) > 90
                and abs(ev.uncertainty_SI * 100 / d.values[0] - error) < 0.2,
                (m.id, p, error, len(y)),
            )
            count += 1
    return count


def _traver(doc):
    s = _text(doc, 3)
    check(
        "0.2 and 0.4 bar" in s
        and "157 K" in s
        and "except the test interface" in _text(doc, 2),
        "ALBA contact states",
    )
    pairs = re.findall(
        r"(0\.[24]) (\d{4})", s.split("Table 1:")[1].split("Results:")[0]
    )
    for p, h in pairs:
        check(osl.get("Cu / Cu", pressure_Pa=float(p) * 1e5).contact(157) == int(h), p)
    # Extract Table 2 by visual columns. PDF reading order interleaves the last two rows.
    cells = doc[2].get_text("words")
    data = sorted(
        (round(w[1]), w[0], int(w[4]))
        for w in cells
        if 154 < w[1] < 200
        and w[0] > 300
        and w[4] in {"110", "147", "170", "2422", "2576", "2674"}
    )
    check(len(data) == 6 and len(pairs) == 2, (data, pairs))
    m = osl.get("Cu / Cu", pressure_Pa=4e4)
    for j in (0, 2, 4):
        y, x, t = data[j]
        y2, x2, h = data[j + 1]
        check(abs(y - y2) <= 1 and x < x2 and m.contact(t) == h, (t, h))
    return 5


def _singh05(doc):
    """Reconstruct only unirradiated rows from page geometry, independent of the transcription."""
    records = {r.locator: r for r in osl.observations.copper_fatigue().find()}
    matched = 0
    state = temp = None
    for page in range(22, 28):
        strain = page < 24
        table = "A1" if strain else "A2"
        rows = defaultdict(list)
        for x, y, _, _, word, *_ in doc[page].get_text("words"):
            if {22: 325, 24: 174}.get(page, 50) < y < 770:
                line = next((v for v in rows if abs(v - y) < 2), y)
                rows[line].append((x, word))
        i = 0
        for y, raw in sorted(rows.items()):
            vals = [v for _, v in sorted(raw)]
            if len(vals) == 1 and vals[0] == "Outokumpu":
                continue
            if vals[0] == "CuCrZr":
                vals = vals[1:]
            check(len(vals) == (9 if strain else 7), (page, y, vals))
            label, dose, irr, t, hold, *rest = vals
            if label in ("PA", "HT1", "HT2"):
                state = label.lower()
            if t.isdigit():
                temp = int(t)
            if dose != "0":
                continue
            check(irr == "-", (page, y))
            i += 1
            key = f"Table {table}, p. {page}, zero-dose CuCrZr row {i} on page"
            row = records.pop(key)
            check(
                row.T_K == temp and row.condition_id == "singh05-cucrzr-" + state, key
            )
            check(
                row.loading["hold_per_extreme_s"] == hold
                and row.value_SI == int(rest[-1].rstrip("+"))
                and row.right_censored == rest[-1].endswith("+"),
                key,
            )
            names = (
                (
                    "strain_amplitude_pct",
                    "plastic_amplitude_pct_as_printed",
                    "elastic_amplitude_pct_as_printed",
                )
                if strain
                else ("stress_amplitude_MPa",)
            )
            check([row.loading[v] for v in names] == rest[:-1], key)
            matched += 1
    check(not records and matched == 117, records.keys())
    return matched


def _degroh07(doc):
    """Match cells by physical coordinates, including blank fields on rotated tables."""
    db = osl.observations.nasa_rods()
    checked = 0
    columns = {
        "sigma_uts": (20, 151, 242, (486, 430, 374, 318, 258, 200, 144, 90)),
        "sigma_y": (20, 395, 489, (484, 428, 367, 308, 250, 196, 140, 89)),
        "elongation": (21, 174, 269, (427, 377, 324, 270, 219, 172, 126, 83, 526, 476)),
        "reduction_of_area": (21, 428, 523, (493, 437, 377, 317, 261, 205, 148, 92)),
        "compressive_yield": (22, 286, 348, (538, 477, 414, 352, 294, 234, 167, 100)),
    }
    groups = ("amzirc", "glidcop", "cucrzr", "cucr", "84hip")
    for prop, (num, lo, hi, centers) in columns.items():
        cells = doc[num].get_text("words")
        rows = [
            (x, t)
            for x, y, _, _, t, *_ in cells
            if lo - 1 < x < hi + 1
            and 665 < y < 700
            and re.fullmatch(r"[0-9]+(?:\.0)?", t)
        ]
        check(len(rows) == (5 if num == 22 else 7), rows)
        for x, t in rows:
            for j, center in enumerate(centers):
                code = groups[j // 2]
                tag = "935" if j % 2 else "ar"
                values = [
                    v
                    for xx, y, _, _, v, *_ in cells
                    if abs(x - xx) < 1 and abs(y - center) < 9
                ]
                if not values:
                    continue
                cid = f"degroh07-{code}-{tag}"
                if code == "glidcop" and prop == "sigma_y":
                    prior = db.get(
                        condition_id=cid,
                        property="sigma_uts",
                        temperature=round(float(t) + 273.15, 2),
                    )
                    check(
                        values == [prior.original["value"]]
                        and not db.find(condition_id=cid, property=prop),
                        cid,
                    )
                    continue
                r = db.get(
                    condition_id=cid,
                    property=prop,
                    temperature=round(float(t) + 273.15, 2),
                )
                check(
                    [r.original["value"]] == values and r.original["temperature"] == t,
                    (cid, prop, t, values),
                )
                checked += 1
    check(checked == 216, checked)
    cells = doc[30].get_text("words")
    coeff = doc[32].get_text("words")
    for j, (temp, tag, centers) in enumerate(
        (
            (500, "ar", (681, 624, 560)),
            (500, "935", (521, 465, 403)),
            (650, "ar", (360, 303, 241)),
            (650, "935", (198, 142, 79)),
        )
    ):
        cid = "degroh07-cucrzr-" + tag
        a, n = [
            v
            for x, y, _, _, v, *_ in coeff
            if x > 259 and abs(y - (338 + 15 * j)) < 1.5
        ]
        pairs = []
        for x, y, _, _, stress, *_ in cells:
            if 335 < x < 435 and abs(y - centers[0]) < 7:
                (life,), (rate,) = (
                    tuple(
                        w
                        for xx, yy, _, _, w, *_ in cells
                        if abs(xx - x) < 1 and abs(yy - center) < 10
                    )
                    for center in centers[1:]
                )
                matches = [
                    r
                    for r in db.find(condition_id=cid, temperature=temp + 273.15)
                    if r.loading.get("stress_MPa") == stress
                ]
                check(
                    {r.property: r.original["value"] for r in matches}
                    == {"creep_rupture_time": life, "steady_creep_rate": rate},
                    (cid, temp, stress),
                )
                check(
                    all(
                        (r.loading["A_per_s_MPa_to_minus_n"], r.loading["exponent"])
                        == (a, n)
                        for r in matches
                    ),
                    cid,
                )
                pairs.append((float(stress), float(rate)))
                checked += 2
        X, Y = np.log(np.array(pairs)).T
        slope, log_a = np.polyfit(X, Y, 1)
        check(
            abs(slope - float(n)) < 0.0000051
            and math.isclose(math.exp(log_a), float(a), rel_tol=0.00015),
            (cid, temp),
        )
    check(checked == len(db), checked)
    return checked + 8


def _ellis_fits(doc, cr):
    """Check printed regressions against independent plots and control points."""
    # PDF page, condition, property, first/last stroke, axes, maximum ordinate.
    # All horizontal axes end at 1200 K, except the reduction-of-area
    # graph on p. 20 starts at 200 K. Read axis units, not swapped captions.
    graphs = (
        (23, "extruded", "sigma_y", 172, 185, (116.76, 190.86, 261.18, 336.12), 350),
        (23, "extruded", "elongation", 889, 889, (137.04, 420.12, 279.48, 563.58), 35),
        (
            23,
            "extruded",
            "reduction_of_area",
            1188,
            1188,
            (346.68, 419.76, 490.74, 564.72),
            100,
        ),
        (24, "hip", "sigma_y", 136, 137, (107.70, 156.18, 270.06, 318.12), 350),
        (24, "hip", "elongation", 493, 494, (361.56, 154.80, 524.04, 318.00), 35),
        (
            24,
            "hip",
            "reduction_of_area",
            744,
            745,
            (238.92, 421.98, 423.12, 606.78),
            100,
        ),
        (
            29,
            "extruded-935",
            "sigma_y",
            171,
            171,
            (106.80, 120.48, 259.50, 272.46),
            350,
        ),
        (
            29,
            "extruded-935",
            "sigma_uts",
            556,
            556,
            (348.24, 104.16, 511.50, 266.94),
            800,
        ),
        (
            29,
            "extruded-935",
            "elongation",
            938,
            950,
            (115.32, 352.98, 267.96, 505.68),
            35,
        ),
        (
            29,
            "extruded-935",
            "reduction_of_area",
            1260,
            1260,
            (339.24, 357.72, 490.38, 508.56),
            100,
        ),
        (30, "hip-935", "sigma_y", 136, 137, (104.70, 136.50, 256.56, 287.82), 350),
        (30, "hip-935", "elongation", 823, 824, (109.20, 377.52, 260.34, 529.20), 35),
        (
            30,
            "hip-935",
            "reduction_of_area",
            1085,
            1086,
            (339.42, 378.36, 490.62, 529.38),
            100,
        ),
    )
    pages = {n: doc[n - 1].get_drawings() for n in (23, 24, 29, 30)}
    count = 0
    for n, state, key, first, last, (x0, y0, x1, y1), scale in graphs:
        m = osl.get("study:ellis12-84-" + state)
        start = 200 if n == 24 and key == "reduction_of_area" else 0
        nodes = [
            item[-1]
            for path in pages[n][first : last + 1]
            for item in path["items"]
            if item[0] == "l"
        ]
        t = np.asarray(
            [start + (pt.x - x0) / (x1 - x0) * (1200 - start) for pt in nodes]
        )
        y = np.asarray([(y1 - pt.y) / (y1 - y0) * scale for pt in nodes])
        xs = [350, 475, 675, 735, 1000]
        if not state.startswith("hip"):
            xs = [80, 200] + xs
        check(
            np.all(np.diff(t) > -0.01) and min(t) <= min(xs) and max(t) >= max(xs),
            (n, key),
        )
        obs = np.interp(xs, np.maximum.accumulate(t), y)
        expected = m.value(key, xs, units="MPa" if key.startswith("sigma") else "%")
        diff = np.abs(obs - expected)
        # Resolution of the PDF chart and precision of the printed coefficients.
        # The HIP ductility fits use only three significant figures. Bounds
        # below sum half a last printed unit per term, in percent or MPa.
        if state.startswith("hip"):
            half_digit = {
                "sigma_y": (0.05, 0.0005, 5e-7),
                "elongation": (0.005, 0.0005, 5e-7, 5e-10),
                "reduction_of_area": (0.05, 0.0005, 5e-6, 5e-10),
            }[key]
            tolerance = scale * 0.001 + np.polynomial.polynomial.polyval(
                np.array(xs, dtype=float), half_digit
            )
        else:
            tolerance = scale * 0.001
        check(np.all(diff <= tolerance), (n, state, key, diff))
        count += len(xs)
    # Eq. 7b on p. 27 conflicts with the plotted HIP/braze curve. No correction
    # based on guessing an exponent. Confirm the mismatch and absence.
    check(
        436.3 - 0.365 * 1073 - 1.09e-4 * 1073**2 < 0
        and "sigma_uts"
        not in osl.get("study:ellis12-84-hip-935").available_properties(),
        "Eq. 7b",
    )
    # Coordinates in the scan at 1.15x, clockwise from bottom left.
    # Calibrate the small rotation of each scanned plot and the log T axis
    # of Fig. 4 independently. No extra source observations are generated.
    panels = [
        (
            9,
            "diffusivity",
            "cm^2/s",
            (154, 324, 149, 63, 522, 52, 527, 315),
            (200, 1400, 0.6, 0.9),
            [400, 550, 725, 900, 1050],
        ),
        (
            10,
            "cp",
            "J/(g*K)",
            (125, 328, 133, 56, 521, 64, 514, 335),
            (0, 1400, 0.30, 0.52),
            [215, 400, 575, 790, 925, 1050],
        ),
        (
            12,
            "k",
            "W/(m*K)",
            (178, 309, 179, 56, 476, 57, 476, 311),
            (100, 1000, 240, 360),
            [100, 130, 190, 240, 350, 625, 820, 1050],
        ),
        (
            13,
            "electrical_resistivity",
            "microohm*cm",
            (144, 285, 144, 31, 506, 31, 506, 285),
            (0, 500, 0, 5),
            [125, 220, 300, 400, 465],
        ),
        (
            15,
            "eps_th",
            "1",
            (155, 313, 154, 59, 513, 57, 514, 310),
            (0, 1400, -0.50, 2.0),
            [125, 250, 425, 600, 850, 1000, 1200],
        ),
    ]
    m = osl.get("study:ellis12-84-extruded")
    import pymupdf

    for n, key, unit, box, (lo, hi, mn, mx), temps in panels:
        clip = (40, 57, 540, 335) if n == 13 else (35, 35, 555, 365)
        pm = cr[n - 1].get_pixmap(
            matrix=pymupdf.Matrix(1.15, 1.15),
            clip=pymupdf.Rect(*clip),
            colorspace=pymupdf.csGRAY,
        )
        scan = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width)
        p, q, r, s = np.array(box).reshape(4, 2)
        for t in temps:
            u = math.log10(t / lo) if key == "k" else (t - lo) / (hi - lo)
            y = m.value(key, t, units=unit)
            if key == "eps_th":
                raw293 = -0.3287 + 2.265e-4 * 293**1.285
                y = raw293 + (100 + raw293) * y
            v = (y - mn) / (mx - mn)
            xpx, ypx = np.rint(
                (1 - v) * ((1 - u) * p + u * s) + v * ((1 - u) * q + u * r)
            ).astype(int)
            distance = min(
                abs(int(yy) - ypx)
                for yy in np.nonzero(np.min(scan[:, xpx - 1 : xpx + 2], axis=1) < 100)[
                    0
                ]
            )
            check(distance <= (4 if key == "k" else 2), (n, key, t, distance))
            count += 1
    return count


def _joints(docs, xml):
    page = _text(docs["tahtinen98"], 8)
    specimens = re.findall(r"TL - - (\d+) F (\d+) (\d+) ([\d.]+) ([\d.]+) [\d.]+", page)
    m = osl.get("study:tahtinen98-cucrzr-f")
    check(len(specimens) == 3, "VTT Table 1")
    count = 0
    for temp, *raw in specimens:
        for key, x in zip(
            ("sigma_y_02", "sigma_uts", "elongation", "uniform_elongation"),
            raw,
            strict=True,
        ):
            factor = 1e6 if key.startswith("sigma") else 0.01
            check(
                math.isclose(m.value(key, int(temp) + 273.15), float(x) * factor),
                (m.id, key, x),
            )
            count += 1
    rub = _text(docs["ellis05"], 22).split("TABLE I.")[-1]
    row = r"([\d.]+) MPa \([\d.]+ ksi\) ([\d.]+) MPa \([\d.]+ ksi\)"
    table = re.findall(row + r" ([\d.]+) ([\d.]+|N/A)", rub)
    for suffix, values in zip(("round", "full", "plate"), table, strict=True):
        m = osl.get("study:ellis05-84-" + suffix)
        for i, (key, x) in enumerate(
            zip(
                ("yield_02", "uts", "elongation", "reduction_of_area"),
                values,
                strict=True,
            )
        ):
            key = (
                (("sigma_y_02", "sigma_uts")[i] if i < 2 else key)
                if suffix == "plate"
                else "joint_" + key
            )
            if x == "N/A":
                check(key not in m.identity.nominal_properties, (m.id, key))
                continue
            check(
                math.isclose(
                    m.nominal(key)["value"], float(x) * (1e6 if i < 2 else 0.01)
                ),
                (m.id, key),
            )
            count += 1
    table = re.findall(row, _text(docs["ellis05"], 23))
    for i, values in enumerate(table):
        m = osl.get("study:ellis05-84-" + ("spun" if i < 2 else "plate"))
        keys = ("joint_yield_02", "joint_uts") if i < 2 else ("sigma_y_02", "sigma_uts")
        for key, x in zip(keys, values, strict=True):
            v = m.value(key, 538 + 273.15) if i % 2 else m.nominal(key)["value"]
            check(math.isclose(v, float(x) * 1e6), (m.id, key))
            count += 1
    check(len(table) == 4, "NASA Table II")
    a, b = re.findall(r"is (\d+) MPa and (\d+) MPa", _text(docs["wang23"], 8))[0]
    mean = (float(a) + float(b)) / 2
    w = osl.get("study:wang23-t2-316l").nominal("joint_shear")
    check(
        w["value"] == mean * 1e6 and f"{mean:g} MPa" in _text(docs["wang23"], 10),
        "Wang mean",
    )
    count += 1
    root = ElementTree.parse(xml).getroot()
    tab = next(
        t for t in root.findall(".//table-wrap") if t.findtext("label") == "Table 5"
    )
    rows = tab.findall(".//tbody/tr")
    for j in (0, 2, 4):
        label, steel, method, n, mean, sd = [
            "".join(c.itertext()).strip() for c in rows[j]
        ]
        m = osl.get("study:scherman22-rotor-" + label.lower())
        check(steel == dict(m.identity.parameters)["first"], (m.id, steel))
        check(
            (method == "Vacuum brazing") == (m.identity.route == "brazed"),
            (m.id, method),
        )
        r = m.nominal("joint_shear")
        e = r["evidence"][0]
        check(
            r["value"] == float(mean) * 1e6
            and e["n"] == int(n)
            and math.isclose(e["uncertainty_SI"], float(sd) * 1e6),
            (m.id, r),
        )
        count += 3
    return count


def _dlr_tension(pdf, companion):
    """Use printed tick labels and marker geometry independently of the tick paths."""
    check("logarithmic (true)" in _text(companion, 5), "JSASS true-strain convention")
    page = pdf[76]
    words = page.get_text("words")
    boxes = page.get_drawings()
    counts = {
        (800, 0): 49,
        (800, 10): 48,
        (800, 20): 82,
        (1000, 0): 33,
        (1000, 10): 92,
        (1000, 20): 109,
    }
    n = 0
    for (temp, hours), expected in counts.items():
        m = osl.get(f"obs:dlr19-cucrzr-{temp}k-{hours}h")
        (trace,) = m.stress_strain(T=temp)
        check(len(trace.strain) == expected, (temp, hours))
        h = 80 if temp == 800 else 320
        # Read centers of the actual tick label text (pt), separately in both panels.
        ticks = {
            s: ((a + c) / 2, (b + d) / 2)
            for a, b, c, d, s, *_ in words
            if h - 12 < a < h + 218
            and 79 < b < 235
            and (s.startswith("0.") and b > 220 or s in ("0", "100") and a < h + 15)
        }
        x0 = ticks["0.000"][0]
        width = ticks["0.020"][0] - x0
        y0 = ticks["0"][1]
        height = y0 - ticks["100"][1]
        prev = -1
        for row, x, y in zip(
            trace.records(), trace.strain, trace.stress_Pa, strict=True
        ):
            path = row.history["path"]
            check(
                prev < path
                and row.T_K == temp
                and row.history["exposure_h"] == hours
                and row.basis == "digitized",
                (temp, hours, path),
            )
            prev = path
            mark = boxes[path]
            shapes = mark["items"]
            typ = {0: "re", 10: "c", 20: "l"}[hours]
            check(
                mark["type"] == "s"
                and max(mark["color"]) < 0.01
                and shapes[0][0] == typ,
                (path, typ),
            )
            if hours == 0:
                box = shapes[0][1]
                px, py = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
            else:
                px, py = np.mean([list(seg[1]) for seg in shapes], axis=0)
            dx = abs(0.02 * (px - x0) / width - x)
            dy = abs(100 * (y0 - py) / height - y / 1e6)
            check(dx < 0.00002 and dy < (1 if temp == 800 else 0.4), (path, dx, dy))
            n += 1
    return n


def _wire_arc_table(doc, wall):
    text = _text(doc, 6)
    check(
        "tensile tests" in text
        and "500 ◦C" in text
        and "0.2% yield strength" in _text(doc, 5),
        "WAAM yield method",
    )
    check(
        "41 layers" in _text(doc, 3)
        and "7 layers" in _text(doc, 3)
        and "TD and GD specimens" in _text(doc, 4),
        "WAAM geometry",
    )
    check(
        "10−2 10−3 10−4 10−2 10−3 10−4" in text and "without subsequent aging" in text,
        "WAAM column order and control",
    )
    count = 0
    for label, key, scale in [
        ("Young’s Modulus (GPa)", "E", 1e9),
        ("Yield Strength (MPa)", "sigma_y_02", 1e6),
        ("UTS (MPa)", "sigma_uts", 1e6),
        ("Elongation (%)", "elongation", 0.01),
    ]:
        block = text.split(label, 1)[1]
        for tag, axis, columns in (
            ("wall-td", "TD", slice(0, 3)),
            ("plate-id", "ID", slice(0, 3)),
            ("wall-gd", "GD", slice(0, 3)),
            ("wrought", "TD", slice(3, 6)),
        ):
            group = re.search(axis + r" ((?:\d+ ± \d+\s*)+)", block)
            values = re.findall(r"(\d+) ± (\d+)", group[1])
            check(len(values) == (6 if axis == "TD" else 3), label)
            for exponent, (x, u) in enumerate(values[columns], 2):
                m = osl.get(f"study:song25-waam-718-{tag}-1e-{exponent}")
                r = m.estimate(key, 773.15)
                (ev,) = r.evidence
                check(
                    math.isclose(r.value, scale * int(x))
                    and math.isclose(ev.uncertainty_SI, scale * int(u)),
                    (m.id, key, x, u),
                )
                check(
                    dict(m.identity.parameters)["strain_rate_per_s"]
                    == f"1e-{exponent}",
                    m.id,
                )
                count += 1
    text = _text(wall, 5)
    check(
        "1029.0 MPa" in text and "1026.0 MPa" in _text(wall, 9),
        "Revisit 700 °C RT offset conflict",
    )
    for label, k, v, unit in (
        ("af", "sigma_y_02", 427.7, "MPa"),
        ("af", "E", 105.2, "GPa"),
        ("af", "sigma_uts", 787.4, "MPa"),
        ("af", "elongation", 36.2, "%"),
        ("da-700", "sigma_uts", 1263.1, "MPa"),
        ("da-700", "elongation", 18.6, "%"),
    ):
        m = osl.get("study:song23-arc-718-" + label)
        check(
            f"{v}" in text and math.isclose(v, m.nominal(k, units=unit)["value"]),
            (m.id, k),
        )
        count += 1
    return count


def _wire_arc_figures(doc):
    # Calibrate by the outermost labeled ticks (pixel center coordinates).
    # Find the two horizontal caps independently. They remain visible even for
    # the partially overlapping UTS markers at 700 and 800 °C in Fig. 6.
    def masks(n):
        r, g, b = image(doc, n).transpose(2, 0, 1)
        return (
            np.maximum.reduce([r, g, b]) < 95,
            (r > 140) & (g < 110) & (b < 110),
            (b > 140) & (r < 110) & (g < 110),
        )

    def caps(mask, x, y, half):
        strip = mask[:, x - 16 : x + 17]
        width = np.sum(strip, axis=1)
        marks = []
        for guess in (y - half, y + half):
            hits = np.flatnonzero(
                (width >= 6) & (abs(np.arange(len(width)) - guess) <= 4.5)
            )
            check(len(hits) > 0, ("missing whisker", x, y, half, guess))
            marks.append(np.mean(hits))
        lo, hi = marks
        check(
            abs((lo + hi) * 0.5 - y) < 3.9 and abs((hi - lo) * 0.5 - half) < 2.3,
            (x, y, half, marks),
        )
        check(np.max(width[round(y) - 6 : round(y) + 7]) > 6, ("missing symbol", x, y))

    check(
        "16 h with air cooling" in _text(doc, 8)
        and "same as the aging temperature" in _text(doc, 6),
        "Verify exposure time",
    )
    room, hot = masks(102), masks(143)
    count = 0
    for j, t in enumerate((600, 700, 750, 800)):
        for i, label in enumerate(("da", "ha", "haw")):
            m = osl.get(f"study:song23-arc-718-{label}-{t}")
            a = m.estimate("sigma_uts", t + 273.15, units="MPa")
            span = a.evidence[0].uncertainty_SI / 1e6
            ky = (718 - 71) / 500
            caps(hot[i], (261, 614, 791, 968)[j], 718 - (a.value - 200) * ky, span * ky)
            count += 1
            if label == "haw":
                continue
            for key, unit, xs, origin, value, scale in [
                ("E", "GPa", (232, 548, 706, 864), 62, 220, 510 / 120),
                (
                    "sigma_y_02",
                    "MPa",
                    (1259, 1575, 1734, 1892),
                    86.5,
                    1000,
                    536.5 / 800,
                ),
                ("sigma_uts", "MPa", (1259, 1575, 1734, 1892), 892, 1300, 510 / 600),
                ("elongation", "%", (236, 552, 710, 868), 955.5, 50, 425.5 / 40),
            ]:
                if key == "sigma_y_02" and t == 700 and label == "da":
                    check(
                        "sigma_y" not in m.identity.nominal_properties, "disputed yield"
                    )
                    continue
                value_si = m.nominal(key)
                v = m.nominal(key, units=unit)["value"]
                half = value_si["evidence"][0]["uncertainty_SI"] * v / value_si["value"]
                caps(room[i], xs[j], origin + (value - v) * scale, half * scale)
                count += 1
    return count


def _poudel_cells(text):
    """Reassemble wrapped values in Table 2 and preserve both percent columns."""
    text = " ".join(text.replace("−", "-").split())
    section = re.split(r"Table 2\s+Tensile properties", text)
    check(len(section) == 2 and "six specimens" in section[1], "Missing Poudel Table 2")
    columns = re.split(r"EL\s*±\s*SD\s*\(%\)", section[1], maxsplit=1)
    check(len(columns) == 2 and "RA" in columns[0], "Poudel tensile headers")
    cells = re.findall(r"-?\d+(?:\.\d+)?|±", re.sub(r"-\s+(\d)", r"-\1", columns[1]))
    rows = []
    for i in range(7):
        row = cells[13 * i : 13 * (i + 1)]
        check(row[2::3] == ["±"] * 4, "Expected one SD per property")
        rows.append(tuple(map(float, (v for v in row if v != "±"))))
    return rows


def _poudel(pdf=None):
    import csv
    from decimal import Decimal

    fixture = Path(__file__).resolve().parents[1] / "tests/fixtures/poudel24-table2.csv"
    m = osl.get("study:poudel24-625-vertical")
    key = hashlib.sha256(fixture.read_bytes()).hexdigest()
    check(
        all(
            d.source_sha256 == key
            and d.source_hash_basis.startswith("Normalized numerical cells")
            for d in m.datasets
        ),
        "Wrong normalized table checksum",
    )
    with fixture.open(encoding="utf-8") as stream:
        rows = list(csv.reader(stream))
    check(
        rows[0]
        == [
            "T_degC",
            "YS_MPa",
            "YS_SD_MPa",
            "UTS_MPa",
            "UTS_SD_MPa",
            "RA_pct",
            "RA_SD_pct",
            "EL_pct",
            "EL_SD_pct",
        ],
        "Table 2 headers",
    )
    expected = [tuple(map(float, r)) for r in rows[1:]]
    if pdf is not None:
        import pymupdf

        with pymupdf.open(pdf) as doc:
            text = " ".join(_text(doc, i) for i in range(1, len(doc) + 1))
            check(
                "145826" in text and "Poudel" in text and "offset YS" in text,
                "Wrong article",
            )
            check(
                expected == _poudel_cells(text),
                "Poudel original figures differ from normalized cells",
            )
    for row in expected:
        for j, (prop, unit) in enumerate(
            (
                ("sigma_y_02", "MPa"),
                ("sigma_uts", "MPa"),
                ("reduction_of_area", "%"),
                ("elongation", "%"),
            )
        ):
            s = m.statistics(
                prop, float(Decimal(str(row[0])) + Decimal("273.15")), units=unit
            )
            check(
                s["n"] == 6
                and math.isclose(s["value"], row[1 + 2 * j])
                and math.isclose(s["uncertainty"], row[2 + 2 * j]),
                (prop, row),
            )
    return len(expected) * 4


def _bon(doc):
    t4 = _text(doc, 7).split("Deposition parameters Samples ")[1]
    t6 = _text(doc, 11).split("Parameterizations UTS, MPa YS, MPa ELF, % E, GPa ")[1]
    names = t4.split()[:4]
    check(names == ["P415", "P515", "P420", "P520"], "Bon block order")
    check(
        "0.5 N load applied for 15 s" in _text(doc, 3)
        and "three distinct specimens" in _text(doc, 3),
        "Bon methods",
    )
    check(
        "680 ± 13 31 ± 3" in _text(doc, 12) and "680 ± 16 31.6 ± 3" in t6,
        "revisit Table 7 difference",
    )

    def fields(label):
        return t4.split(label, 1)[1].split()

    checked = 0
    for j, tag in enumerate(names):
        m = osl.get("study:bon26-625-" + tag.lower())
        params = dict(m.identity.parameters)
        for param, label in [
            ("power_W", "Power, W "),
            ("speed_mm_min", "Scan speed, mm/min "),
            ("layer_increment_mm", "Dz, mm "),
            ("hatch_mm", "Dxy, mm "),
            ("reported_energy_density_J_mm3", "density, J/mm3 "),
        ]:
            check(params[param] == fields(label)[j], (tag, param))
        measured = fields("thickness, lm ")
        check(
            measured[3 * j] == params["layer_mean_um"]
            and measured[3 * j + 2] == params["layer_reported_plus_minus_um"],
            tag,
        )
        check(
            math.isclose(float(fields("Porosity, %a ")[j]) / 100, m.identity.porosity),
            tag,
        )
        data = fields("Hardness, HV ")
        hard = m.nominal("vickers_hardness")
        check(
            math.isclose(hard["value"], int(data[3 * j]) * 9806650)
            and math.isclose(
                hard["evidence"][0]["uncertainty_SI"], int(data[3 * j + 2]) * 9806650
            ),
            tag,
        )
        checked += 1
        row = t6.split(tag, 1)[1].split()[:12]
        for i, (key, scale) in enumerate(
            [("sigma_uts", 1e6), ("sigma_y", 1e6), ("elongation", 0.01), ("E", 1e9)]
        ):
            rec = m.nominal(key)
            (ev,) = rec["evidence"]
            check(
                ev["n"] == 3 and math.isclose(float(row[3 * i]) * scale, rec["value"]),
                (tag, key),
            )
            sd = ev["uncertainty_SI"]
            check(
                sd is None
                if tag == "P520" and key == "sigma_y"
                else math.isclose(float(row[3 * i + 2]) * scale, sd),
                (tag, key, sd),
            )
            checked += 1
    return checked


def _eos(doc):
    """Rebuild process keys directly from the seven parameter sheets."""
    rows = [(c, dict(c.parameters)) for c in osl.conditions(source="eos-alsi10mg")]
    check(len(rows) == 30, "EOS process population")

    def group(params, axis, condition):
        matches = [
            c
            for c, p in rows
            if all(p[k] == v for k, v in params.items())
            and c.orientation == axis
            and c.treatment == condition
        ]
        check(len(matches) == 1, (params, axis, condition))
        return osl.get(matches[0].id)

    checked = 0
    for page in (7, 13, 18, 22, 26, 31, 35):
        setup = _text(doc, page - 2)
        t = _text(doc, page)
        params = {
            "EOS_MaterialSet": re.search(r"MaterialSet ([\w]+ \d\.\d+)", setup)[1],
            "gas": re.search("Inert gas (Argon|Nitrogen)", setup)[1].lower(),
            "platform_degC": re.search(
                r"platform temperature (?:ter blade )?(\d+) °C", setup
            )[1],
            "layer_um": re.search(r"(\d+) µm", t)[1],
            "machine": re.search(r"EOS M [\d-]+(?= EOS MaterialSet)", setup)[0],
        }
        check("6892-1" in t and "turned" in t and "Rp0.2" in t, params)
        tests = re.findall(
            r"(Vertical|Horizontal) ([\d.]+) ([\d.]+) ([\d.]+)(?: (\d+))?", t
        )
        check(len(tests) == (2 if page == 35 else 4), params)
        for i, (axis, rp, rm, elong, n) in enumerate(tests):
            m = group(params, axis.lower(), "T6" if i >= 2 else "as_manufactured")
            if i >= 2:
                check(
                    "30 min @ 530 °C, water quench" in setup
                    and "6 h @ 165 °C, cooling in air" in setup,
                    params,
                )
                check(
                    [(q.duration_s, q.temperature_K) for q in m.identity.steps]
                    == [(1800, 803.15), (21600, 438.15)],
                    params,
                )
            for key, original, factor in (
                ("sigma_y_02", rp, 1e6),
                ("sigma_uts", rm, 1e6),
                ("elongation", elong, 0.01),
            ):
                cell = m.nominal(key)
                count = int(n) if "Number of samples" in t else None
                check(
                    cell["evidence"][0]["n"] == count
                    and math.isclose(cell["value"], float(original) * factor),
                    (key, params),
                )
                checked += 1
        if page == 7:
            data = _text(doc, 8)
            triples = re.findall(r"(Vertical|Horizontal) (\d+) (\d+) (\d+)", data)
            check(len(triples) == 3, triples)
            for j, (axis, *vals) in enumerate(triples):
                for cond, val in zip(
                    ("as_manufactured", "T6", "stress_relieved"), vals, strict=True
                ):
                    m = group(params, axis.lower(), cond)
                    result = m.nominal("k" if j < 2 else "electrical_conductivity")
                    check(
                        math.isclose(
                            result["value"], float(val) * (1 if j < 2 else 580000)
                        ),
                        m.id,
                    )
                    checked += 1
            sr = group(params, "", "stress_relieved")
            found = re.search(r"YS (\d+) MPa; TS (\d+) MPa; elongation (\d+) %", t)
            for n, key in enumerate(("sigma_y", "sigma_uts", "elongation"), 1):
                check(
                    math.isclose(
                        sr.nominal(key)["value"],
                        float(found[n]) * (1e6 if n < 3 else 0.01),
                    ),
                    key,
                )
                checked += 1
            cte = group(params, "", "unspecified")
            (d,) = cte.datasets
            check(
                "25-100 °C 25-200 °C 25-300 °C" in data
                and "20*10-6/K 22*10-6/K 27*10-6/K" in data,
                cte.id,
            )
            check(
                d.reference_K == 298.15
                and d.temperatures == (373.15, 473.15, 573.15)
                and d.values == (20, 22, 27),
                cte.id,
            )
            checked += 3
    return checked


def _ono(early, later):
    """Read symbols independently of the numeric endpoint table.

    Check every 2004 mark twice, once in MPa and once in the paper's
    independent rendering in units of UTS. Use the native 2006 scan
    for a separate search for inverted triangles on the 20 K curve.
    """
    import pymupdf

    tensile = osl.get("obs:lt-in718-hot-forged")
    uts = {}
    table = _text(early, 2)
    for label, key, factor in (
        ("Total elongation", "elongation", 0.01),
        ("Reduction of area", "reduction_of_area", 0.01),
        ("Ultimate tensile strength", "sigma_uts", 1e6),
        ("0.2% proof stress", "sigma_y_02", 1e6),
    ):
        group = re.search(
            re.escape(label) + r" \((?:%|MPa)\) ([\d.]+) ([\d.]+) ([\d.]+)", table
        )
        check(group is not None, (label, key))
        for t, v in zip((4, 77, 293), group.groups(), strict=True):
            check(math.isclose(tensile.value(key, t), float(v) * factor), key)
            if key == "sigma_uts":
                uts[t] = float(v)
    m = osl.get("obs:ono04-hcf-718")
    raw = m.fatigue_tests()
    captions = {
        x.temperature_K: (x.count, x.stress_amplitude_Pa / 1e6)
        for x in raw
        if not x.approximate
    }
    text = re.sub(r"[^0-9]", "", _text(early, 3))
    check(
        len(captions) == 2
        and all(f"{int(mp)}{n}" in text for n, mp in captions.values()),
        "Fig. 4 and 6 captions",
    )
    check({x.temperature_K for x in raw if x.right_censored} == {293}, "runout")
    for page, left, right, bottom, top in (
        (2, 371.85, 500.1, 531.38, 409.52),
        (4, 114.39, 247.02, 202.35, 76.35),
    ):
        points = []
        arrow = False
        for path in early[page - 1].get_drawings():
            x, y, r, b = path["rect"]
            if path["type"] == "s" or not (
                left < x < (490 if page == 2 else 234)
                and (434 if page == 2 else 104) < y < (516 if page == 2 else 175)
            ):
                continue
            shape = path["items"][0][0]
            if (
                shape == "l"
                and path["type"] == "f"
                and (abs(y - 509.1) < 0.4 if page == 2 else abs(y - 164) < 0.5)
            ):
                arrow = True
                continue
            if not (
                1.6 < r - x < 4.3 and 1.3 < b - y < 4.3 and shape in ("c", "re", "l")
            ):
                continue
            if len(path["items"]) != {"c": 4, "re": 1, "l": 3}[shape]:
                continue
            t = {"c": 4, "re": 77, "l": 293}[shape]
            logn = 3 + 5 * ((x + r) / 2 - left) / (right - left)
            v = (bottom - (y + b) / 2) / (bottom - top)
            amplitude = 200 + 800 * v if page == 2 else (0.1 + 0.5 * v) * uts[t]
            points.append((t, logn, amplitude))
        check(len(points) == 17 and arrow, (page, points, arrow))
        for t, logn, amplitude in points:
            matches = [
                v
                for v in raw
                if v.temperature_K == t
                and abs(math.log10(v.count) - logn) <= 0.02
                and abs(v.stress_amplitude_Pa / 1e6 - amplitude) <= 10
            ]
            check(len(matches) == 1, (page, t, logn, amplitude))
            raw = tuple(v for v in raw if v != matches[0])
        check(not raw, ("missing marker", page))
        raw = m.fatigue_tests()
    page = later[2]
    pix = pymupdf.Pixmap(later, page.get_images()[0][0])
    check((pix.width, pix.height, pix.n) == (2480, 3507, 1), "Confirm Fig. 4 scan")
    ink = (
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width) < 127
    )
    # Opposite axes give the extents of the plotting rectangle, in pixels.
    xaxis = np.where(ink[2480:3065].sum(axis=0) > 310)[0]
    yaxis = np.where(ink[:, 465:1056].sum(axis=1) > 280)[0]
    axes = []
    for pos, limits in (
        (xaxis, (410, 488)),
        (xaxis, (1020, 1095)),
        (yaxis, (2400, 2510)),
        (yaxis, (3050, 3100)),
    ):
        match = pos[(pos >= limits[0]) & (pos < limits[1])]
        check(1 <= len(match) <= 5, ("axis", match))
        axes.append(float(match.mean()))
    left, right, top, bottom = axes
    y, x = np.mgrid[-8:9, -9:10]
    stencil = ((abs(y + 6.5) <= 1) & (abs(x) <= 8)) | (
        (abs(abs(x) - (7.0 - y) * 0.56) < 1.42) & (y <= 7)
    )
    windows = np.lib.stride_tricks.sliding_window_view(
        ink[2570:2850, 606:907], stencil.shape
    )
    scores = np.einsum("ij,xyij->xy", np.where(stencil, 1, -0.63), windows)
    raw = osl.get("obs:ono06-hcf-718").fatigue_tests()
    check(
        len(raw) == 8 and all(t.approximate and t.temperature_K == 20 for t in raw),
        "20 K only",
    )
    while scores.max() >= 42:
        i, j = np.unravel_index(np.argmax(scores), scores.shape)
        logn = 3 + 5 * (615 + j - left) / (right - left)
        amp = 900 - 700 * (2578 + i - top) / (bottom - top)
        matches = [
            r
            for r in raw
            if abs(math.log10(r.count) - logn) < 0.035
            and abs(r.stress_amplitude_Pa / 1e6 - amp) < 10
        ]
        check(len(matches) == 1, ("20 K", i, j, amp, logn))
        raw = tuple(v for v in raw if v != matches[0])
        scores[max(0, i - 8) : i + 9, max(0, j - 10) : j + 11] = 0
    check(not raw, "Unmatched inverted triangle")
    return 42, 14


def _billings(doc):
    notes = _text(doc, 85)
    check("hot extrusion" in notes and "0.95 0.09 0.003" in notes, "Table 3.1")
    check(
        all(
            mark in _text(doc, 87)
            for mark in ("room temperature", "0.525 mm/min", "ASTM E8M")
        ),
        "Bristol test method",
    )
    smooth = re.findall(
        r"(\d\.\d+, \d\.\d+) (SA(?:A_[12])?) SRB / 6 25 ", _text(doc, 88)
    )
    check(len(smooth) == 3, smooth)
    raw = _text(doc, 98)
    data = raw.split("Vickers Hardness (HV0.5)")[-1].split("Ultimate Tensile Strength")[
        0
    ]
    cells = re.findall(r"([\d.]+) ± ([\d.]+)", data)
    check(len(cells) == 9, "Table 3.4")
    check("standard deviation" in raw and "25 mm DIC" in raw, "Table 3.4 method")
    for i, (ids, state) in enumerate(smooth):
        m = osl.get("study:billings24-cucrzr-" + state.lower().replace("_", ""))
        check(dict(m.identity.parameters)["smooth_bar_IDs"] == ids, m.id)
        for j, (key, scale) in enumerate(
            (("vickers_hardness", 9.80665e6), ("sigma_y", 1e6), ("E", 1e9))
        ):
            v, u = cells[3 * j + i]
            row = m.nominal(key)
            (ev,) = row["evidence"]
            check(
                ev["n"] == (2 if j else None)
                and math.isclose(row["value"], float(v) * scale)
                and math.isclose(ev["uncertainty_SI"], float(u) * scale),
                (m.id, key),
            )
    return len(cells)


def _bast(report, earlier):
    """Reconstruct paired data independently from two OCR layouts and refit log regressions."""
    from fractions import Fraction

    from opensolids.units import UREG

    a5 = _text(report, 84)
    a3 = _text(earlier, 69)
    check("Table A.5" in a5 and "Table A.3" in a3, "rupture tables")
    # Earlier edition contains a visibly incomplete OCR cell in the 1200 °F
    # group. Check the 27 recoverable stresses without inventing the last one.
    a3 = a3[a3.index("1000") :].replace("O", "0").split()
    paired = a5[a5.index("1000") :].split()
    bars = osl.get("obs:bast95-718-rupture")
    check(
        len(paired) == 61 and len(a3) == 60 and len(bars.creep_tests()) == 28,
        "rupture count",
    )
    for i in range(0, 60, 15):
        f = int(paired[i])
        check(a3[i] == str(f), f)
        cases = sorted(
            bars.creep_tests(UREG.Quantity(f, "degF")), key=lambda c: c.rupture_s
        )
        check(len(cases) == 7, f)
        for j, r in enumerate(cases):
            h = paired[i + 1 + 2 * j]
            psi = paired[i + 2 + 2 * j]
            before = a3[i + 8 + j]
            check(
                h == a3[i + 1 + j]
                and (before == psi or (f, j, before) == (1200, 5, "_000")),
                (i, j),
            )
            (row,) = r.records()
            check(
                row.original["temperature"] == str(f)
                and row.original["temperature_unit"] == "degF"
                and row.loading["stress_psi"] == psi
                and row.original["value"] == h
                and r.rupture_s == float(Fraction(h) * 3600)
                and r.initial_stress_Pa is None
                and abs(r.stress_Pa - UREG.Quantity(int(psi), "psi").to("Pa").magnitude)
                < 2e-6
                and row.event_observed
                and r.temperature_K
                == float(round(Fraction(5 * (f - 32), 9) + Fraction("273.15"), 12)),
                r.case_id,
            )
    text = _text(report, 40)
    check(
        all(
            x in text
            for x in (
                "triangular waveform",
                "in-phase",
                "0.0056 Hz",
                "600 OF",
                "1200 OF",
            )
        ),
        "thermal cycle",
    )
    data = text.split("(psi)")[-1].replace(",", "").split()
    check(len(data) == 17, "Table 7")
    n, total, plastic, stress = np.array(data[:-1], dtype=float).reshape(4, 4).T
    a4 = _text(report, 83).split("Table A.4")[-1]
    m = osl.get("obs:bast95-718-tmf")
    fit = m.tmf_fit()
    for j, r in enumerate(m.fatigue_tests()):
        check(
            f"{int(n[j])} {2 * int(n[j])} {total[j]:g}" in a4
            and f"{plastic[j]:g}" in a4
            and r.cycles == n[j]
            and r.strain_amplitude == total[j]
            and r.plastic_strain_amplitude == plastic[j]
            and r.temperature_K is None
            and r.mean_stress_Pa is None
            and r.stress_amplitude_Pa is None
            and r.calculated_stress_amplitude_Pa
            == float(
                Fraction(int(stress[j]))
                * Fraction("0.45359237")
                * Fraction("9.80665")
                / Fraction("0.0254") ** 2
            )
            and "25xl06 psi" in _text(report, 41)
            and 0 < abs(stress[j] - (total[j] - plastic[j]) * 25e6) <= 2500
            and abs(stress[j] - (total[j] - plastic[j]) * 25.3e6) < 1e-9,
            r.case_id,
        )
    reg = _text(report, 44).split("Table 8")[-1].replace(",", "")
    for x, y, scale, slope in (
        (2 * n, plastic, fit.ductility, fit.c),
        (2 * n, stress, fit.strength_psi, fit.b),
        (plastic, stress, fit.cyclic_strength_psi, fit.n),
    ):
        beta, alpha = np.polyfit(np.log10(x), np.log10(y), 1)
        check(
            str(slope) in reg
            and str(scale) in reg
            and round(float(beta), 4) == slope
            and abs(10**alpha / scale - 1) < 0.001,
            (scale, slope, beta, alpha),
        )
    return 28 + 4


def _lpbf_copper(p, a):
    """Read each H/V row across the three machine columns. Check both value and spread."""
    pt = _text(p, 1)
    check(
        all(
            part in pt
            for part in (
                "1000 W green",
                "980 °C for 30 min",
                "430 °C for 3 h",
                "water cooling",
                "slow cooling",
                "E8/E8M-16a",
            )
        ),
        "Pepato process",
    )
    raw = _text(p, 2).split("Porosity Archimede")[-1].split("14th International")[0]
    rows = re.findall(r"[HV] ([\d.]+) ± ([\d.]+)", raw)
    voids = re.findall(r"([\d.]+) %", raw)
    check(len(rows) == 24 and len(voids) == 6, "Pepato, Table 1")
    keys = ("k", "sigma_y", "sigma_uts", "E_unspecified")
    for col, tag in enumerate(("cu-ir", "cucrzr-ir", "cu-green")):
        prefix = "study:pepato23-" + tag + "-"
        por = osl.get(prefix + "porosity").nominal("porosity")
        check(
            abs(100 * por["value"] - float(voids[col + 3])) < 1e-8
            and voids[col] + "%" in por["notes"],
            tag,
        )
        for j, key in enumerate(keys):
            for index, axis in enumerate(("h", "v")):
                nom = osl.get(prefix + axis).nominal(key)
                x, u = map(float, rows[6 * j + 3 * index + col])
                f = (1, 1e6, 1e6, 1e9)[j]
                check(
                    nom["value"] == x * f
                    and nom["evidence"][0]["uncertainty_SI"] == u * f,
                    (axis, key, tag),
                )
    process = _text(a, 1)
    check(
        "Layer thickness 30 µm Laser power 400 W" in process
        and "CuCr1Zr/K150" in process,
        "Aconity process",
    )
    table = (
        _text(a, 2)
        .split("As built Heat-treated")[-1]
        .split("Roughness average")[0]
        .replace(",", ".")
    )
    cells = re.findall(
        r"([\d.]+) *(?:[GM]Pa|%|HV 0.1) ± ([\d.]+) *(?:[GM]Pa|%|HV 0.1)", table
    )
    check(len(cells) == 10 and "Rp0.2" in table, "Aconity table")
    for col, tag in enumerate(("ab", "ht")):
        m = osl.get("study:aconity20-cucrzr-" + tag)
        for idx, key in enumerate(
            (
                "sigma_uts",
                "sigma_y_02",
                "elongation",
                "E_unspecified",
                "vickers_hardness",
            )
        ):
            nom = m.nominal(key)
            x, u = map(float, cells[2 * idx + col])
            f = (1e6, 1e6, 0.01, 1e9, 9.80665e6)[idx]
            check(
                abs(nom["value"] / f - x) < 1e-10
                and abs(nom["evidence"][0]["uncertainty_SI"] / f - u) < 1e-10,
                (tag, key),
            )
    return 37


def _ornl85(doc):
    """Check both columns in page coordinates, preserving superscript estimate markers."""

    def cells(page, left, right):
        data = doc[page - 1].get_text("dict", clip=(left, 210, right, 387))
        lines = [
            (
                line["bbox"][1],
                "".join(s["text"] for s in line["spans"]).replace(" ", ""),
            )
            for b in data["blocks"]
            for line in b.get("lines", ())
        ]
        check(len(lines) == 13, (page, left, lines))
        return [s for _, s in sorted(lines)]

    count = 0
    for page, grade, x in (
        (24, "625", ((116, 157), (288, 390), (493, 558))),
        (29, "718", ((80, 116), (270, 321), (451, 520))),
    ):
        t, cp, k = (cells(page, *box) for box in x)
        check(
            t
            == [
                "4",
                "10",
                "20",
                "30",
                "50",
                "70",
                "100",
                "150",
                "200",
                "250",
                "300",
                "400",
                "500",
            ],
            (page, t),
        )
        # Manual scan checks, including 2.5 rather than "2.g" at 20 K and
        # the ±8% parenthesis with the cropped Kopp–Neumann term at 150 K.
        if grade == "625":
            check(k[2] == "2.gb" and cp[7] == "350(+8", (k[2], cp[7]))
            k[2] = "2.5b"
        for i, temp in enumerate(map(int, t)):
            prefix = "study:pawel85-" + grade + "-"
            estimated = k[i].endswith("b")
            check(estimated == (grade == "625" and temp < 117), (grade, k[i]))
            name = "k-model" if estimated else "k" if grade == "625" else "aged-k"
            val = float(k[i].rstrip("b").translate(str.maketrans("lOo", "100")))
            r = osl.get(prefix + name).estimate("k", temp)
            check(r.value == val, (grade, temp, "k"))
            count += 1
            if grade == "718" and temp == 300:
                check(
                    cp[i] == "436"
                    and not osl.conditions(
                        grade,
                        source="pawel85",
                        property="cp",
                        temperature_range=(300, 300),
                    ),
                    "300 K exclusion",
                )
                continue
            if grade == "625":
                raw, spread = cp[i].split("(")
                pct = int(spread.split(",")[0].strip("+-").replace("lo", "10"))
            else:
                check(cp[i].endswith("a") == (temp < 300), cp[i])
                raw = cp[i].rstrip("a").replace("O", "0")
            name = "cp-model" if grade == "625" or temp < 300 else "aged-cp"
            r = osl.get(prefix + name).estimate("cp", temp)
            check(
                r.value == float(raw)
                and (name == "cp-model") == ("author_model" in r.input_basis),
                (grade, temp, "cp"),
            )
            if grade == "625":
                check(
                    abs(r.evidence[0].uncertainty_SI - pct * r.value / 100) < 1e-9,
                    cp[i],
                )
            count += 1
    check(
        "8.24" in _text(doc, 29)
        and "(293 K)" in _text(doc, 29)
        and osl.get("study:pawel85-718-aged-rho").estimate("rho", 293).value == 8240,
        "ORNL density",
    )
    return count + 1


def _original_characterization(docs):
    """Recover grade, powder, printed and bulk facts from the correct column."""
    import csv
    from decimal import Decimal

    def page(source, number):
        return " ".join(docs[source][number - 1].get_text().split())

    def composition(key):
        return osl.get(key).identity.composition

    weston = osl.get("obs:lt-in718-hot-rolled")
    hot = page("lt-weston", 198).replace(". ", ".")
    check(
        "DPH No., 1 kg load" in hot
        and "425 8.229 53.73 18.49 17.62 5.17 2.98 1.01" in hot
        and "hot-rolled 0.58 0.05 0.08 0.17 0.007 0.04" in hot
        and "Ni 53.73" in weston.identity.composition,
        "Weston mill analysis",
    )
    check(
        math.isclose(weston.value("rho", 294), 8229, abs_tol=1e-9)
        and math.isclose(
            weston.nominal("vickers_hardness")["value"], 425 * 9806650, rel_tol=1e-13
        ),
        "Weston Table 1",
    )
    aged = osl.get("obs:lt-in718-age-hardened")
    hust = page("lt-hust", 2)
    check(
        "718 Age·hardened C- 39 0.06 mm Ni·54.57" in hust
        and "Ni 54.57" in aged.identity.composition
        and aged.nominal("rockwell_c")["value"] == 39,
        "Hust Table 1",
    )
    lehmhus = page("lc-lehmhus", 5)
    mean = composition("ref:alsi10mg-lpbf-sr-0deg")
    with (
        Path(__file__).resolve().parents[1] / "tests/fixtures/lehmhus22-chemistry.csv"
    ).open(encoding="utf-8") as fh:
        _, *rows = csv.reader(fh)
    check(
        len(rows) == 12 and "OES" in lehmhus and "Supplier" in lehmhus,
        "Lehmhus Table 1",
    )
    for label, powder, *samples, listed in rows:
        numbers = " ".join([powder, *samples, listed])
        check(
            len(samples) == 4
            and re.search(
                r"\b" + label.capitalize() + r" \S+ " + re.escape(numbers) + r" ",
                lehmhus,
            )
            and f"{label} {listed}" in mean,
            ("Lehmhus chemistry", label),
        )
        measured = sum(map(Decimal, samples)) / 4
        tolerance = Decimal(5) * Decimal(10) ** (
            Decimal(listed).as_tuple().exponent - 1
        )
        check(
            abs(measured - Decimal(listed)) <= tolerance,
            ("Lehmhus printed vs powder", label),
        )

    builds = page("gc-mahtabi", 4)
    for build in range(1, 13):
        m = re.search(
            rf"\b{build} Balance ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", builds
        )
        chem = composition(f"obs:gc-mahtabi-s{build}")
        check(
            m
            and "inferred" in chem
            and all(
                f"{e} {v}" in chem
                for e, v in zip(("Cr", "Nb", "Al", "Si", "Fe"), m.groups(), strict=True)
            ),
            ("Mahtabi Table I", build),
        )

    lot = page("amb-protocol", 3)
    check(
        "B2 used lot M341901" in lot
        and "M051701 M341901" in lot
        and "Ni = Balance Cr = 20.86 Fe = 0.62 Mo = 9.03 Nb = 3.95" in lot
        and "M341901 (B2), mass% Cr 20.86" in composition("obs:ni-625-b2-x-0"),
        "AM Bench Table 1",
    )
    for number, fragment, expected in (
        (
            1,
            "Bal 21.15 9.8 3.68 4.28 0.19 0.21 0.024 - 0.07 <0.001",
            "Fe 4.28, Ti 0.19, Al 0.21, C 0.024",
        ),
        (
            2,
            "Bal 21.89 9.93 3.79 0.97 0.12 0.13 0.035 - 0.03 <0.001",
            "Fe 0.97, Ti 0.12, Al 0.13, C 0.035",
        ),
    ):
        check(
            f"Alloy {number} (from Powder {number}) " + fragment in page("ni-625-fe", 3)
            and expected in composition(f"ref:in625-lpbf-powder-{number}-st"),
            "Kreitcberg Table 1",
        )

    for source, n, key, original, expected in (
        (
            "ni-718-waam",
            3,
            "ref:in718-waam-horizontal",
            "WAAM-IN718 52.30 18.81 5.33 3.20 0.96 0.53 0.35 0.15 Bal.",
            "Ni 52.30, Cr 18.81",
        ),
        (
            "ni-718-surface",
            3,
            "ref:in718-lpbf-ab-pht1",
            "19.19 3.07 5.25 0.64 0.04 0.14 52.37 Balance",
            "Cr 19.19, Mo 3.07",
        ),
        (
            "dur-palleda",
            3,
            "obs:dur-718-eb-sa",
            "EBM 52.59 19.3 4.89 3.04 1.07 0.54 0.01 0.04 0.03 0.05 0.17 142 ppm",
            "Ni 52.59, Cr 19.3",
        ),
        (
            "gc-cortis",
            5,
            "ref:grcop-42-lpbf-ab-k",
            "Cr 3.10 3.40 Cu Balance Fe 0.00 0.01 Nb 2.70 3.00",
            "Cr 3.10–3.40, Nb 2.70–3.00",
        ),
        (
            "lt-kim",
            2,
            "obs:lt-316l-lpbf-ab",
            "16.9 Ni 10.0-14.0 11.8 Mo 2.00-3.00 2.4",
            "Cr 16.9, Ni 11.8, Mo 2.4",
        ),
        (
            "lt-kim",
            2,
            "obs:lt-cucrzr-lpbf-da",
            "CW106C [27] [%] Cr 0.50-1.20 Zr 0.03-0.30",
            "CW106C powder specification",
        ),
        (
            "lt-han",
            3,
            "obs:lt-cucrzr-21017",
            "0.5 wt.% and 0.05 wt.%",
            "Nominal, 0.5 wt% Cr and 0.05 wt% Zr",
        ),
        (
            "lc-zheng",
            3,
            "obs:lc-zheng-dat",
            "0.62 wt.% Cr, 0.17 wt.% Zr",
            "Cr 0.62, Zr 0.17",
        ),
        (
            "lt-weiss",
            6,
            "obs:in718-lpbf-aged-weiss",
            "Min 50.0 17.0 2.8 4.75",
            "typical limits only",
        ),
    ):
        check(
            original in page(source, n) and expected in composition(key),
            (source, "composition or specimen"),
        )
    # Only density and the two hardness readings count as new property checks.
    return 3


def _bar_sheets(book):
    """Independent XLSX parsing, without the spreadsheet reader used at intake."""
    with zipfile.ZipFile(book) as archive:
        strings = [
            "".join(str(t.text or "") for t in node.findall(".//{*}t"))
            for node in ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
        ]
        rel = {
            r.attrib["Id"]: r.attrib["Target"]
            for r in ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        }
        tabs = ElementTree.fromstring(archive.read("xl/workbook.xml"))
        for tab in tabs.findall(".//{*}sheet"):
            name = tab.get("name")
            if name not in (
                "specimen overview",
                "process parameters",
            ) and not name.startswith(("IN_", "St_")):
                continue
            rid = next(v for k, v in tab.attrib.items() if k.endswith("}id"))
            cells = {}
            for cell in ElementTree.fromstring(archive.read("xl/" + rel[rid])).findall(
                ".//{*}c"
            ):
                typ = cell.get("t", "n")
                val = cell.findtext("{*}v")
                if typ == "s":
                    cells[cell.get("r")] = strings[int(val)]
                elif typ == "n" and val:
                    cells[cell.get("r")] = float(val)
            yield name, cells


def _resonance_workbooks(docs):
    text = _text(docs["bam-methods"], 4)
    check(
        "dimension is corrected using the coefficient of thermal expansion" in text,
        "BAM expansion method",
    )
    counts = defaultdict(int)
    for code, n in (("el-bam-in718", 10), ("ss-bam", 18)):
        data = dict(_bar_sheets(docs[code]))
        process = data.pop("process parameters")
        overview = data.pop("specimen overview")
        entries = {c.details.split(".", 1)[0]: c for c in osl.conditions(source=code)}
        check(len(entries) == n and entries.keys() == data.keys(), code)
        for row in range(3, 3 + n):
            sheet = overview[f"A{row}"]
            cells = data[sheet]
            c = entries[sheet]
            m = osl.get(c.id)
            check(
                [cells[f"{k}2"] for k in "ABCDEFGLN"]
                == ["°C", "g", "mm", "mm", "mm", "g/cm3", "1/K", "GPa", "GPa"],
                sheet,
            )
            check(
                c.state == overview[f"G{row}"]
                and c.orientation.startswith(f"Long axis {overview[f'F{row}']:g}°"),
                sheet,
            )
            params = dict(c.parameters)
            if c.route == "LPBF":
                nickel = code == "el-bam-in718"
                depth = overview[f"E{row}"]
                cols = (
                    (9, 14, 11, 12, 32)
                    if nickel
                    else (27, 28, 10, 11, 46)
                    if depth == 30
                    else (14, 15, 10, 11, 46)
                )
                power, speed, hatch, sub, pores = (process[f"C{i}"] for i in cols)
                check(
                    float(params["layer_um"]) == depth
                    and float(params["power_W"]) == power
                    and float(params["speed_m_per_s"]) * 1000 == speed
                    and float(params["hatch_um"]) == hatch
                    and float(params["substrate_temperature_degC"]) == sub
                    and params["process_porosity_pct"] == pores,
                    (sheet, "process"),
                )
            if sheet in ("St_W_50_v_1", "St_W_50_v_2"):
                check(not c.properties and c.held == 21, sheet)
                continue
            check(
                [
                    float(params[k])
                    for k in ("mass_g", "length_mm", "width_mm", "thickness_mm")
                ]
                == [cells[f"{k}4"] for k in "BCDE"],
                sheet,
            )
            for i in range(4, 15):
                if f"A{i}" not in cells:
                    break
                t, mass, length, width, thick, rho = (
                    cells[f"{col}{i}"] for col in "ABCDEF"
                )
                k = round(t + 273.15, 2)
                check(
                    abs(mass * 1000 / (length * width * thick) - rho) < 0.0025,
                    (sheet, i, "rounded dimensions"),
                )
                if t > 24:
                    calc = cells["F4"] / (1 + cells[f"G{i}"] * (t - 24)) ** 3
                    if sheet == "St_C_3":
                        check(
                            abs(rho - calc) > 0.02
                            and all(
                                cells[f"{col}{i}"] == cells[f"{col}4"] for col in "CDEF"
                            )
                            and not m.at(k)
                            and c.held == 18,
                            (sheet, i, "hold"),
                        )
                        continue
                    check(
                        abs(calc - rho) < 0.0012, (sheet, i, "external expansion check")
                    )
                for col, key, scale in (
                    ("F", "rho" if i == 4 else "rho_corrected", 1e3),
                    ("L", "E_dynamic", 1e9),
                    ("N", "G_dynamic", 1e9),
                ):
                    v = cells.get(f"{col}{i}")
                    if v is None:
                        check(
                            sheet == "St_T_50_v_1"
                            and col == "N"
                            and t == 800
                            and key not in m.at(k),
                            sheet,
                        )
                        continue
                    sample = m.estimate(key, k)
                    check(
                        math.isclose(sample.value, v * scale, rel_tol=2e-15)
                        and sample.evidence[0].specimen_id == sheet,
                        (sheet, col, i),
                    )
                    counts[key] += 1
    check(
        counts == {"rho": 26, "rho_corrected": 240, "E_dynamic": 266, "G_dynamic": 265},
        counts,
    )
    return sum(counts.values())


def _ellis_products(doc):
    """Rebuild the per-direction foil means, SDs and individual tube results."""
    fields = (
        ("sigma_y_02", "MPa"),
        ("sigma_uts", "MPa"),
        ("elongation", "%"),
        ("E", "GPa"),
    )
    total = 0
    for page in (62, 64):
        text = _text(doc, page)
        ncols = 4 if page == 62 else 3
        if page == 64:
            check(
                "remaining eight tests" in text and "(9 Tests)" in text,
                "Foil count conflict",
            )
        for label, code in (("Long Transverse", "lt"), ("Longitudinal", "l")):
            m = osl.get("study:ellis12-84-foil-" + code)
            row = text.split(label + " Average ", 1)[1]
            means, rest = row.split(" (", 1)
            n, dev = rest.split(" Tests) Standard Deviation ", 1)
            for (key, unit), v, u in zip(
                fields[:ncols], means.split(), dev.split()[:ncols], strict=True
            ):
                (d,) = (
                    d
                    for d in m.datasets
                    if key in d.selection_keys and bool(d.temperatures) == (page == 64)
                )
                trace = d.evidence[0][0]
                check(
                    d.unit == unit
                    and d.values == (float(v),)
                    and d.temperatures == ((773.15,) if page == 64 else ()),
                    (label, page, key),
                )
                check(
                    trace.n == (int(n) if page == 62 and key != "E" else None)
                    and math.isclose(
                        trace.uncertainty_SI,
                        float(u) * {"MPa": 1e6, "GPa": 1e9, "%": 0.01}[unit],
                        rel_tol=1e-14,
                    ),
                    (label, page, key, "SD or n"),
                )
                total += 2
    m = osl.get("study:ellis12-84-tube")
    text = (
        _text(doc, 66).split("Strain To Failure (%) ", 1)[1].split(" Figure 39", 1)[0]
    )
    rows = text.split()
    check(
        [rows[i] for i in range(0, 25, 5)][:4] == ["1", "2", "3", "Average"], "Table 10"
    )
    for j, (key, unit) in enumerate((fields[3], *fields[:3]), 1):
        record = m.nominal(key, units=unit)
        values = list(map(float, rows[j::5]))
        check(
            record["value"] == values[3]
            and values[:3] == [float(e["original_value"]) for e in record["evidence"]],
            key,
        )
        check(
            abs(np.mean(values[:3]) - values[3]) <= 0.051
            and abs(np.std(values[:3], ddof=1) - values[4]) <= 0.051,
            (key, "tube SD"),
        )
        total += 5
    return total


def _ellis_rate_lines(doc):
    """Recover slopes independently from vector lines and logarithmic axes in Fig. 44."""
    from math import log10

    checks = 0
    for page, code, temp, x0, x1, top, bottom, slo, shi, elo, ehi in (
        (74, "annealed", None, 128.28, 488.52, 273.66, 499.14, 200, 500, 10, 40),
        (75, "annealed", 673.15, 128.16, 489.60, 83.70, 309.18, 170, 240, 8, 16),
        (75, "cr47", None, 129.24, 489.30, 384.36, 609.30, 460, 600, 0, 20),
        (76, "cr47", 673.15, 128.16, 489.60, 83.70, 309.18, 160, 220, 0, 25),
    ):
        model = osl.get("study:ellis12-84-sheet-" + code).tensile_rate_fit(temp)
        lines = [
            obj["items"][0][1:]
            for obj in doc[page - 1].get_drawings()
            if 250 < obj["rect"].width < 310
            and obj["rect"].height > 5
            and top < obj["rect"].y0
            and obj["rect"].y1 < bottom
            and len(obj["items"]) == 1
        ]
        for (key, unit, lo, hi), line in zip(
            [
                ("sigma_y_02", "MPa", slo, shi),
                ("sigma_uts", "MPa", slo, shi),
                ("elongation", "%", elo, ehi),
            ],
            lines,
            strict=True,
        ):
            decades = 3 if temp is None else 2
            for end, rate in zip(
                sorted(line, key=lambda pt: pt.x), model.rate_range_per_s, strict=True
            ):
                at = -5 + (end.x - x0) * decades / (x1 - x0)
                check(abs(log10(rate) - at) < 0.006, (page, key, "rate bounds"))
                # Compare the printed nominal rate with the fit and account for
                # the small x-axis rounding of nominal versus drawn strain rate.
                expected = lo + (bottom - end.y) / (bottom - top) * (hi - lo)
                slope = (
                    (line[0].y - line[1].y)
                    / (bottom - top)
                    * (hi - lo)
                    / ((line[1].x - line[0].x) / (x1 - x0) * decades)
                )
                expected += slope * (log10(rate) - at)
                actual = model.value(key, rate, units=unit)
                check(
                    abs((expected - actual) / (hi - lo) * (bottom - top)) < 1.0,
                    (page, key, rate, actual, expected),
                )
                checks += 1
    return checks


def _cast_sections(sand, strip):
    """Read every sand-cast row and the strip-only cells from two independent reports."""

    def values(m, key):
        return m.nominal(key)["evidence"][0]

    def rounded(row, pattern, count):
        match = re.search(pattern, row)
        check(match, ("missing section column", pattern))
        return [
            float(x) for x in re.findall(r"\d+(?:\.\d+)?", row[match.end() :])[:count]
        ]

    t5 = _text(sand, 7).split(
        "Table 5 Mechanical properties of AlSi10Mg processed by sand casting "
    )[1]
    columns = rounded(t5, "Thickness in mm ", 5)
    t3 = _text(sand, 5).split("Table 3 Solidification rates determined")[1]
    speeds = rounded(t3, "Solidification rate in K/s ", 5)
    check(len(set(columns)) == 5, "sections")
    n = 0
    for label, prop, after, spread in (
        ("Hardness in HBW", "brinell_hardness", False, True),
        ("Hardness in HBW after heat treatment", "brinell_hardness", True, True),
        ("Tensile strength in MPa", "sigma_uts", False, True),
        ("Tensile strength in MPA after heat treatment", "sigma_uts", True, True),
        ("Elongation at fracture in %", "elongation", False, False),
        ("Elongation at fracture in % after heat treatment", "elongation", True, False),
    ):
        nums = rounded(t5, label + r" (?=\d)", 10 if spread else 5)
        for i, mm in enumerate(columns):
            mat = osl.get(
                "AlSi10Mg",
                source="neuser22",
                parameters={"section_mm": str(mm)},
                temper="T6" if after else "F",
            )
            r = values(mat, prop)
            check(
                float(r["original_value"]) == nums[2 * i if spread else i], (label, mm)
            )
            check(
                dict(mat.identity.parameters)["solidification_rate_K_per_s"]
                == str(speeds[i]),
                mm,
            )
            n += 1
            if spread:
                check(
                    r["uncertainty_SI"]
                    == nums[2 * i + 1] * (1e6 if prop == "sigma_uts" else 1),
                    (mm, label, "spread"),
                )
                n += 1
    t4 = _text(strip, 9).split("Table 4. Hardness values")[1]
    hardness = rounded(t4, "Hardness in HBW 2.5/62.5 ", 3)
    sd = rounded(t4, "Standard deviation in HBW ", 3)
    t5 = _text(strip, 11).split("Table 5. Comparison of mechanical data")[1]
    for i, name in enumerate(("as-cast", "ht1", "ht2")):
        m = osl.get("study:neuser23-alsi-trc-" + name)
        r = values(m, "brinell_hardness")
        check(
            float(r["original_value"]) == hardness[i] and r["uncertainty_SI"] == sd[i],
            ("TRC hardness", i),
        )
        n += 2
        if i == 1:
            continue
        tag = "as-cast" if i == 0 else "T6/ht2"
        for prop, prefix in (
            ("sigma_uts", "Tensile strength in MPa"),
            ("elongation", "Elongation at fracture in %"),
        ):
            trc = rounded(t5, re.escape(prefix + " (" + tag + ") "), 2)[1]
            check(
                float(values(m, prop)["original_value"]) == trc,
                ("TRC table", tag, prop),
            )
            n += 1
    return n


def _strip_chart(doc):
    """Read Fig. 6 from a fresh page raster. Ignore the thin whiskers and axis labels."""
    import pymupdf

    pix = doc[9].get_pixmap(matrix=pymupdf.Matrix(5, 5))
    rgb = (
        np.frombuffer(pix.samples, dtype=np.uint8)
        .reshape(pix.height, pix.width, pix.n)[:, :, :3]
        .astype(int)
    )
    count = 0
    # Frame zero and upper horizontal grid line, in PDF points.
    for key, color, col, max_value in (
        ("sigma_uts", (68, 114, 196), 241.7, 350),
        ("sigma_y", (237, 125, 49), 260.0, 350),
        ("elongation", (165, 165, 165), 278.4, 30),
    ):
        for i, code in enumerate(("as-cast", "ht1", "ht2")):
            x = round((col + i * 97.3) * 5)
            mask = np.max(abs(rgb[1455:2301, x - 25 : x + 25] - color), axis=2) < 20
            y = (1455 + np.flatnonzero(mask.sum(axis=1) > 27)[0]) / 5
            actual = max_value * (460.4 - y) / (460.4 - 291.0)
            m = osl.get("study:neuser23-alsi-trc-" + code)
            v = m.nominal(key, units="%" if key == "elongation" else "MPa")["value"]
            check(
                abs(actual - v) <= (0.1 if key == "elongation" else 1),
                (code, key, actual, v),
            )
            count += 1
    return count


def _di_cells(docs):
    """Original machine-readable tables, distinct from the repeated RT comparators."""
    count = 0
    for src, page, keys, labels, suffix in (
        (
            "diegidio23-tension",
            4,
            ("sigma_y", "sigma_uts", "elongation"),
            ("AB", "T5", "T6R", "T6B"),
            "",
        ),
        (
            "diegidio23-dlc",
            8,
            ("sigma_y", "sigma_uts", "elongation", "vickers_hardness"),
            ("T5-C", "T6R-C"),
            "-tension",
        ),
    ):
        data = _text(docs[src], page).split("Table 2.")[1]
        pattern = " ".join([r"([\d.]+) ± ([\d.]+)"] * len(keys))
        matches = re.findall(pattern, data)
        check(len(matches) == 4, ("Table 2", src))
        for tag, cell in zip(
            labels, matches if not suffix else matches[::2], strict=True
        ):
            record = osl.get("study:" + src + "-alsi-" + tag.lower() + suffix)
            for j, key in enumerate(keys):
                val, spread = map(float, cell[j * 2 : j * 2 + 2])
                unit_factor = {
                    "sigma_y": 1e6,
                    "sigma_uts": 1e6,
                    "elongation": 0.01,
                    "vickers_hardness": 9806650,
                }[key]
                owner = (
                    osl.get(record.id.removesuffix("-tension") + "-hardness")
                    if key == "vickers_hardness"
                    else record
                )
                stats = owner.statistics(key, None)
                check(
                    math.isclose(stats["value"], val * unit_factor, rel_tol=2e-13),
                    (src, key, tag),
                )
                check(
                    math.isclose(
                        stats["uncertainty"], spread * unit_factor, rel_tol=2e-13
                    ),
                    (src, key, tag, "spread"),
                )
                count += 2
    hot = _text(docs["diegidio22-hot"], 2)
    for line in (
        "150 350 1150 80 50 170",
        "a heating ramp of 30 min",
        "further 30 minutes",
        "at least four samples",
    ):
        check(line in hot, line)
    hcf = docs["diegidio23-hcf"]
    check("25 ◦C" in _text(hcf, 3) and "15 tests" in _text(hcf, 5), "HCF staircase")
    text = _text(hcf, 9)
    for tag, first, last in (("t5", 0, 1), ("t6r", 1, 3)):
        strength = osl.get("study:diegidio23-hcf-alsi-" + tag)
        s = strength.statistics("fatigue_strength_2e6_50", 298.15)
        numbers = re.findall(r"(\d+) ± (\d+) MPa", text)
        check(s["value"] == float(numbers[first][0]) * 1e6, tag)
        if first:
            check(s["uncertainty"] is None and "108 ± 4" in _text(hcf, 17), tag)
        else:
            check(s["uncertainty"] == float(numbers[first][1]) * 1e6, tag)
            count += 1
        count += 1
        check(not strength.available_properties(473.15), "disputed HCF")
        hard = osl.get(strength.id + "-runout").statistics("brinell_hardness", None)
        nums = re.findall(r"(\d+) ± (\d+) HB10", text)
        check(
            (hard["value"], hard["uncertainty"]) == tuple(map(float, nums[last])), tag
        )
        count += 2
    return count


def _di_charts(docs):
    """Compare printed numerals with bar geometry in two versions of the same measurements."""
    count = 0
    for src, key, number, axis_low, axis_high, limit, tol, xs in (
        ("diegidio22-hot", "sigma_y", 45, 223, 55, 600, 7, (160, 264)),
        ("diegidio22-hot", "sigma_uts", 46, 224, 55, 600, 4, (160, 262)),
        ("diegidio22-hot", "elongation", 47, 223, 54, 20, 0.16, (162, 263)),
        ("diegidio22-hot", "hollomon_n", 50, 295, 74, 0.4, 0.003, (186, 325)),
        ("diegidio23-hcf", "sigma_y", 440, 425, 72, 400, 1.6, (245, 330, 498, 581)),
        ("diegidio23-hcf", "sigma_uts", 441, 425, 75, 600, 2, (245, 330, 498, 581)),
        ("diegidio23-hcf", "elongation", 442, 425, 70, 20, 0.15, (245, 330, 498, 581)),
        (
            "diegidio23-hcf",
            "fatigue_strength_2e6_50",
            486,
            425,
            73,
            150,
            0.5,
            (245, 498),
        ),
    ):
        a = image(docs[src], number)
        for index, x in enumerate(xs):
            tag = ("t5", "t6r")[index * 2 // len(xs)]
            unit = {"elongation": "%", "hollomon_n": "1"}.get(key, "MPa")
            if key == "fatigue_strength_2e6_50":
                m = osl.get("study:diegidio23-hcf-alsi-" + tag)
                expected = m.estimate(key, 298.15, units=unit).value
            elif len(xs) == 4 and index % 2 == 0:
                m = osl.get("study:diegidio23-tension-alsi-" + tag)
                expected = m.nominal(key, units=unit)["value"]
            else:
                m = osl.get("study:diegidio22-hot-alsi-" + tag)
                expected = m.estimate(key, 473.15, units=unit).value
            width = 10 if src == "diegidio22-hot" else 23
            im = a[
                axis_high:axis_low, x - width : x + width + (2 if width == 10 else 0)
            ]
            threshold = 120 if width == 10 else 95
            row = (
                axis_high
                + np.flatnonzero((np.ptp(im, axis=2) > threshold).sum(axis=1) > 10)[0]
            )
            measured = (axis_low - row + 1.5) / (axis_low - axis_high) * limit
            check(abs(measured - expected) <= tol, (src, key, tag, expected, measured))
            count += 1
    # Coated columns of Fig. 16, separate from the uncoated staircase.
    coating = docs["diegidio23-dlc"]
    bars = [
        d["rect"]
        for d in coating[12].get_drawings()
        if d["type"] == "f"
        and len(d["items"]) == 1
        and 18 < d["rect"].width < 20
        and d["rect"].height > 40
    ]
    for tag, x in (("t5-c", 255), ("t6r-c", 336)):
        (rect,) = (r for r in bars if r.x0 < x < r.x1)
        m = osl.get("study:diegidio23-dlc-alsi-" + tag + "-fatigue")
        value = m.nominal("fatigue_strength_2e6_50", units="MPa")["value"]
        check(
            abs(rect.height * 200 / (738.4 - 640.6) - value) < 1,
            (tag, "fatigue strength"),
        )
        count += 1
    return count


def verify(folder):
    import pymupdf

    hashes = defaultdict(set)
    for c in osl.conditions():
        if c.id.startswith(
            ("study:", "table:special-metals-625", "obs:lt-cucrzr-ccz", "obs:allen12-")
        ):
            for d in osl.get(c.id).datasets:
                if not d.source_hash_basis.startswith("Normalized numerical cells"):
                    check(
                        bool(d.source_sha256),
                        (d.source.identifier, "missing primary file hash"),
                    )
                    hashes[d.source.identifier].add(d.source_sha256)
    from opensolids._conditions._alsi import _REVIEW_SHA, _SUPPLEMENT_SHA
    from opensolids._conditions._srm import _CERT_SHA
    from opensolids._conditions._zeng import _MANUSCRIPT_SHA

    registry = osl.observations.bundled()
    for name in (
        "dur-palleda",
        "lc-lehmhus",
        "lt-weston",
        "lt-kim",
        "lt-weiss",
        "lt-hust",
        "gc-mahtabi",
        "ni-718-surface",
        "lc-zheng",
        "lt-han",
    ):
        hashes[name].add(registry.sources[name].sha256)
    for name in (
        "ref:in625-lpbf-powder-1-st",
        "ref:in718-waam-horizontal",
        "ref:grcop-42-lpbf-ab-k",
    ):
        d = osl.get(name).datasets[0]
        hashes[d.source.identifier.removeprefix("curated-public-src:")].add(
            d.source_sha256
        )
    for code in ("ss-bam", "el-bam-in718"):
        hashes[code].add(registry.sources[code].sha256)
    hashes["bam-methods"].add(
        "8e219116c579ff7f1ad5065c7332c86fca28f4fdb0b168a26fc0e63dc9f560d5"
    )
    hashes["amb-protocol"].add(
        "be39003b8180f4c8a4416b1f82ac16a23afa901eb04207820ba027d2065e69e9"
    )
    hashes["thiede18"].add(
        "0b98751a9e8092ff9b6e621ade63a2cba1e43ebb64daecb089bc174a0f02ef3b"
    )
    hashes["bast94"].add(
        "11fe6c483a58c80fb01e6ec0ce729ef88d7b1344b6f302533141e8973d6ddb17"
    )
    hashes["zeng-manuscript"].add(_MANUSCRIPT_SHA)
    hashes["naeem-supplement"].add(_SUPPLEMENT_SHA)
    hashes["naeem-review"].add(_REVIEW_SHA)
    hashes["srm-certificate"].add(_CERT_SHA)
    for s in (
        *osl.observations.surface_tests().sources.values(),
        *osl.observations.copper_fatigue().sources.values(),
        *osl.observations.cold_fatigue().sources.values(),
        *osl.observations.nasa_nickel().sources.values(),
        *osl.observations.nasa_rods().sources.values(),
    ):
        hashes[s.source_id].add(s.sha256)
    docs = {}
    supplement = workbook = manuscript = rotor = None
    for name, pins in hashes.items():
        for sha in pins:
            matches = list(folder.glob(sha + ".*"))
            check(len(matches) == 1, (name, sha))
            p = matches[0]
            check(hashlib.sha256(p.read_bytes()).hexdigest() == sha, ("hash", name))
            if p.suffix == ".pdf":
                docs[name] = pymupdf.open(p)
            elif p.suffix == ".xml" and name == "onuike19":
                manuscript = p
            elif p.suffix == ".xml" and name == "scherman22":
                rotor = p
            elif p.suffix == ".xlsx" and name in ("ss-bam", "el-bam-in718"):
                docs[name] = p
            elif p.suffix == ".xlsx":
                workbook = p
            elif p.suffix == ".docx":
                supplement = p
            else:
                raise ValueError(p)
    count = 0
    for k, fn in (
        ("gradl-iac19", _chart_gradl),
        ("biffi24", _chart_biffi),
        ("sadek26", _chart_sadek),
        ("oschwald", _chart_oschwald),
        ("van-cauwenbergh21", _chart_alsi),
    ):
        count += fn(docs[k])
    count += sum(_transport(docs["pintsuk10"]))
    count += _liang_errors(docs["liang19"])
    count += _strip_chart(docs["neuser23"])
    count += _di_charts(docs)
    check(
        osl.observations.dlr_tension().sources["dlr19-dic"].sha256
        in hashes["thiede19"],
        "DLR source digest",
    )
    count += _dlr_tension(docs["thiede19"], docs["thiede18"])
    marks, ono_cells = _ono(docs["ono04-hcf"], docs["ono06-hcf"])
    count += marks
    count += _wire_arc_figures(docs["song23-arc"])
    count += _zeng_paths(docs)
    count += _bond_charts(docs["pianese21"])
    count += _ir_camera(docs["song26"]) + _hemispherical(docs["gabirondo25"])
    tables = (
        _steel(docs)
        + _nickel(docs)
        + _srm(docs)
        + _wires(docs["lt-niu"])
        + ono_cells
        + _alpowder(docs)
        + _allen(docs["allen12"])
        + _tmf(docs["kringe23"])
        + _kasperovich(docs["kasperovich25"])
        + _copper_heat(docs)
        + _bond_tables(docs["pianese21"])
        + _zeng_density(docs)
        + _fracture_and_shear(docs["benzing23"], manuscript)
        + _liang_table(docs["liang19"])
        + _traver(docs["traver23"])
        + _singh05(docs["singh05"])
        + _degroh07(docs["degroh07"])
        + _joints(docs, rotor)
        + _wire_arc_table(docs["song25-waam"], docs["song23-arc"])
        + _bon(docs["bon26"])
        + _eos(docs["eos-alsi10mg"])
        + _billings(docs["billings24"])
        + _bast(docs["bast95"], docs["bast94"])
        + _lpbf_copper(docs["pepato23"], docs["aconity20"])
        + _ornl85(docs["pawel85"])
        + _original_characterization(docs)
        + _resonance_workbooks(docs)
        + _ellis_products(docs["ellis12"])
        + _cast_sections(docs["neuser22"], docs["neuser23"])
        + _di_cells(docs)
        + _gen3csp(workbook)
        + _grcop_tension(docs)
        + _grcop_lcf(docs["demeneghi24"])
        + _tables(docs)
        + _supplement(supplement, docs["van-cauwenbergh21"])
    )
    fits = _ellis_fits(docs["ellis12"], docs["ellis00"]) + _ellis_rate_lines(
        docs["ellis12"]
    )
    for d in docs.values():
        if isinstance(d, pymupdf.Document):
            d.close()
    return {
        "files": sum(map(len, hashes.values())),
        "chart_readings": count,
        "fit_checks": fits,
        "table_checks": tables,
        "normalized_table_checks": _poudel(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--originals", type=Path)
    inputs.add_argument(
        "--poudel-pdf",
        type=Path,
        help="Verify Table 2 in the original article or author's copy",
    )
    args = parser.parse_args()
    print(
        json.dumps(
            verify(args.originals)
            if args.originals
            else {"poudel_cells": _poudel(args.poudel_pdf)}
        )
    )
