"""Compare previously collected standalone inputs with pinned local originals.

Use --originals DIR and files named sha256.ext. No document is fetched. The
EOS sheets are verified in verify_studies.py, which also checks new entries.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import unicodedata
from contextlib import ExitStack
from pathlib import Path

import numpy as np

import opensolids as osl
from opensolids._conditions._copies import COPIES


def check(ok, context):
    if not ok:
        raise ValueError(str(context))


def page(doc, n):
    return unicodedata.normalize(
        "NFKC", " ".join(doc[n - 1].get_text().split())
    ).replace("−", "-")


def matrix(text, width, rows):
    cells = text.strip().split()[: width * rows]
    return (
        np.array([np.nan if x == "-" else float(x) for x in cells])
        .reshape(rows, width)
        .T
    )


def match(pattern, text, group=1):
    found = re.search(pattern, text)
    check(found, (pattern, text[:60]))
    return found[group]


def numbers(text):
    return [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", text)]


class Check:
    """Compare native coordinates and the actual public SI result independently."""

    def __init__(self, source):
        self.source = source
        self.data = {}
        for c in osl.conditions(source=source):
            if not c.id.startswith("table:"):
                continue
            for d in osl.get(c.id).datasets:
                check(
                    d.source_sha256 == COPIES[source] and d.key not in self.data,
                    (source, d.key),
                )
                self.data[d.key] = d
        self.cells = 0
        check(self.data, source)

    def match(self, key, ts, values, unit="degC", *, ref=None, tolerance=None):
        d = self.data.pop(key)
        check(d.reference_K == ref, (self.source, key, "reference", d.reference_K, ref))
        m = osl.get(d.owner)
        if ts is None:
            check(d.method == "nominal", (d.owner, key))
            actual = [m.nominal(key)["value"]]
            wanted = [values]
        else:
            ts = np.atleast_1d(ts)
            expected = np.atleast_1d(values)
            valid = np.isfinite(expected)
            wanted = expected[valid]
            temperatures = ts[valid] + (273.15 if unit == "degC" else 0)
            check(
                len(d.temperatures) == len(temperatures)
                and np.allclose(d.temperatures, temperatures, atol=1e-10, rtol=0),
                (self.source, key, d.temperatures, temperatures),
            )
            actual = [m.estimate(key, t).value for t in d.temperatures]
        check(
            len(wanted) == len(actual)
            and np.allclose(actual, wanted, rtol=2e-12, atol=tolerance or 0),
            (self.source, key, actual, wanted),
        )
        self.cells += len(actual)

    def constant(self, key, ts, value):
        self.match(key, [ts[0], ts[-1]], [value, value])

    def done(self):
        check(not self.data, (self.source, "unchecked", sorted(self.data)))
        return self.cells


def _models(docs):
    def tab(src, docpage, after, nrows, width):
        checker = Check(src)
        rows = page(docs[src], docpage).split(after)[-1]
        return checker, matrix(rows, width, nrows)

    r, (t, rho, k, cp, alpha, e, y) = tab("rong-6061", 3, "Yield Stress (MPa)", 6, 7)
    for key, values in (
        ("rho", rho),
        ("k", k),
        ("cp", cp),
        ("alpha_model", alpha * 1e-6),
        ("E", e * 1e9),
        ("sigma_y_model", y * 1e6),
    ):
        r.match(key, t, values)
    count = r.done()

    r, (t, k, cp, e, alpha, y) = tab("nain-316l", 5, "(MPa)", 9, 6)
    for key, values in (
        ("k", k),
        ("cp", cp),
        ("E", e * 1e9),
        ("alpha_model", alpha * 1e-5),
        ("sigma_y_model", y * 1e6),
    ):
        r.match(key, t, values)
    check("taken as 0.3 [11]" in page(docs[r.source], 5), r.source)
    r.constant("nu", t, 0.3)
    count += r.done()

    r = Check("su-etp")
    text = page(docs[r.source], 5).split("Table 4. Physical property parameters")[1]
    t, e, rho, _, nu, alpha, k, cp = matrix(text[text.index("20 109 ") :], 8, 7)
    for key, v in (("E", e * 1e9), ("alpha_model", alpha * 1e-5), ("k", k), ("cp", cp)):
        r.match(key, t, v)
    for key, v in (("nu", nu), ("rho", rho)):
        check(len(set(v)) == 1, key)
        r.constant(key, t, v[0])
    count += r.done()

    r = Check("ferraiuolo-c18150")
    text = page(docs[r.source], 8)
    a = text.split("Table 3. Thermal")[1].split("Table 4. Mechanical")[0]
    t, rho, k, cp, alpha = matrix(a.split("[1/K]")[1].replace(" × 10-6", ""), 5, 3)
    for key, v in (("rho", rho), ("cp", cp), ("k", k), ("alpha_model", alpha * 1e-6)):
        r.match(key, t, v, "K")
    t, e, nu, y, _ = matrix(text.split("Ultimate Tensile Strength [MPa]")[1], 5, 4)
    for key, v in (("E", e * 1e9), ("nu", nu), ("sigma_y_model", y * 1e6)):
        r.match(key, t, v, "K")
    count += r.done()

    r = Check("malmelov-625")
    text = page(docs[r.source], 4)
    t, k, a, e, tc, cp = matrix(
        text.split("Table 1. Temperature dependent")[1].split("[30]")[1], 6, 12
    )
    for key, v in (("k", k), ("alpha_model", a * 1e-6), ("E", e * 1e9)):
        r.match(key, t[:-1], v[:-1])
    r.match("cp", tc, cp)
    r.constant("rho", t[:-1], float(match(r"density was ([\d.]+) g/cm3", text)) * 1000)
    r.match(
        "latent_heat",
        None,
        float(match(r"solidification was (\d+) kJ/kg", text)) * 1000,
    )
    check(
        "1189–1336" in text
        and "1137" in text
        and "tangent coefficient" in page(docs[r.source], 3),
        r.source,
    )
    count += r.done()

    r = Check("failla-718")
    text = page(docs[r.source], 14)
    t, k, cp = matrix(
        text.split("Table A1. Temperature-dependent")[1].split("(J/kgK)")[1], 3, 8
    )
    r.match("k", t, k)
    r.match("cp", t, cp)
    t, e, y, a = matrix(
        text.split("Coefficient of Thermal Expansion")[1].replace(" × 10-5", ""), 4, 8
    )
    r.match("E", t, e * 1e9)
    r.match("sigma_y_model", t, y * 1e6)
    r.match("alpha_model", t, a * 1e-5)
    r.constant("nu", t, float(match(r"Poisson ratio was taken as ([\d.]+)", text)))
    para = page(docs[r.source], 13)
    r.constant("rho", [20, 900], int(match(r"Density was taken as (\d+) kg/m3", para)))
    r.match("latent_heat", None, int(match(r"fusion of (\d+) J/g", para)) * 1000)
    check("1260" in para and "1336" in para, r.source)
    count += r.done()

    r = Check("hu-6061-t6")
    text = page(docs[r.source], 3).split("Table 2. Thermophysical")[1]
    t = numbers(text.split("Material Properties")[1].split("6061-T6")[0])
    e = re.findall(r"([\d.]+) × 104", text)
    alpha = re.findall(r"([\d.]+) × 10-5", text)
    r.match("E", t, np.float64(e) * 1e10)
    r.match("alpha_model", t, np.float64(alpha) * 1e-5)
    for marker, key, scale in (
        ("Poisson ratio", "nu", 1),
        ("1K-1)", "cp", 1),
        ("Yield stress (MPa)", "sigma_y_model", 1e6),
    ):
        r.match(key, t, np.float64(text.split(marker)[1].split()[:6]) * scale)
    count += r.done()

    r = Check("wu-alsi10mg")
    text = page(docs[r.source], 8).split("Table 2. Thermophysical")[-1]
    t = numbers(text.split("Thermal conductivity")[0])[-5:]
    r.match("k", t, numbers(text.split("Specific heat")[0])[-5:])
    r.match("cp", t, numbers(text.split("Density,")[0])[-5:])
    r.constant("rho", t, numbers(text)[-1])
    text = page(docs[r.source], 9).split("Table 3. Mechanical")[-1]
    check(t == numbers(text.split("Modulus of elasticity")[0])[-5:], r.source)
    for key, marker, scale in (
        ("E", "The yield strength", 1e9),
        ("sigma_y_model", "Coefficient of thermal", 1e6),
        ("alpha_model", "Poisson", 1e-6),
    ):
        r.match(key, t, np.float64(numbers(text.split(marker)[0])[-5:]) * scale)
    r.constant("nu", t, float(match(r"Poisson.+?(0\.\d+)", text)))
    return count + r.done()


def _ram2_density(doc):
    import pymupdf

    check(199 in {r[0] for r in doc[8].get_images()}, "Rosito Fig. 4")
    pix = pymupdf.Pixmap(doc, 199)
    rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
        pix.height, pix.width, pix.n
    )[:, :, :3]
    dark = rgb.mean(2) < 118

    def axis(mask, values):
        runs = np.flatnonzero(mask)
        groups = np.split(runs, np.where(np.diff(runs) > 1)[0] + 1)
        ticks = np.array([g.mean() for g in groups])
        transform = np.poly1d(np.polyfit(ticks, values, 1))
        check(
            np.max(np.abs(transform(ticks) - values))
            < 0.01 * abs(values[1] - values[0]),
            "Rosito scale",
        )
        return transform

    ved = axis(dark[852, :], np.arange(50, 141, 10))
    density = axis(dark[:851, 131], np.linspace(2.72, 2.58, 8))
    r, g, b = rgb.transpose(2, 0, 1)
    y, x = np.where((r < 90) & (g < 92) & (b > 151))
    y = y[abs(ved(x) - 90) < 2]
    check(len(y) > 200 and np.ptp(y) < 30, "Expected one blue triangular symbol")
    return round(float(density(y.mean())), 3) * 1000


def _physical(docs):
    r = Check("rosito-ram2")
    doc = docs[r.source]
    r.match("rho", None, _ram2_density(doc))
    text = page(doc, 13).split("A6061 [35] E (GPa)")[-1]
    check("Six dog bone specimens" in page(doc, 5), "Rosito n")
    pairs = re.findall(r"([\d.]+) ± ([\d.]+)", text)[:4]
    for (value, err), (key, scale) in zip(
        pairs,
        [("E", 1e9), ("sigma_y", 1e6), ("sigma_uts", 1e6), ("elongation", 0.01)],
        strict=True,
    ):
        ev = osl.get(r.data[key].owner).nominal(key)["evidence"][0]
        check(
            math.isclose(ev["uncertainty_SI"], float(err) * scale) and ev["n"] == 6, key
        )
        r.match(key, None, float(value) * scale)
    count = r.done()
    r = Check("dao-t6511")
    doc = docs[r.source]
    fields = page(doc, 11).split("Al 6061-T6511 ")[1].split()
    check(
        "66.8 GPa" in page(doc, 6)
        and "assigned a typical value of 0.33" in page(doc, 10),
        r.source,
    )
    check(
        "Estimated at 0% offset" in page(doc, 11) and "0.1 kgf" in page(doc, 11),
        r.source,
    )
    r.match("E_compression", None, float(fields[0]) * 1e9)
    r.match("nu", None, float(fields[1]))
    r.match("compressive_yield", None, float(fields[3].rstrip("b")) * 1e6)
    r.match("vickers_hardness", None, float(fields[6].rstrip("c")) * 9806650)
    count += r.done()
    r = Check("kaiser-6061")
    text = page(docs[r.source], 2)
    check(
        "23.6 micro" in text and "13.1 micro" in text and round(13.1 * 1.8, 1) == 23.6,
        r.source,
    )
    r.match("alpha_mean", 100, 23.6e-6, ref=293.15)
    count += r.done()
    r = Check("aurubis-c18150")
    text = page(docs[r.source], 1)
    check("applies to the soft condition only" in text and "20-300°C" in text, r.source)
    cells = text.split("[%IACS]")[1].split()
    check(cells[0] == "1081", r.source)
    r.match("rho", None, float(cells[1]) * 1000)
    r.match("cp", 20, float(cells[2]) * 1000)
    r.match("E_unspecified", None, float(cells[3]) * 1e9)
    r.match("k", None, float(cells[4]))
    r.match(
        "alpha_mean",
        300,
        float(match(r"20-300°C .+?([\d]+\.\d+) Bend", text)) * 1e-6,
        ref=293.15,
    )
    count += r.done()
    for name, grade, num in (
        ("assda-ss316", "S31600", "1.4401"),
        ("assda-ss316l", "S31603", "1.4404"),
    ):
        r = Check(name)
        text = page(docs[name], 1)
        check("ANNEALED CONDITION" in text, name)
        column = text[text.index("S20100") : text.index("DUPLEX")].split()
        grade_index = column.index(grade)
        check(column[18 + grade_index] == num, name)
        rho, e, a1, a2, a3, k, _, resistivity = map(
            float, column[grade_index + 36 :: 18]
        )
        r.match("rho", None, rho)
        r.match("E_unspecified", 20, e * 1e9)
        r.match(
            "alpha_mean", [100, 300, 500], np.array([a1, a2, a3]) * 1e-6, ref=293.15
        )
        r.match("k", 100, k)
        r.match("electrical_resistivity", 20, resistivity * 1e-9)
        count += r.done()
    return count


def _cda(files):
    count = 0
    for source in ("cda-c10100", "cda-c11000"):
        text = html.unescape(
            " ".join(re.sub("<[^>]*>", " ", files[source].read_text()).split())
        )
        r = Check(source)
        grade = source.split("-")[1].upper()
        check(grade in text, source)
        data = text.split("Melting Point - Liquidus °F ")[1].split(
            "Fabrication Properties"
        )[0]
        upper, lower = numbers(data)[:2]
        (tr,) = osl.get(r.data["k"].owner).identity.transitions
        check(
            math.isclose(tr.minimum_K, (lower - 32) / 1.8 + 273.15)
            and math.isclose(tr.maximum_K, (upper - 32) / 1.8 + 273.15),
            source,
        )
        # International Table Btu and exact pound / inch definitions.
        pound, inch, btu = 0.45359237, 0.0254, 1055.05585262
        ksi = 1000 * pound * 9.80665 / inch**2
        e = float(match(r"in Tension ksi (\d+)", data))
        g = float(match(r"Rigidity ksi (\d+)", data))
        r.match("E", None, e * ksi)
        r.match("G_unspecified", None, g * ksi)
        if "nu" in r.data:
            r.match("nu", None, round(e / (2 * g) - 1, 2))
        r.match(
            "rho",
            20,
            float(match(r"Density lb/cu in. at 68°F ([\d.]+)", data)) * pound / inch**3,
        )
        r.match(
            "cp",
            20,
            float(match(r"Heat Capacity .+?68°F ([\d.]+)", data)) * btu * 1.8 / pound,
        )
        r.match(
            "k",
            20,
            float(match(r"Thermal Conductivity .+?68°F ([\d.]+)", data))
            * btu
            * 1.8
            / (12 * inch * 3600),
        )
        means = re.findall(r"\(68 – (\d+)°F\) ([\d.]+)", data)
        r.match(
            "alpha_mean",
            [(int(f) - 32) / 1.8 for f, _ in means],
            [float(v) * 1.8e-6 for _, v in means],
            ref=293.15,
        )
        count += r.done()
    return count


# Piecewise form printed on page 3 (first-order derivative of strain).
pieces = (
    (20, 28, (-0.037, 9.46e-3, -7.70e-4, 5.301e-5)),
    (28, 41, (2.643, -2.7765e-1, 9.4842e-3, -6.906e-5)),
    (41, 62.5, (-0.111, -7.616e-2, 4.5698e-3, -2.9105e-5)),
    (62.5, 90, (-7.500, 2.7851e-1, -1.1049e-3, 1.160e-6)),
    (90, 178, (-8.528, 3.12779e-1, -1.48566e-3, 2.5705e-6)),
    (178, 350, (4.788, 8.8354e-2, -2.24845e-4, 2.0939e-7)),
    (350, 800, (13.385, 1.4668e-2, -1.4314e-5, 8.883e-9)),
)


def eval_alpha(t, s=0):
    if not s:
        coeff = next(c for lo, hi, c in pieces if lo <= t <= hi)
        return math.fsum(a * t**i for i, a in enumerate(coeff))
    return math.fsum(
        (min(t, hi) ** i - lo**i) * a / i
        for lo, hi, c in pieces
        if t > lo
        for i, a in enumerate(c, 1)
    )


def _certificate(doc):
    # Coefficients on page 3 copied independently of the rounded table on page 1.
    # Prefer the piecewise form. In this scan, signs on a0 and b1 of the
    # truncated-power form are indistinct.
    check(len(doc) == 4 and len(doc[0].get_images()) > 0, "SRM 736 scan")
    r = Check("nist-srm736")
    grid = sorted([*range(20, 170, 10), *range(180, 801, 20), 293])
    r.match(
        "alpha",
        grid,
        [eval_alpha(t) * 1e-6 for t in grid],
        "K",
        ref=293,
        tolerance=0.005e-6,
    )
    r.match(
        "eps_th",
        grid,
        [(eval_alpha(t, 1) - eval_alpha(293, 1)) * 1e-6 for t in grid],
        "K",
        ref=293,
        tolerance=0.6e-6,
    )
    return r.done()


def _wsu(doc):
    # Secondary scanned table, double-entered in its original imperial
    # columns for temperatures and conductivity. cp and a are metric only.
    check(len(doc) == 23 and len(doc[20].get_images()) > 0, "WSU table")
    r = Check("wsu-ram2-t62")
    ts = (np.array([77, 104, 140, 176, 212, 248, 284, 320, 356]) - 32) / 1.8
    r.match(
        "cp",
        ts,
        np.array([1.05, 1.14, 1.15, 1.13, 1.17, 1.17, 1.22, 1.22, 1.23]) * 1000,
    )
    r.match(
        "diffusivity",
        ts,
        np.array([66.2, 66.5, 66.8, 67.3, 67.4, 67.6, 67.7, 67.8, 67.8]) * 1e-6,
    )
    factor = 1055.05585262 * 0.0254 * 1.8 / (0.3048**2 * 3600)
    # Both integer columns rounded separately, so allow half a unit from each.
    r.match(
        "k",
        ts,
        np.array([1300, 1417, 1411, 1387, 1440, 1426, 1512, 1504, 1514]) * factor,
        tolerance=(1 + factor) / 2,
    )
    return r.done()


def _vonka(doc):
    from low_temperature_sources import sheet_estimates

    states = {state: Check("vonka-" + state) for state in "ahx"}
    grids = {s: r.data["k"].temperatures for s, r in states.items()}
    estimate = sheet_estimates(doc, grids)
    for s, r in states.items():
        r.match("k", grids[s], np.array(estimate[s], dtype=float), "K")
    return sum(r.done() for r in states.values())


def _moose(file):
    # Read just the scalar coefficients and compare the polynomial and SI
    # results. Never compile, evaluate or execute third-party source text.
    r = Check("moose-316")
    lines = [
        line
        for line in file.read_text().splitlines()
        if "return " in line and " T " in line
    ]
    for key, line in zip(("cp", "k", "rho"), lines, strict=True):
        terms = line.replace("pow<2>", "pow").replace("- ", "-").replace("+ ", "+")
        coeff = tuple(
            reversed([float(x) for x in re.findall(r"[+-]?\d+\.\d+(?:e-\d+)?", terms)])
        )
        d = r.data.pop(key)
        check(d.coefficients == coeff and d.temperatures == (298.15, 1573.15), key)
        for t in (298.15, 800, 1573.15):
            value = osl.get(d.owner).estimate(key, t).value
            check(
                math.isclose(
                    value,
                    math.fsum(a * t**i for i, a in enumerate(coeff)),
                    rel_tol=1e-12,
                ),
                key,
            )
            r.cells += 1
    return r.done()


def verify(originals):
    import pymupdf

    files = {}
    docs = {}
    with ExitStack() as stack:
        for src, pin in COPIES.items():
            if src == "eos-alsi10mg":
                continue
            choices = list(originals.glob(pin + ".*"))
            check(len(choices) == 1, (src, pin))
            f = files[src] = choices[0]
            check(hashlib.sha256(f.read_bytes()).hexdigest() == pin, src)
            if f.suffix == ".pdf":
                docs[src] = stack.enter_context(pymupdf.open(f))
        return {
            "files": len(set(files.values())),
            "models": _models(docs),
            "physical": _physical(docs),
            "cda": _cda(files),
            "certificate": _certificate(docs["nist-srm736"]),
            "wsu": _wsu(docs["wsu-ram2-t62"]),
            "vonka": _vonka(docs["vonka-a"]),
            "moose": _moose(files["moose-316"]),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", required=True, type=Path)
    print(json.dumps(verify(parser.parse_args().originals)))
