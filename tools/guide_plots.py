"""Rebuild the field guide figures and their numerical downloads from OpenSolids.

Only the standard library and the installed package are required in release CI.
SVG coordinates use the same 960-unit canvas across each figure.
"""

from __future__ import annotations

import csv
import io
import math
import runpy
from collections import Counter
from html import escape
from itertools import pairwise

import opensolids as osl

INK = "#0c283e"
PAPER = "#f8f4e9"
TEAL = "#00736d"
RUST = "#c54b15"
MUTED = "#405d69"
RULE = "#c9d1ca"


def plate(title, description, content, height):
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="desc">{escape(description)}</desc>',
            f'<rect width="960" height="{height}" rx="16" fill="{PAPER}"/>',
            f'<g font-family="system-ui, sans-serif" fill="{INK}">',
            *content,
            "</g></svg>\n",
        ]
    )


def label(x, y, text, size=21, anchor="start", color=INK, weight=550):
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" '
        f'font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(text))}</text>'
    )


def header(title, badge):
    return [
        f'<path fill="{INK}" d="M0 16Q0 0 16 0H944Q960 0 960 16V78H0Z"/>',
        (
            '<g transform="translate(35 23) skewX(-23)"><rect width="10" height="32" fill="#ff792e"/>'
            '<rect x="14" width="10" height="32" fill="#ffcf65"/>'
            '<rect x="28" width="10" height="32" fill="#80d8c9"/></g>'
        ),
        label(86, 50, title, 31, color="#fff5db", weight=740),
        label(932, 49, badge, 23, "end", "#80d8c9", 650),
    ]


def line(x, y, x2, y2, color=RULE, width=1.5):
    return f'<path d="M{x:.2f} {y:.2f}L{x2:.2f} {y2:.2f}" stroke="{color}" stroke-width="{width}"/>'


def marker(x, y, color, title, square=False, *, compact=False):
    if square:
        tag = f'rect x="{x - 6:.2f}" y="{y - 6:.2f}" width="12" height="12"'
    else:
        tag = f'circle cx="{x:.2f}" cy="{y:.2f}" r="{4 if compact else 6}"'
    return f'<{tag} fill="{PAPER}" stroke="{color}" stroke-width="{2.5 if compact else 3.5}"><title>{escape(title)}</title></{tag.split()[0]}>'


def table(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def grcop():
    """Separate two studies and draw only within each study's profile support."""
    samples = [
        osl.get("ref:grcop-42-lpbf-ht-k"),
        osl.get("ref:grcop-42-1-lpbf-bhandari"),
    ]
    cold = osl.material("grcop-42-lpbf-ht-k").curve("k").temperatures
    hot = osl.material("grcop-42-1-lpbf-bhandari").curve("k").temperatures
    if (
        cold[-1] != 200
        or hot[0] != 298.15
        or any(m.sweep("k", [250], missing="none") != (None,) for m in samples)
    ):
        raise ValueError("Reassess the GRCop-42 gap and source boundaries")

    def x(t):
        return 77 + 0.842 * t

    def y(k):
        return 406 - 2.40 * (k - 240)

    fig = header("GRCop-42  /  Conductivity", "LPBF   ·   W/(m·K)")
    fig += [
        marker(38, 112, TEAL, "Cortis et al."),
        label(56, 120, "Cryogenic tests", 22),
        marker(293, 112, RUST, "Bhandari et al.", True),
        label(312, 120, "Bhandari · build 1", 22),
        label(668, 120, "Separate conditions", 22, color=MUTED),
    ]
    left, right = x(cold[-1]), x(hot[0])
    fig.append(
        f'<rect x="{left:.2f}" y="142" width="{right - left:.2f}" height="264" fill="#f6e6b9"/>'
    )
    for val in range(240, 341, 20):
        fig += [
            line(x(0), y(val), x(1000), y(val)),
            label(64, y(val) + 7, val, 20, "end", MUTED),
        ]
    for t in (40, 200, 400, 600, 800, 1000):
        fig += [
            line(x(t), 406, x(t), 414, INK, 2),
            label(x(t), 439, t, 20, "middle", MUTED),
        ]
    fig += [label(501, 473, "Temperature (K)", 22, "middle", INK, 670)]
    rows = []
    for metal, temperatures, color in [
        (samples[0], cold, TEAL),
        (samples[1], hot, RUST),
    ]:
        traces = metal.sweep("k", temperatures)
        points = []
        dots = []
        for trace in traces:
            raw = trace.records()
            t = trace.temperature_K
            values = [point.value for point in raw]
            if (
                len(values) != 1
                or trace.proxy
                or trace.method != "point"
                or trace.units != "W/(m*K)"
                or not 0 <= t <= 1000
                or not 240 <= min(values) <= trace.value <= max(values) <= 350
            ):
                raise ValueError("Unexpected GRCop-42 basis, grade or scale")
            points.append((x(t), y(trace.value)))
            dots.append(
                marker(
                    x(t),
                    y(trace.value),
                    color,
                    f"{t:g} K · {trace.value:.2f} W/(m·K)",
                    color == RUST,
                )
            )
            rows.append(
                {
                    "T_K": t,
                    "k_W_mK": trace.value,
                    "condition_id": metal.id,
                    "source": trace.source.url,
                    "method": trace.method,
                    "origin": trace.origin,
                    "row_ids": "|".join(trace.row_ids),
                    "version": osl.__version__,
                }
            )

        def coords(pairs):
            return " ".join(f"{a:.2f},{b:.2f}" for a, b in pairs)

        fig += [
            f'<polyline points="{coords(points)}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round"/>',
            *dots,
        ]
    fig += [
        f'<path d="M{left + 8:.2f} 337v9H{right - 8:.2f}v-9" fill="none" stroke="{INK}" stroke-width="2.5"/>',
        line(right - 8, 346, 354, 346, INK, 2.5),
        f'<rect x="355" y="319" width="412" height="64" fill="{PAPER}"/>',
        label(370, 342, "No estimate", 23, weight=740),
        label(370, 370, "Above 200 K and below 298.15 K", 20, color=MUTED),
    ]
    return plate(
        "GRCop-42 conductivity across two LPBF studies",
        "Unconnected temperature domains. The first covers 40–200 K. The second shows only build 1 over 298.15–973.15 K. "
        "Adapted from Cortis et al., doi:10.3390/met15060604 and Bhandari et al., doi:10.3390/jmmp7050160, CC BY 4.0.",
        fig,
        494,
    ), table(rows)


def strength():
    """Yield strength is only shown at the exact reported temperatures."""
    fig = header("AlSi10Mg  /  Yield strength", "LPBF   ·   MPa")
    fig += [
        label(28, 118, "Test", 20, color=MUTED),
        label(148, 118, "From Z", 20, color=MUTED),
        label(934, 118, "Mean ± SD", 20, "end", MUTED),
    ]
    rows = []

    def x(value):
        return 263 + 2.70 * value

    for tick in (0, 50, 100, 150):
        fig += [
            line(x(tick), 133, x(tick), 525),
            label(x(tick), 118, tick, 20, "middle", MUTED),
        ]
    for group, temp in enumerate((125, 250, 450)):
        base = 166 + group * 132
        fig += [
            line(25, base - 33, 935, base - 33),
            label(28, base + 42, f"{temp} °C", 24, weight=720),
        ]
        for i, (angle, color) in enumerate(((0, TEAL), (45, "#345879"), (90, RUST))):
            y = base + i * 36
            mid = f"alsi10mg-lpbf-sr-{angle}deg"
            t = temp + 273.15
            point = osl.evaluate(mid, "sigma_y", t, units="MPa", purpose="reference")
            (spread,) = point.uncertainty
            v = point.value
            sd = spread["value"]
            if (
                spread["kind"] != "standard deviation"
                or spread["units"] != "MPa"
                or not 0 <= v - sd <= v + sd <= 180
            ):
                raise ValueError("Review strength units or uncertainty")
            lo, hi = x(v - sd), x(v + sd)
            fig += [
                label(210, y + 7, f"{angle}°", 20, "end", color, 660),
                line(x(0), y, x(v), y, color, 12),
                line(lo, y, hi, y, INK, 3),
                line(lo, y - 9, lo, y + 9, INK, 3),
                line(hi, y - 9, hi, y + 9, INK, 3),
                label(934, y + 7, f"{v:.2f} ± {sd:.2f}", 20, "end", INK, 620),
            ]
            rows.append(
                {
                    "T_C": temp,
                    "T_K": t,
                    "polar_deg": angle,
                    "yield_MPa": f"{v:.2f}",
                    "sd_MPa": spread["reported"],
                    "material_id": mid,
                    "row_id": point.row_ids[0],
                    "source": point.sources[0].url_or_citation_id,
                    "version": osl.__version__,
                }
            )
    fig += [
        line(25, 526, 935, 526),
        label(
            28,
            561,
            "Stress relieved on plate   ·   Whiskers show one reported standard deviation.",
            20,
            color=MUTED,
        ),
    ]
    return plate(
        "Stress-relieved AlSi10Mg yield strength by test temperature and polar angle",
        "0, 45 and 90 degrees from build Z at 125, 250 and 450 °C. No interpolation. Values are means with one standard deviation, in MPa. Adapted from Lehmhus et al., Table A2, doi:10.3390/ma15207386, CC BY 4.0.",
        fig,
        586,
    ), table(rows)


def routes():
    """Subtract matched-temperature wrought results, never an interpolated baseline."""
    fig = header("Inconel 625  /  Conductivity", "Difference from wrought")
    fig += [
        label(25, 117, "Δk in W/(m·K)", 22, weight=670),
        '<rect x="461" y="98" width="26" height="19" rx="3" fill="#00736d"/>',
        label(498, 116, "LPBF", 22),
        '<rect x="614" y="98" width="26" height="19" rx="3" fill="#c54b15"/>',
        label(650, 116, "Powder DED", 22),
    ]

    def y(val):
        return 341 - 165 * val

    for delta in (-0.4, 0, 0.4, 0.8, 1.2):
        fig += [
            line(
                81,
                y(delta),
                935,
                y(delta),
                INK if delta == 0 else RULE,
                2 if delta == 0 else 1.5,
            ),
            label(
                68,
                y(delta) + 7,
                "0" if not delta else f"{delta:+.1f}",
                20,
                "end",
                MUTED,
            ),
        ]
    ids = [f"in625-{route}-bhandari" for route in ("wrought", "lpbf", "ded")]
    temps = osl.material(ids[0]).curve("k").temperatures
    if len(temps) != 11 or not all(
        osl.material(mid).curve("k").temperatures == temps for mid in ids
    ):
        raise ValueError("Recheck the shared IN625 test temperatures")
    rows = []
    for i, t in enumerate(temps):
        wrought, lpbf, ded = results = [
            osl.evaluate(mid, "k", t, purpose="reference") for mid in ids
        ]
        if any(
            p.units != "W/(m*K)"
            or p.sources[0].source_id != "curated-public-src:bhandari"
            for p in results
        ):
            raise ValueError("Inconsistent basis in IN625 comparison")
        degrees = wrought.evidence[0]["temperature"]
        x = 120 + i * 77
        changes = [round(p.value - wrought.value, 1) for p in (lpbf, ded)]
        for v, offset, color in zip(changes, (-13, 13), (TEAL, RUST), strict=True):
            if not -0.4 <= v <= 1.2:
                raise ValueError("Review IN625 comparison scale")
            if v == 0:
                fig.append(
                    marker(x + offset, y(0), color, "Equal reported conductivities")
                )
            else:
                fig.append(line(x + offset, y(0), x + offset, y(v), color, 21))
        fig.append(label(x, 441, degrees, 20, "middle", MUTED))
        rows.append(
            {
                "T_C": degrees,
                "T_K": t,
                "wrought_W_mK": wrought.value,
                "LPBF_W_mK": lpbf.value,
                "powder_DED_W_mK": ded.value,
                "LPBF_minus_wrought_W_mK": changes[0],
                "powder_DED_minus_wrought_W_mK": changes[1],
                "wrought_row": wrought.row_ids[0],
                "LPBF_row": lpbf.row_ids[0],
                "powder_DED_row": ded.row_ids[0],
                "source": wrought.sources[0].url_or_citation_id,
                "version": osl.__version__,
            }
        )
    fig += [
        label(508, 476, "Test temperature (°C)", 22, "middle", weight=680),
        label(
            508,
            508,
            "Equal spacing by test point   ·   Open circles mark zero difference.",
            19,
            "middle",
            MUTED,
        ),
    ]
    return plate(
        "Inconel 625 conductivity relative to the wrought sample",
        "Differences from the reported wrought conductivity at each of eleven test temperatures. "
        "Bars describe the tabulated conditions, not a causal effect of the process. Adapted from Bhandari et al., Table 2, doi:10.3390/jmmp7050160, CC BY 4.0.",
        fig,
        532,
    ), table(rows)


COLUMNS = (
    ("k", "Conductivity", "W/(m*K)", "W/(m·K)"),
    ("cp", "Specific heat", "J/(kg*K)", "J/(kg·K)"),
    ("rho", "Density", "kg/m^3", "kg/m³"),
    ("diffusivity", "Diffusivity", "mm^2/s", "mm²/s"),
    ("E", "Modulus", "GPa", "GPa"),
)


def snapshot():
    """One temperature, actual source per cell. Never replace static E by dynamic E."""
    profiles = {
        "IN718 · LPBF": "ref:in718-lpbf-as-deposited",
        "CuCrZr · LPBF": "ref:cucrzr-lpbf-bhandari",
        "GRCop-42 · 1": "ref:grcop-42-1-lpbf-bhandari",
        "GRCop-84 · 1": "ref:grcop-84-1-lpbf-bhandari",
        "AlSi10Mg · 4": "obs:lc-akwaboa-4",
        "AlSi10Mg · 5": "obs:lc-akwaboa-5",
        "GRCop-42 · 6": "obs:tm-lpbf-42-6",
        "IN625 · DED": "ref:in625-ded-bhandari",
        "316L · DED": "ref:ss316l-ded-bhandari",
    }
    fig = header("AM conditions at 500 K", "One history per row")
    fig += [label(26, 125, "Material", 20, color=MUTED)]
    for j, (_, name, _, symbol) in enumerate(COLUMNS):
        x = 284 + j * 145
        fig += [
            label(x, 113, name, 19, "middle", weight=680),
            label(x, 139, symbol, 18, "middle", MUTED),
        ]
    rows = []
    for i, (name, ident) in enumerate(profiles.items()):
        metal = osl.get(ident)
        y = 152 + i * 47
        fig.append(label(25, y + 29, name, 22, weight=640))
        available = metal.at(500)
        for j, (key, _, unit, _) in enumerate(COLUMNS):
            x = 284 + j * 145
            trace = metal.estimate(key, 500, units=unit) if key in available else None
            if trace is None:
                status, display, background, ink = "gap", "—", "#eae9e1", "#667883"
            else:
                if trace.source.route not in (
                    "LPBF",
                    "DED",
                    "WAAM",
                ) or trace.origin.endswith("model"):
                    raise ValueError(f"Review AM status for {metal.name} {key}")
                status, display, background, ink = (
                    "AM",
                    f"≈ {trace.value:.3g}"
                    if "digitized" in trace.input_basis
                    else f"{trace.value:.4g}",
                    "#c6e8df",
                    "#0b554f",
                )
            fig += [
                f'<rect x="{x - 69}" y="{y}" width="138" height="41" rx="6" fill="{background}"/>',
                label(x, y + 29, display, 23, "middle", ink, 670),
            ]
            rows.append(
                {
                    "profile": metal.id,
                    "T_K": 500,
                    "property": key,
                    "status": status,
                    "value": trace.value if trace else None,
                    "unit": unit,
                    "method": trace.method if trace else "",
                    "origin": trace.origin if trace else "",
                    "input_basis": "|".join(trace.input_basis) if trace else "",
                    "series_number": trace.series_number if trace else None,
                    "source_id": trace.source.identifier if trace else "",
                    "source_material": trace.source.material if trace else "",
                    "source_route": trace.source.route if trace else "",
                    "source_url": trace.source.url if trace else "",
                    "proxy_reason": trace.proxy if trace else "",
                    "row_ids": "|".join(trace.row_ids) if trace else "",
                    "profile_revision": metal.revision,
                    "version": osl.__version__,
                }
            )
    fig += [
        label(28, 610, "AM source", 20, color=TEAL, weight=700),
        label(187, 610, "≈  Chart input", 20, color=TEAL, weight=660),
        label(
            385,
            610,
            "One source per row",
            20,
            color="#79370d",
            weight=660,
        ),
        label(926, 610, "—  No estimate", 21, "end", MUTED),
    ]
    return plate(
        "AM profile estimates and gaps at 500 K",
        "Nine separate conditions and five properties. Includes interpolation within each record. "
        "≈ flags one or more inputs read from a chart. See the companion CSV for provenance and the original sources in NOTICE.md.",
        fig,
        636,
    ), table(rows)


def evidence(path):
    """Represent every reviewed priority cell, keeping literal labels separate."""
    with path.open(encoding="utf-8", newline="") as file:
        cells = list(csv.DictReader(file))
    props = {
        "k": "k",
        "cp": "cp",
        "rho": "ρ",
        "diffusivity": "D",
        "alpha": "α",
        "eps_th": "εth",
        "E": "E",
        "nu": "ν",
        "sigma_y": "YS",
        "sigma_uts": "UTS",
    }
    pairs = list(dict.fromkeys((r["family"], r["route"]) for r in cells))
    if len(pairs) != 12 or [
        (r["family"], r["route"], r["property"]) for r in cells
    ] != [(f, r, k) for f, r in pairs for k in props]:
        raise ValueError("Recheck priority coverage grid")
    fig = header("Temperature coverage", "References & observations")
    counts = Counter(r["status"] for r in cells)
    colors = {
        "reference": (TEAL, "#ffffff"),
        "observations_only": ("#f7d697", "#583911"),
        "held_only": ("#ffceba", "#862e12"),
        "missing": ("#e8e8e0", "#75858b"),
    }
    for (key, (fill, _)), pos, name in zip(
        colors.items(),
        (30, 265, 554, 762),
        ("Reference", "Observation only", "Held", "Missing"),
        strict=True,
    ):
        fig += [
            f'<rect x="{pos}" y="99" width="21" height="21" rx="3" fill="{fill}"/>',
            label(pos + 31, 117, f"{counts[key]} {name}", 20, weight=670),
        ]
    fig += [
        label(26, 162, "Material", 19, color=MUTED),
        label(248, 162, "Route", 19, "end", MUTED),
    ]
    for j, key in enumerate(props.values()):
        fig.append(label(297 + 67 * j, 162, key, 21, "middle", weight=730))
    for i, (family, route) in enumerate(pairs):
        y = 176 + i * 40 + (14 if route == "wrought" else 0)
        if i and route != pairs[i - 1][1]:
            fig.append(line(26, y - 9, 934, y - 9))
        fig += [
            label(
                26,
                y + 24,
                family.removeprefix("Al") if family.startswith("Al6061") else family,
                20,
                weight=680,
            ),
            label(248, y + 24, route, 18, "end", MUTED),
        ]
        for j, cell in enumerate(cells[i * 10 : i * 10 + 10]):
            status = cell["status"]
            fill, ink = colors[status]
            if status == "reference":
                if cell["continuous_fits"] != "0":
                    raise ValueError("Reference fits need their own legend")
                mark = cell["distinct_reference_temperatures"]
            elif status == "observations_only":
                mark = cell["distinct_unheld_temperatures"]
                if mark == "0":
                    labels = [
                        mark
                        for key, mark in (
                            ("unheld_room_temperature", "RT"),
                            ("unheld_unknown_temperature", "?"),
                        )
                        if int(cell[key])
                    ]
                    if not labels:
                        raise ValueError("Missing observation support label")
                    mark = "/".join(labels)
            else:
                mark = "H" if status == "held_only" else "–"
            x = 297 + 67 * j
            fig += [
                f'<rect x="{x - 31}" y="{y}" width="62" height="35" rx="4" fill="{fill}"/>',
                label(x, y + 25, mark, 20, "middle", ink, 680),
            ]
    fig += [
        label(
            26,
            705,
            "Cells count distinct test temperatures. References take priority.",
            20,
            weight=660,
        ),
        label(
            26,
            739,
            "RT  Room label    ·    ?  Unknown temperature    ·    H  Held only    ·    –  No match",
            20,
            color=MUTED,
        ),
    ]
    return plate(
        "Evidence for 120 material, route and property combinations",
        "Reference points take precedence over unheld observations. Held observations are excluded from the setpoint count. "
        "No preliminary profiles or route-unspecified fits are included. See materials/priority_coverage.csv for the full table.",
        fig,
        765,
    )


def expansion():
    """Free extension of a 100 mm length from interval means, at study endpoints."""
    fig = header("GRCop  /  Free expansion", "100 mm at 20 °C")
    fig += [
        label(28, 118, "Length change (mm)", 22, weight=670),
        marker(479, 110, TEAL, "GRCop-42"),
        label(498, 118, "GRCop-42", 22),
        marker(716, 110, RUST, "GRCop-84", True),
        label(735, 118, "GRCop-84", 22),
    ]

    def x(c):
        return 82 + (c - 100) * 0.944

    def y(mm):
        return 447 - mm * 182

    for v in (0, 0.4, 0.8, 1.2, 1.6):
        fig += [
            line(81, y(v), 804, y(v)),
            label(67, y(v) + 7, f"{v:.1f}", 20, "end", MUTED),
        ]
    for c in (100, 250, 400, 550, 700, 850):
        fig += [
            line(x(c), 447, x(c), 455, INK, 2),
            label(x(c), 480, c, 20, "middle", MUTED),
        ]
    fig.append(label(440, 516, "Endpoint temperature (°C)", 22, "middle", weight=680))
    rows = []
    for grade, color, n in [(42, TEAL, 1), (84, RUST, 1)]:
        metal = osl.get(f"obs:sx-{grade}-1")
        # Interpolate the coefficient first. A straight line between computed
        # length changes would imply a different model between source points.
        grid = range(100, 851, 5)
        series = metal.sweep("alpha_mean", [c + 273.15 for c in grid], source="sx-chen")
        path = []
        dots = []
        strains = metal.eps_th([c + 273.15 for c in grid], source="sx-chen")
        for c, r, strain in zip(grid, series, strains, strict=True):
            if (
                r.units != "1/K"
                or r.reference_K != 293.15
                or r.proxy
                or r.origin != "observation"
            ):
                raise ValueError("Recheck mean expansion convention")
            extension = 100 * (r.value * (r.temperature_K - r.reference_K))
            if not math.isclose(100 * strain, extension, rel_tol=1e-14):
                raise ValueError("Reported mean expansion and derived strain disagree")
            if not 0 < extension < 1.65:
                raise ValueError("Review extension scale")
            path.append(f"{x(c):.2f},{y(extension):.2f}")
            if r.method == "point":
                if len(r.row_ids) != n:
                    raise ValueError("Unexpected specimen group")
                rows.append(
                    {
                        "profile": metal.id,
                        "T_C": c,
                        "T_K": r.temperature_K,
                        "reference_K": r.reference_K,
                        "alpha_mean_per_K": r.value,
                        "initial_mm": 100,
                        "extension_mm": extension,
                        "source": r.source.url,
                        "row_ids": "|".join(r.row_ids),
                        "version": osl.__version__,
                    }
                )
                if c % 150 == 100:
                    dots.append(
                        marker(
                            x(c),
                            y(extension),
                            color,
                            f"{metal.name} · {c} °C · {extension:.4f} mm",
                            grade == 84,
                        )
                    )
        offset = -10 if grade == 42 else 23
        fig += [
            f'<polyline points="{" ".join(path)}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round"/>',
            *dots,
            line(798, y(extension), 822, y(extension) + offset, color, 2.5),
            label(
                829,
                y(extension) + offset + 7,
                f"{extension:.3f}",
                22,
                color=color,
                weight=720,
            ),
        ]
    return plate(
        "Free thermal expansion of two LPBF copper alloys",
        "Change in a hypothetical unrestrained 100 mm gauge length relative to 20 °C. Computed from block 1 of each grade and its reported mean coefficients, with linear interpolation of each coefficient between endpoints. "
        "Adapted from Chen et al., Appendix A, doi:10.1016/j.mtcomm.2023.106665, CC BY 4.0.",
        fig,
        541,
    ), table(rows)


def copper_diffusivity(rows):
    """Five independent build groups, without reconstructed hidden markers."""
    fig = header("Thermal diffusivity", "GRCop  /  LPBF + HIP")
    fig += [
        label(32, 122, "mm²/s", 22, weight=720),
        marker(279, 115, TEAL, "GRCop-42 build group"),
        marker(301, 115, RUST, "GRCop-84 build group", True),
        label(322, 122, "Digitized build groups", 21, color=MUTED),
        line(679, 115, 720, 115, INK, 4),
        label(736, 122, "One build", 21, color=MUTED),
    ]

    def x(c):
        return 79 + (c - 25) * 0.975

    def y(value):
        return 470 - (value - 65) * 8.35

    for v in (70, 80, 90, 100):
        fig += [line(76, y(v), 752, y(v)), label(58, y(v) + 7, v, 20, "end", MUTED)]
    fig.append(line(76, 470, 752, 470, INK, 2))
    grid = sorted({r["T_C"] for r in rows})
    if grid != [25, 100, 200, 300, 400, 500, 600, 700]:
        raise ValueError("Recheck GRCop flash test temperatures")
    for c in grid:
        fig += [
            line(x(c), 470, x(c), 478, INK, 2),
            label(x(c), 501, c, 19, "middle", MUTED),
        ]
    fig += [label(409, 536, "Test temperature (°C)", 22, "middle", weight=680)]
    for grade, color, count in ((42, TEAL, 3), (84, RUST, 2)):
        profile = f"obs:tm-lpbf-{grade}-"
        paths = {}
        symbols = []
        for c in grid:
            block = [
                r for r in rows if r["profile"].startswith(profile) and r["T_C"] == c
            ]
            if len(block) != count or any(
                r["basis"] != "digitized" or r["chart_allowance_mm2_s"] != 0.4
                for r in block
            ):
                raise ValueError(
                    "Recheck selected GRCop build groups and reading allowance"
                )
            for r in block:
                reading = float(r["input_mm2_s"])
                paths.setdefault(r["profile"], []).append(
                    f"{x(c):.2f},{y(reading):.2f}"
                )
                if not 65 < reading < 104:
                    raise ValueError("GRCop reading outside chart")
                name = r["condition_id"].removeprefix("tm-lpbf-")
                symbols.append(
                    marker(
                        x(c),
                        y(reading),
                        color,
                        f"GRCop-{name} · {c} °C · {reading:.1f} mm²/s",
                        grade == 84,
                        compact=grade == 42,
                    )
                )
        mid = y(max(float(r["input_mm2_s"]) for r in block))
        for points in paths.values():
            fig.append(
                f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="1.9" stroke-linejoin="round"/>'
            )
        fig += [
            *symbols,
            line(x(700) + 11, mid, 773, mid, color, 3.5),
            label(786, mid - 1, f"GRCop-{grade}", 23, color=color, weight=730),
            label(786, mid + 24, f"{count} groups", 18, color=MUTED),
        ]
    return plate(
        "Thermal diffusivity of five LPBF copper build groups after HIP",
        "Circles show GRCop-42 blocks 6, 7 and 8. Squares show GRCop-84 blocks 1 and 2. Each line follows a single block from 25 to 700 °C. "
        "Marker reading allowance ±0.4 mm²/s. Adapted from Chen et al., Fig. 3, doi:10.1016/j.mtcomm.2023.106665, CC BY 4.0.",
        fig,
        561,
    )


def steel_diffusivity(rows):
    """Stack the table entries vertically so near-coincident readings remain visible."""
    fig = header("Three readings per temperature", "316L  /  LENS")
    fig += [
        label(32, 122, "Test", 21, weight=720),
        marker(210, 114, TEAL, "Individual reading"),
        label(228, 122, "Table entry", 21, color=MUTED),
        line(459, 101, 459, 127, RUST, 5),
        label(478, 122, "Setpoint mean", 21, color=MUTED),
        label(921, 122, "Mean", 21, "end", weight=720),
    ]

    def x(d):
        return 160 + (d - 4.8) * 1750

    grid = sorted({row["T_C"] for row in rows})
    if grid != [40.2, 60.2, 80.2] or len(rows) != 9:
        raise ValueError("Review 316L source coordinates")
    for i, c in enumerate(grid):
        y = 194 + 105 * i
        fig += [
            f'<rect x="22" y="{y - 46}" width="916" height="92" rx="8" fill="#{("e8ede6" if i % 2 == 0 else "f0ebde")}"/>',
            label(34, y + 8, f"{c:.1f} °C", 22, weight=680),
        ]
    for d in (4.80, 4.85, 4.90, 4.95, 5.00, 5.05, 5.10, 5.15):
        fig += [
            line(x(d), 149, x(d), 450),
            label(x(d), 480, f"{d:.2f}", 19, "middle", MUTED),
        ]
    for i, c in enumerate(grid):
        y = 194 + 105 * i
        block = [r for r in rows if r["T_C"] == c]
        if [r["table_row"] for r in block] != list(range(3 * i + 1, 3 * i + 4)):
            raise ValueError("Check the individual 316L entries")
        (avg,) = {r["profile_value_mm2_s"] for r in block}
        fig += [
            line(x(avg), y - 35, x(avg), y + 35, RUST, 5),
            label(921, y + 8, f"{avg:.3f}", 24, "end", RUST, 720),
        ]
        for offset, r in zip((-22, 0, 22), block, strict=True):
            d = float(r["input_mm2_s"])
            if r["basis"] != "measured" or not 4.8 < d < 5.15:
                raise ValueError("Check the 316L flash readings")
            fig.append(
                marker(
                    x(d),
                    y + offset,
                    TEAL,
                    f"Table 3, row {r['table_row']} · {d:.3f} mm²/s",
                )
            )
    fig.append(label(466, 520, "Thermal diffusivity (mm²/s)", 22, "middle", weight=680))
    return plate(
        "Laser flash measurements of LENS 316L at three temperatures",
        "Each strip contains the three Table 3 readings in printed order and their arithmetic mean. Vertical offsets distinguish entries with similar values. "
        "Adapted from Adamczyk et al., Table 3, doi:10.1016/j.measurement.2022.111955, CC BY 4.0.",
        fig,
        546,
    )


def _thermal_path(rows, source, x, y, color):
    pts = " ".join(
        f"{x(float(v['T_K'])):.2f},{y(float(v['k_W_mK'])):.2f}"
        for v in rows
        if v["source"] == source
    )
    return f'<polyline fill="none" stroke="{color}" stroke-linejoin="round" stroke-width="4.5" points="{pts}"/>'


def printed_cold(rows):
    title = "CuCrZr after the build"
    desc = (
        "Thermal conductivity at four temperatures and tensile strength at 77 K "
        "for four heat treatments of laser powder bed fused CuCr1Zr. "
        "The highest 77 K conductivity follows solution treatment and aging. "
        "Direct aging gives the highest yield strength in this study."
    )
    g = header(title, "LPBF   /   20–90 K")
    g.extend(
        [
            label(35, 122, "Conductivity", 24, weight=740),
            label(435, 122, "W/(m·K)", 19, "end", MUTED),
            label(498, 122, "Strength at 77 K", 24, weight=740),
            label(918, 122, "MPa", 19, "end", MUTED),
            line(466, 100, 466, 501),
        ]
    )

    def x(t):
        return 84 + (t - 20) * 4.85

    def y(k):
        return 451 - k * 0.57

    def stress(v):
        return 514 + v * 0.61

    for k in range(0, 501, 100):
        g.extend(
            [line(84, y(k), x(90), y(k)), label(68, y(k) + 6, k, 17, "end", MUTED)]
        )
    for t in (20, 40, 77, 90):
        if t == 77:
            g.append(
                f'<path d="M{x(t)} 148V451" stroke="{MUTED}" stroke-width="1.7" stroke-dasharray="5 5"/>'
            )
        g.extend(
            [
                line(x(t), 451, x(t), 458, MUTED),
                label(x(t), 482, f"{t} K", 17, "middle", INK if t == 77 else MUTED),
            ]
        )
    g.extend(
        [
            marker(509, 153, INK, "Mean yield strength", compact=True),
            label(525, 159, "Yield", 17, color=MUTED),
            marker(601, 153, INK, "Mean ultimate strength", square=True),
            label(617, 159, "Ultimate", 17, color=MUTED),
            label(919, 159, "3 tests per group", 17, "end", MUTED),
        ]
    )
    for i, (code, name, color) in enumerate(
        (
            ("SA+A", "Solution treated + aged", TEAL),
            ("SA", "Solution annealed", "#695098"),
            ("DA", "Direct aged", RUST),
            ("AB", "As built", INK),
        )
    ):
        group = [r for r in rows if r["treatment"] == code]
        values = [(r["T_K"], float(r["value"])) for r in group if r["property"] == "k"]
        strengths = {
            r["property"]: float(r["value"]) for r in group if r["property"] != "k"
        }
        points = " ".join(f"{x(t):.2f},{y(k):.2f}" for t, k in values)
        dash = ' stroke-dasharray="8 6"' if i % 2 else ""
        g.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" stroke-linejoin="round" stroke-width="3.5"{dash}/>'
        )
        for t, k in values:
            g.append(
                f'<circle cx="{x(t):.2f}" cy="{y(k):.2f}" r="3.2" fill="{PAPER}" stroke="{color}" stroke-width="2.25"><title>{escape(name)}, {t} K, {k:g} W/(m·K)</title></circle>'
            )
        baseline = 229 + 79 * i
        g.extend(
            [
                f'<path d="M500 {baseline - 35}h28" stroke="{color}" stroke-width="4"{dash}/>',
                label(540, baseline - 29, name, 19, color=color, weight=740),
                line(stress(0), baseline, stress(strengths["sigma_y"]) - 56, baseline),
                line(
                    stress(strengths["sigma_uts"]) + 56, baseline, stress(600), baseline
                )
                if strengths["sigma_uts"] < 500
                else "",
                line(
                    stress(strengths["sigma_y"]),
                    baseline,
                    stress(strengths["sigma_uts"]),
                    baseline,
                    color,
                    3,
                ),
            ]
        )
        for ultimate, key in enumerate(("sigma_y", "sigma_uts")):
            v = strengths[key]
            kind = "ultimate" if ultimate else "yield"
            g.extend(
                [
                    marker(
                        stress(v),
                        baseline,
                        color,
                        f"{name}, 77 K, {kind} {v:g} MPa",
                        square=bool(ultimate),
                    ),
                    label(
                        stress(v) + (14 if ultimate else -14),
                        baseline + 6,
                        f"{v:g}",
                        18,
                        "start" if ultimate else "end",
                        color,
                        700,
                    ),
                ]
            )
    g.extend(
        [
            line(32, 513, 928, 513),
            label(
                36,
                545,
                "Kim et al. (2024)   ·   CuCr1Zr powder   ·   Separate thermal blocks and tensile bars",
                18,
                color=MUTED,
            ),
            label(
                36,
                573,
                "Lines connect the reported temperatures. The CSV includes the reported tensile errors.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(title, desc, g, 598)


def copper_cold(rows):
    """Use separate paths for all conditions. Temperature is logarithmic."""
    purple = "#70508e"
    title = "CuCrZr at low temperatures"
    desc = (
        "Three CuCrZr sheet conditions have different conductivity at 77 K. "
        "Independent plate readings are shown only at their digitized temperatures."
    )
    sheet = (
        ("vonka-h", "Hardened", TEAL),
        ("vonka-x", "As received", INK),
        ("vonka-a", "Annealed", RUST),
    )
    g = header(title, "THERMAL CONDUCTIVITY")
    g.extend(
        [
            label(36, 119, "W/(m·K)", 19, weight=700),
            label(714, 119, "Temperature in K  /  log scale", 18, "end", MUTED),
            '<rect x="740" y="102" width="192" height="360" rx="12" fill="#e9e9db"/>',
            label(836, 137, "Sheet at 77 K", 21, "middle", weight=740),
        ]
    )

    def x(t):
        return 76 + 630 * math.log(t / 4) / math.log(300 / 4)

    def y(k):
        return 423 - 266 * k / 320

    for k in range(0, 321, 80):
        g.extend((line(76, y(k), 706, y(k)), label(62, y(k) + 6, k, 17, "end", MUTED)))
    for t in (5, 10, 20, 40, 77, 150, 300):
        if t == 77:
            g.append(
                f'<path d="M{x(t):.2f} 148V423" stroke="{MUTED}" stroke-width="2" stroke-dasharray="4 6"/>'
            )
        else:
            g.append(line(x(t), 423, x(t), 430, MUTED))
        g.append(
            label(
                x(t),
                451,
                t,
                18,
                "middle",
                INK if t == 77 else MUTED,
                750 if t == 77 else 550,
            )
        )
    for i, (source, condition, color) in enumerate(sheet):
        v = next(r for r in rows if r["source"] == source and r["T_K"] == "77")
        k = float(v["k_W_mK"])
        g.extend(
            [
                _thermal_path(rows, source, x, y, color),
                marker(
                    x(77),
                    y(k),
                    color,
                    f"{condition} at 77 K, approximately {k:g} W/(m·K)",
                    i == 1,
                ),
                line(758, 158 + 95 * i, 914, 158 + 95 * i),
                label(836, 187 + 95 * i, condition, 18, "middle", color),
                label(836, 228 + 95 * i, f"≈ {k:g}", 34, "middle", color, 750),
            ]
        )
    for v in rows:
        if v["source"] == "lt-umezawa":
            t, k = float(v["T_K"]), float(v["k_W_mK"])
            g.append(
                f'<circle cx="{x(t):.2f}" cy="{y(k):.2f}" r="3.4" fill="{purple}"><title>20% cold rolled, ≈{t:g} K, ≈{k:g} W/(m·K)</title></circle>'
            )
    g.extend(
        [
            line(30, 482, 930, 482),
            f'<circle cx="46" cy="514" r="6" fill="{purple}"/>',
            label(65, 521, "Plate, 20% cold rolled", 19, color=purple, weight=700),
            label(309, 521, "Markers span about 4.47–55.2 K.", 19),
            label(
                36,
                558,
                "Lines are estimates from three sheet traces. All four conditions are conventional.",
                19,
                color=MUTED,
            ),
        ]
    )
    return plate(title, desc, g, 585)


def nickel_cold(rows):
    title = "Inconel 718 conductivity"
    desc = (
        "NIST equation from 6 to 275 K and NBS age-hardened tabulation from 7 to 280 K. "
        "The signed percentage difference is evaluated at the overlapping NBS temperatures."
    )
    nist = "nist-cryo-src:inconel-718"
    ns = {int(r["T_K"]): float(r["k_W_mK"]) for r in rows if r["source"] == nist}
    hs = {int(r["T_K"]): float(r["k_W_mK"]) for r in rows if r["source"] == "lt-hust"}
    g = header(title, "TWO SOURCES")

    def x(t):
        return 98 + 804 * t / 280

    def y(k):
        return 364 - 19 * k

    def delta(p):
        return 479 - 2.45 * p

    g.extend(
        (
            label(35, 117, "W/(m·K)", 18, weight=720),
            line(268, 110, 302, 110, TEAL, 4),
            label(315, 117, "NIST fit  ·  6–275 K", 18, color=TEAL),
            marker(564, 110, RUST, "Hust et al., Table 8", compact=True),
            label(580, 117, "Age hardened  ·  7–280 K", 18, color=RUST),
        )
    )
    for k in (0, 3, 6, 9, 12):
        g.extend([line(98, y(k), 902, y(k)), label(84, y(k) + 6, k, 17, "end", MUTED)])
    for t in (0, 50, 100, 150, 200, 250, 280):
        g.extend(
            (
                line(x(t), 364, x(t), 371, MUTED),
                label(x(t), 392, t, 17, "middle", MUTED),
            )
        )
    g.append(_thermal_path(rows, nist, x, y, TEAL))
    for t, k in hs.items():
        g.append(marker(x(t), y(k), RUST, f"{t} K, {k:g} W/(m·K)", compact=True))
    g.extend(
        [
            label(
                36, 430, "Age-hardened table relative to the NIST fit", 20, weight=720
            ),
            label(908, 430, "Temperature in K", 18, "end", MUTED),
        ]
    )
    for value in (10, 0, -20, -40):
        g.extend(
            (
                line(98, delta(value), 902, delta(value), MUTED if not value else RULE),
                label(84, delta(value) + 6, f"{value}%", 16, "end", MUTED),
            )
        )
    for t in sorted(hs.keys() & ns.keys()):
        d = 100 * (hs[t] / ns[t] - 1)
        g.extend(
            [
                line(x(t), delta(0), x(t), delta(d), RUST, 2),
                f'<circle cx="{x(t):.2f}" cy="{delta(d):.2f}" r="3.3" fill="{RUST}"><title>{t} K, {d:+.2f}%</title></circle>',
            ]
        )
    for t in (0, 50, 100, 150, 200, 250, 280):
        g.append(label(x(t), 603, t, 17, "middle", MUTED))
    g.extend(
        [
            line(32, 625, 928, 625),
            label(
                36,
                660,
                "The difference compares two sources. It does not measure experimental uncertainty.",
                19,
                color=MUTED,
            ),
        ]
    )
    return plate(title, desc, g, 686)


def tensile_cold(rows):
    title = "Cold tensile tests"
    desc = (
        "Proof or yield strength and ultimate tensile strength for eight groups, each at its own temperature. "
        "Source definitions and treatments differ. No interpolation."
    )
    g = header(title, "STRENGTH   /   MPa")
    groups = {}
    for r in rows:
        key = r["condition_id"], r["T_K"]
        prop = r["property"]
        val = float(r["profile_MPa"])
        if groups.setdefault(key, {}).setdefault(prop, val) != val:
            raise ValueError("Unexpected tensile group")
    titles = {
        "lt-cucrzr-cr20": "20% cold rolled",
        "lt-cucrzr-21017": "Formed conductor",
        "lt-in718-forged-transverse": "Forged · transverse",
        "lt-in718-hot-forged": "Hot forged · Ono",
        "lt-in718-ams5663-20k": "AMS 5663 · Ono",
        "lt-in718-lp-ded": "Laser powder DED",
    }

    def x(v):
        return 355 + 368 * v / 2000

    g.extend(
        [
            label(36, 118, "Condition", 18, weight=700),
            label(305, 118, "K", 18, "end", weight=700),
            marker(770, 111, TEAL, "Yield or proof stress", compact=True),
            label(832, 118, "Yield", 18, "end", TEAL, 730),
            marker(868, 111, RUST, "Ultimate tensile strength", True, compact=True),
            label(922, 118, "UTS", 18, "end", RUST, 730),
        ]
    )
    for v in (0, 500, 1000, 1500, 2000):
        g.extend(
            (
                label(x(v), 118, v, 15, "middle", MUTED),
                line(x(v), 156, x(v), 313),
                line(x(v), 355, x(v), 604),
            )
        )
    for name, y0 in (("CuCrZr", 136), ("Inconel 718", 327)):
        g.extend(
            (
                f'<rect x="26" y="{y0}" width="908" height="37" rx="6" fill="#e1e9e0"/>',
                label(40, y0 + 26, name, 20, weight=760),
            )
        )
    for i, ((cid, t), pair) in enumerate(groups.items()):
        y = 197 + i * 48 + (48 if i >= 3 else 0)
        approx = "≈ " if cid in ("lt-cucrzr-cr20", "lt-in718-lp-ded") else ""
        g.extend(
            [
                label(36, y + 7, titles[cid], 19),
                label(305, y + 7, t, 19, "end"),
                line(32, y + 24, 928, y + 24),
            ]
        )
        for p, color, right in (("sigma_y", TEAL, 832), ("sigma_uts", RUST, 922)):
            v = pair[p]
            g.extend(
                [
                    marker(
                        x(v),
                        y
                        + (
                            (-5 if p == "sigma_y" else 5)
                            if pair["sigma_uts"] - pair["sigma_y"] < 75
                            else 0
                        ),
                        color,
                        f"{t} K · {v:g} MPa",
                        p == "sigma_uts",
                        compact=True,
                    ),
                    label(right, y + 7, f"{approx}{v:g}", 19, "end", color, 700),
                ]
            )
    g.extend(
        [
            label(
                36,
                649,
                "≈  Chart reading. Only the transverse forging uses means calculated from individual tests.",
                18,
                color=MUTED,
            ),
            label(
                36,
                679,
                "The plate and forgings use 0.2% proof stress. The 20 K values are reported averages.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(title, desc, g, 705)


def printed_nickel(rows):
    title = "Inconel 718 in the cold"
    desc = (
        "Thermal properties of solution-treated and aged laser powder bed fused Inconel 718. "
        "OpenSolids digitization of Weiss, Bagrets and Schulz, IOP Conf. Ser. Mater. Sci. Eng. "
        "1302 (2024) 012005, Figs. 7b, 10a and 9a, doi:10.1088/1757-899X/1302/1/012005, "
        "CC BY 4.0. Lines join chart readings within a single condition. The strain zero is at 290 K."
    )

    def x(t):
        return 96 + t * 2

    g = header(title, "LPBF   /   Solution treated + aged")
    g.extend(
        [
            label(32, 116, "One build  ·  Three tests", 21, weight=740),
            label(924, 116, "At 77 K", 21, "end", MUTED, 740),
            line(723, 139, 723, 616),
        ]
    )
    metal = osl.get("obs:in718-lpbf-aged-weiss")
    for i, (key, name, color, lo, hi, ticks, unit) in enumerate(
        (
            ("k", "Thermal conductivity", TEAL, 0, 9, (0, 4, 8), "W/(m·K)"),
            ("cp", "Specific heat", RUST, 0, 450, (0, 200, 400), "J/(kg·K)"),
            (
                "eps_th",
                "Free strain from 290 K",
                "#674893",
                -2400,
                300,
                (-2400, -1200, 0),
                "µm/m",
            ),
        )
    ):
        base = 272 + 171 * i
        group = [r for r in rows if r["property"] == key]
        series = [(float(r["T_K"]), float(r["value"])) for r in group]
        sample = metal.estimate(key, 77, units=group[0]["unit"], source="lt-weiss")
        if (
            sample.proxy
            or not lo <= sample.value <= hi
            or any(not (lo <= v <= hi and 0 < t <= 300) for t, v in series)
        ):
            raise ValueError("Printed 718 data outside plot")

        def y(v, base=base, lo=lo, hi=hi):
            return base - 105 * (v - lo) / (hi - lo)

        g.append(label(96, base - 121, name, 20, color=color, weight=700))
        for t in range(0, 301, 50):
            g.append(line(x(t), base - 105, x(t), base, "#d9dfd6", 1))
        for v in ticks:
            g.extend(
                [
                    line(x(0), y(v), x(300), y(v)),
                    label(80, y(v) + 6, str(v).replace("-", "−"), 17, "end", MUTED),
                ]
            )
        g.append(
            f'<path d="M{x(77)} {base - 111}v116" stroke="{INK}" stroke-width="1.75" stroke-dasharray="4 5"/>'
        )
        points = " ".join(f"{x(t):.2f},{y(v):.2f}" for t, v in series)
        g.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" stroke-linejoin="round" stroke-width="3"/>'
        )
        for t, v in series:
            g.append(
                f'<circle cx="{x(t):.2f}" cy="{y(v):.2f}" r="3.35" fill="{color}"><title>{t:g} K · {v:g} {unit}</title></circle>'
            )
        value = (
            f"{sample.value:.3g}"
            if key != "eps_th"
            else f"{sample.value:,.0f}".replace("-", "−")
        )
        g.extend(
            [
                marker(x(77), y(sample.value), color, f"At 77 K · {value} {unit}"),
                label(924, base - 65, "≈ " + value, 32, "end", color, 750),
                label(924, base - 39, unit, 19, "end", INK, 670),
                label(
                    924,
                    base - 12,
                    "Chart reading" if i == 2 else "Interpolated",
                    17,
                    "end",
                    MUTED,
                ),
            ]
        )
    for t in range(0, 301, 50):
        g.append(label(x(t), 646, t, 18, "middle", MUTED))
    g.extend(
        [
            label(396, 676, "Temperature (K)", 19, "middle", INK, 670),
            line(30, 694, 930, 694),
            label(
                30,
                722,
                "OpenSolids  ·  Digitized from Weiss, Bagrets & Schulz (2024)  ·  CC BY 4.0",
                18,
                color=MUTED,
            ),
            label(
                30,
                749,
                "In-plane conductivity and strain. The heat-capacity test has no assigned direction.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(title, desc, g, 774)


def _trace_row(m, r, t):
    (e,) = r.evidence
    return {
        "version": osl.__version__,
        "condition_id": m.id,
        "revision": m.revision,
        "property": r.property_key,
        "temperature_C": t,
        "T_K": r.temperature_K,
        "value": format(r.value, ".10g"),
        "unit": r.units,
        "basis": e.basis,
        "statistic": e.statistic,
        "n": e.n,
        "reported_pm": e.uncertainty_SI,
        "uncertainty_kind": e.uncertainty_kind,
        "allowance": e.reading_allowance,
        "test_setting": dict(m.identity.parameters).get("strain_label", ""),
        "definition": e.yield_definition or m.identity.details,
        "source": r.source.identifier,
        "locator": r.source.locator,
        "url": r.source.url,
        "dataset_sha256": r.dataset_hash,
    }


def copper_strength():
    """Show source vertices without a curve or interpolation across them."""
    title = "GRCop · yield strength"
    body = header(title, "SLM   /   0.2% offset")
    body.append(label(37, 121, "MPa", 20, color=MUTED))
    for x, grade, color in [(546, "GRCop-42", TEAL), (737, "GRCop-84", RUST)]:
        body.extend(
            [
                marker(x, 114, color, grade, grade.endswith("84")),
                label(x + 19, 121, grade, 21, color=color, weight=680),
            ]
        )
    y = lambda v: 462 - 1.3 * v
    for v in (0, 50, 100, 150, 200):
        body.extend(
            [line(99, y(v), 917, y(v)), label(84, y(v) + 6, str(v), 18, "end", MUTED)]
        )
    rows = []
    for t in (20, 200, 400, 600, 800):
        x = 144 + (t - 20) * 0.93
        body.append(label(x, 491, str(t), 19, "middle"))
        for grade, color, offset in [(42, TEAL, -13), (84, RUST, 13)]:
            m = osl.get(f"study:gradl-iac19-{grade}-tensile")
            r = m.estimate("sigma_y", (t * 100 + 27315) / 100, units="MPa")
            rows.append(_trace_row(m, r, t))
            value = round(r.value)
            body.extend(
                [
                    marker(
                        x + offset,
                        y(value),
                        color,
                        f"GRCop-{grade}, {t} °C, approximately {value} MPa",
                        grade == 84,
                    ),
                    label(
                        x + offset * 2.12,
                        y(value) + 6,
                        str(value),
                        18,
                        "end" if grade == 42 else "start",
                        color,
                        690,
                    ).replace(
                        "<text ",
                        f'<text stroke="{PAPER}" stroke-width="4" paint-order="stroke" ',
                    ),
                ]
            )
    body.extend(
        [
            label(508, 527, "Test temperature (°C)", 20, "middle", MUTED),
            line(35, 550, 925, 550),
            label(
                35, 583, "Gradl et al. · IAC 2019 · Fig. 9", 19, color=INK, weight=700
            ),
            label(
                35,
                612,
                "Approximate chart readings. Heat treatment and HIP status are unresolved.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        title,
        "Five isolated yield readings per grade. No trend line or extrapolation.",
        body,
        640,
    ), table(rows)


def copper_lcf():
    title = "GRCop-42 · low-cycle fatigue"
    body = header(title, "LPBF   /   HIP")
    body.extend(
        [
            label(37, 120, "Mean cycles to failure", 21, weight=680),
            label(427, 120, "Strain label", 18, color=MUTED),
        ]
    )
    colors = (TEAL, RUST, "#585590")

    def shape(x, y, i, tip):
        color = colors[i]
        if i < 2:
            return marker(x, y, color, tip, i == 1)
        return f'<path d="M{x:.2f} {y - 8:.2f}l7 14h-14Z" fill="{PAPER}" stroke="{color}" stroke-width="3"><title>{escape(tip)}</title></path>'

    tags = ("0.7", "1.0", "2.0")
    for i, tag in enumerate(tags):
        x = 576 + 122 * i
        body.extend(
            [
                shape(x, 113, i, tag + "%"),
                label(x + 18, 120, tag + "%", 20, color=colors[i], weight=670),
            ]
        )
    y = lambda v: 462 - 144 * math.log10(v / 100)
    for v in (100, 200, 500, 1000, 2000, 5000, 10000):
        body.extend(
            [
                line(108, y(v), 917, y(v)),
                label(95, y(v) + 6, f"{v:,}", 18, "end", MUTED),
            ]
        )
    rows = []
    for t in (-195, 20, 200, 400, 600, 800):
        x = 160 + (t + 195) * 0.71
        body.append(label(x, 505, str(t).replace("-", "−"), 19, "middle"))
        for i, tag in enumerate(tags):
            m = osl.get("study:demeneghi24-42-lcf-" + tag.replace(".", "p"))
            r = m.estimate("fatigue_cycles", (t * 100 + 27315) / 100)
            rows.append(_trace_row(m, r, t))
            v = r.value
            u = r.evidence[0].uncertainty_SI
            a = x + 18 * (i - 1)
            color = colors[i]
            for h in (v - u, v + u):
                body.append(line(a - 5, y(h), a + 5, y(h), color, 2))
            body.extend(
                [
                    line(a, y(v - u), a, y(v + u), color, 2),
                    shape(
                        a, y(v), i, f"{t} °C, label {tag}%, {v:g} ± {u:g} cycles, n=3"
                    ),
                ]
            )
    body.extend(
        [
            label(512, 541, "Test temperature (°C)", 20, "middle", MUTED),
            line(35, 561, 925, 561),
            label(35, 593, "Demeneghi et al. · TMS 2024 · slide 17", 19, weight=700),
            label(
                35,
                623,
                "Log scale · three tests per mean · whiskers show the authors’ unspecified ± term.",
                18,
                color=MUTED,
            ),
            label(
                35,
                650,
                "Strain range versus amplitude is unresolved. Horizontal offsets separate symbols.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        title,
        "Isothermal low-cycle fatigue averages at three strain labels and six temperatures. No life model.",
        body,
        680,
    ), table(rows)


def _whisker(g, x, y, lo, hi, color):
    g.append(line(x, y(lo), x, y(hi), color, 2.4))
    for n in (lo, hi):
        g.append(line(x - 5, y(n), x + 5, y(n), color, 2.4))


def sand_cast():
    """Five distinct plate sections, no assumed interpolation in thickness."""
    rows = []
    g = header("AlSi10Mg · Sand-cast sections", "F   /   T6")
    g.extend(
        [
            label(34, 119, "Separate steps of a single casting study", 21, weight=630),
            marker(646, 111, TEAL, "As-cast · F"),
            label(665, 118, "As-cast", 20, color=TEAL),
            marker(805, 111, RUST, "T6 heat treatment", True),
            label(825, 118, "T6", 20, color=RUST),
        ]
    )
    for j, (tag, style, color) in enumerate(
        (("F", "As-cast", TEAL), ("T6", "T6", RUST))
    ):
        for i, thickness in enumerate(("2.0", "2.5", "3.0", "3.5", "4.0")):
            m = osl.get(
                "AlSi10Mg",
                source="neuser22",
                temper=tag,
                parameters={"section_mm": thickness},
            )
            for panel, (key, unit, title, lo, hi, step) in enumerate(
                (
                    ("sigma_uts", "MPa", "Ultimate strength · MPa", 100, 350, 50),
                    ("elongation", "%", "Elongation at fracture · %", 0, 10, 2),
                )
            ):
                left = 84 + panel * 465
                if not i and not j:
                    g.append(label(left, 172, title, 20, weight=680))
                    for tick in range(lo, hi + 1, step):
                        yy = 486 - 280 * (tick - lo) / (hi - lo)
                        g.append(line(left - 5, yy, left + 364, yy))
                        g.append(label(left - 15, yy + 6, tick, 17, "end", MUTED))
                    g.append(
                        label(
                            left + 179,
                            554,
                            "Section thickness · mm",
                            19,
                            "middle",
                            weight=670,
                        )
                    )
                x = left + 22 + i * 78
                if not j:
                    g.append(label(x, 518, thickness, 18, "middle", MUTED))
                x += 12 if j else -12
                r = m.nominal(key, units=unit)
                stats = m.statistics(key, None, units=unit)
                v = r["value"]
                u = stats["uncertainty"]

                def y(a, minimum=lo, maximum=hi):
                    if not minimum <= a <= maximum:
                        raise ValueError("Casting result outside figure scale")
                    return 486 - 280 * (a - minimum) / (maximum - minimum)

                if u is not None:
                    _whisker(g, x, y, v - u, v + u, color)
                text = f"{style} · {thickness} mm · {v:g}" + (
                    f" ± {u:g}" if u is not None else ""
                )
                g.append(marker(x, y(v), color, text + " " + unit, bool(j)))
                rows.append(
                    {
                        "version": osl.__version__,
                        "condition_id": m.id,
                        "temper": tag,
                        "section_mm": thickness,
                        "solidification_rate_K_per_s": dict(m.identity.parameters)[
                            "solidification_rate_K_per_s"
                        ],
                        "property": key,
                        "value": round(v, 5),
                        "units": unit,
                        "reported_spread": None if u is None else round(u, 5),
                        "spread_kind": stats["uncertainty_kind"],
                        "test_temperature": r["evidence"][0]["original_temperature"],
                        "source": r["url"],
                        "locator": r["locator"],
                        "dataset_hash": r["dataset_hash"],
                        "source_sha256": r["source_sha256"],
                        "condition_revision": r["condition_revision"],
                    }
                )
    g.extend(
        [
            line(32, 580, 927, 580),
            label(
                33,
                612,
                "Bars show the reported ± term. Its statistical meaning is unspecified.",
                20,
            ),
            label(
                33,
                645,
                "Neuser et al. (2022) · Table 5 · Test temperature unreported",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        "AlSi10Mg tensile properties across five cast sections",
        "As-cast and T6 results at five section thicknesses from two through four millimeters. "
        "At 2 mm, ultimate strengths are 223 and 286 MPa. Each symbol describes a different section and temper.",
        g,
        673,
    ), table(rows)


def aluminum_hot():
    title = "Aluminum · tensile strength"
    g = header(title, "Wrought   /   25–500 °C")
    g.append(label(37, 124, "Ultimate strength (MPa)", 21, weight=680))
    groups = (("5083-h116", TEAL, "5083-H116"), ("6061-t651", RUST, "6061-T651"))
    for j, (_, color, name) in enumerate(groups):
        x = 504 + 212 * j
        g.extend(
            [
                marker(x, 116, color, name, j == 1),
                label(x + 19, 124, name, 21, color=color, weight=700),
            ]
        )
    y = lambda z: 482 - 0.896 * z
    for value in range(0, 351, 50):
        g.extend(
            [
                label(86, y(value) + 6, value, 18, "end", MUTED),
                line(100, y(value), 925, y(value)),
            ]
        )
    rows = []
    for i, t in enumerate((25, *range(50, 501, 50))):
        x = 137 + 74.6 * i
        g.append(label(x, 517, str(t), 18, "middle"))
        for j, (code, color, name) in enumerate(groups):
            m = osl.get("obs:allen12-" + code)
            tk = (t * 100 + 27315) / 100
            r = m.estimate("sigma_uts", tk, units="MPa")
            stats = m.statistics("sigma_uts", tk, units="MPa")
            a = x + (j - 0.5) * 27
            g.append(
                marker(
                    a, y(r.value), color, f"{name} · {t} °C · {r.value:g} MPa", j == 1
                )
            )
            _whisker(g, a, y, stats["minimum"], stats["maximum"], color)
            rows.append(
                {
                    "version": osl.__version__,
                    "condition_id": m.id,
                    "revision": m.revision,
                    "property": "sigma_uts",
                    "T_K": tk,
                    "temperature_C": t,
                    "mean_MPa": format(r.value, ".9g"),
                    "min_MPa": format(stats["minimum"], ".9g"),
                    "max_MPa": format(stats["maximum"], ".9g"),
                    "sample_sd_MPa": format(stats["sample_sd"], ".9g"),
                    "n": stats["n"],
                    "observations_MPa": "|".join(
                        z.original["value"] for z in r.records()
                    ),
                    "row_ids": "|".join(z.row_id for z in r.records()),
                    "locators": "|".join(z.locator for z in r.records()),
                    "source": r.source.identifier,
                    "url": r.source.url,
                    "dataset_sha256": r.dataset_hash,
                }
            )
    g.extend(
        [
            label(
                511,
                551,
                "Temperature (°C)  ·  test settings spaced equally",
                19,
                "middle",
                MUTED,
            ),
            line(35, 573, 925, 573),
            label(
                35,
                608,
                "Allen · Virginia Tech · 2012 · Tables A-1 and A-2",
                19,
                weight=700,
            ),
            label(
                35,
                638,
                "Mean and range of four tests per symbol. Each temper describes the starting material.",
                18,
                color=MUTED,
            ),
            label(
                35,
                667,
                "Elevated tests used a 50 °C/min ramp, a 10 minute hold and a strain rate of 0.001/s.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        title,
        "Ultimate tensile strength of two wrought alloys. Independent test groups, no interpolation.",
        g,
        697,
    ), table(rows)


def pulse_enthalpy():
    title = "SRM 1155a · enthalpy"
    m = osl.get("study:pichler20-srm1155a-pulse")
    g = header(title, "Steel   /   pulse heating")
    g.extend(
        [
            label(36, 122, "Relative to 298 K  ·  kJ/kg", 21, weight=680),
            label(915, 122, "Phase interval excluded", 19, "end", MUTED),
        ]
    )
    x = lambda t: 109 + (t - 1350) * 1.04
    y = lambda v: 470 - 0.332 * (v - 500)
    left = x(1675)
    right = x(1708)
    g.append(
        f'<rect x="{left:.2f}" width="{right - left:.2f}" y="145" height="333" fill="#e7dfcb"/>'
    )
    for v in (600, 800, 1000, 1200, 1400):
        g.extend(
            [
                label(96, y(v) + 6, f"{v:,}", 18, "end", MUTED),
                line(109, y(v), x(2100), y(v)),
            ]
        )
    for t in (1350, 1500, 1900, 2100):
        g.append(label(x(t), 512, str(t), 18, "middle", MUTED))
    for t, anchor, offset in ((1675, "end", -5), (1708, "start", 5)):
        g.extend(
            [
                line(x(t), 144, x(t), 488, INK, 1.4),
                label(x(t) + offset, 512, t, 18, anchor, INK, 700),
            ]
        )
    rows = []
    for phase, start, end, color in (
        ("Solid", 1350, 1675, TEAL),
        ("Liquid", 1708, 2100, RUST),
    ):
        points = []
        for t in (start, end):
            r = m.estimate("enthalpy", t, units="kJ/kg")
            h = r.value
            u = r.relative_uncertainty
            points.append((x(t), h, u * h))
            rows.append(
                {
                    "version": osl.__version__,
                    "condition_id": m.id,
                    "revision": m.revision,
                    "property": "enthalpy",
                    "phase": phase,
                    "T_K": t,
                    "reference_K": 298,
                    "fit_kJ_kg": format(h, ".9g"),
                    "relative_expanded_uncertainty": u,
                    "uncertainty_kind": r.relative_uncertainty_kind,
                    "basis": "linear fit endpoints of displayed window",
                    "locator": r.source.locator,
                    "url": r.source.url,
                    "dataset_sha256": r.dataset_hash,
                }
            )
        edges = [(a, y(b + c)) for a, b, c in points] + [
            (a, y(b - c)) for a, b, c in reversed(points)
        ]
        polygon = " ".join(f"{i:.2f},{j:.2f}" for i, j in edges)
        g.append(f'<polygon points="{polygon}" fill="{color}" fill-opacity=".2"/>')
        g.append(
            line(
                points[0][0], y(points[0][1]), points[1][0], y(points[1][1]), color, 3.7
            )
        )
    g.extend(
        [
            label(130, 285, "Solid  ·  ±2.5%", 20, color=TEAL, weight=700),
            label(707, 347, "Liquid  ·  ±2.9%", 20, color=RUST, weight=700),
            label(498, 550, "Temperature (K)", 19, "middle", MUTED),
            line(35, 570, 925, 570),
            label(
                35,
                604,
                "Pichler et al. · Tables 2–4 · 1,350–2,100 K detail",
                19,
                weight=700,
            ),
            label(
                35,
                635,
                "Bands show expanded method uncertainty (k = 2). Each line is a separate published fit.",
                18,
                color=MUTED,
            ),
            label(
                35,
                664,
                "Fusion spans 1,675–1,708 K. The reported latent heat for the interval is 290 kJ/kg.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        title,
        "Pulse-heating equations and their method uncertainties, with a visible blank interval through fusion.",
        g,
        696,
    ), table(rows)


def printed_steel_tension():
    title = "316L · tension in the cold"
    body = header(title, "LPBF   /   4.2–298 K")
    body.extend(
        [
            marker(47, 118, TEAL, "As-built"),
            label(65, 125, "As-built", 21, color=TEAL, weight=700),
            marker(257, 118, RUST, "Stress relieved", True),
            label(
                275,
                125,
                "Stress relieved  ·  400 °C for 1 h",
                21,
                color=RUST,
                weight=700,
            ),
            label(918, 124, "Reported ±", 18, "end", MUTED),
        ]
    )
    rows = []
    xs = (212, 493, 780)
    for xx, (key, text, unit, minimum, maximum) in zip(
        xs,
        (
            ("sigma_y", "Yield (MPa)", "MPa", 400, 900),
            ("sigma_uts", "Ultimate (MPa)", "MPa", 400, 1400),
            ("elongation", "Elongation (%)", "%", 0, 70),
        ),
        strict=True,
    ):
        body.append(label(xx, 178, text, 20, "middle", INK, 700))
        for v in (minimum, maximum):
            body.append(
                label(
                    xx + (0.5 if v == maximum else -0.5) * 211,
                    212,
                    v,
                    16,
                    "middle",
                    MUTED,
                )
            )

        def pos(v, left=xx, low=minimum, high=maximum):
            return left + 211 * ((v - low) / (high - low) - 0.5)

        for j, t in enumerate((4.2, 77, 298)):
            y = 270 + 115 * j
            if xx == xs[0]:
                body.append(label(79, y + 7, f"{t:g} K", 18, "end", INK, 700))
            for i, (code, color) in enumerate((("ab", TEAL), ("sr", RUST))):
                m = osl.get("study:bidulsky20-316l-" + code)
                r = m.estimate(key, t, units=unit)
                err = r.evidence[0].uncertainty_SI * (100 if unit == "%" else 1e-6)
                a = y + 21 * (2 * i - 1)
                lo, hi = pos(r.value - err), pos(r.value + err)
                body.append(line(pos(minimum), a, pos(maximum), a))
                body.append(
                    marker(
                        pos(r.value),
                        a,
                        color,
                        f"{m.identity.treatment} · {t:g} K · {r.value:g} ± {err:g} {unit}",
                        i == 1,
                    )
                )
                body.append(line(lo, a, hi, a, color, 2.5))
                for x in (lo, hi):
                    body.append(line(x, a - 5, x, a + 5, color, 2.5))
                left = r.value > (minimum + maximum) / 2
                body.append(
                    label(
                        lo - 14 if left else hi + 14,
                        a + 6,
                        f"{r.value:g}",
                        18,
                        "end" if left else "start",
                        color,
                        700,
                    )
                )
                rows.append(
                    {
                        "version": osl.__version__,
                        "condition_id": m.id,
                        "revision": m.revision,
                        "property": key,
                        "T_K": t,
                        "value": format(r.value, ".9g"),
                        "reported_pm": format(err, ".9g"),
                        "units": unit,
                        "uncertainty_kind": r.evidence[0].uncertainty_kind,
                        "source": r.source.identifier,
                        "locator": r.source.locator,
                        "url": r.source.url,
                        "dataset_sha256": r.dataset_hash,
                    }
                )
    body.extend(
        [
            line(35, 568, 925, 568),
            label(
                35,
                603,
                "Bidulský et al. · 2020 · Table 3  /  CC BY 4.0",
                19,
                weight=700,
            ),
            label(
                35,
                634,
                "At least three tests per condition. The paper leaves the yield offset and ± term unspecified.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        title,
        "Three independent tensile setpoints. Paired rows compare as-built and stress-relieved 316L.",
        body,
        666,
    ), table(rows)


def copper_creep():
    """Plot a constant-load rate and its fitted segment on log-log axes."""
    title = "CuCrZr · creep under constant load"
    body = header(title, "NASA   /   vacuum")
    rows = []
    for i, (tag, color, name) in enumerate(
        (("ar", TEAL, "Hard-drawn rod"), ("935", RUST, "After simulated braze"))
    ):
        x = 46 + i * 249
        body.extend(
            (
                marker(x, 117, color, name, bool(i)),
                label(x + 18, 124, name, 20, color=color, weight=670),
            )
        )
    body.append(label(923, 124, "Rate in s⁻¹", 20, "end", MUTED))

    def y(r):
        return 485 - (math.log10(r) + 8) * 90

    for offset, c, span, ticks in (
        (101, 500, (53, 230), (60, 80, 120, 160, 210)),
        (555, 650, (24, 35), (25, 27, 30, 32, 34)),
    ):

        def x(s, _start=offset, _lo=span[0], _hi=span[1]):
            return _start + 355 * math.log(s / _lo) / math.log(_hi / _lo)

        body.append(label(offset + 177, 172, f"{c} °C", 23, "middle", INK, 740))
        for k, exp in enumerate(("⁻⁸", "⁻⁷", "⁻⁶", "⁻⁵")):
            level = 485 - 90 * k
            body.extend(
                (
                    line(offset, level, offset + 355, level),
                    label(offset - 12, level + 6, "10" + exp, 18, "end", MUTED),
                )
            )
        for s in ticks:
            body.extend(
                (
                    line(x(s), 205, x(s), 485, width=0.8),
                    label(x(s), 514, s, 18, "middle", MUTED),
                )
            )
        for tag, color in (("ar", TEAL), ("935", RUST)):
            m = osl.get("obs:degroh07-cucrzr-" + tag)
            fit = m.creep_rate_fit(c + 273.15)
            lo, hi = fit.stress_range_Pa
            body.append(
                line(
                    x(lo / 1e6), y(fit.rate(lo)), x(hi / 1e6), y(fit.rate(hi)), color, 3
                )
            )
            cases = {
                test.initial_stress_Pa: test
                for test in m.creep_tests(fit.temperature_K)
            }
            for r in fit.records():
                stress = float(r.loading["stress_MPa"])
                case = cases[stress * 1e6]
                life = next(
                    a for a in case.records() if a.property == "creep_rupture_time"
                )
                body.append(
                    marker(
                        x(stress),
                        y(r.value_SI),
                        color,
                        f"{m.name}, {c} °C, {stress:g} MPa, {r.value_SI:.3g} per second",
                        tag == "935",
                    )
                )
                rows.append(
                    {
                        "version": osl.__version__,
                        "condition_id": m.id,
                        "revision": m.revision,
                        "T_K": fit.temperature_K,
                        "case_id": case.case_id,
                        "initial_stress_Pa": case.initial_stress_Pa,
                        "observed_rate_per_s": r.value_SI,
                        "observed_life_s": case.rupture_s,
                        "rate_row_id": r.row_id,
                        "life_row_id": life.row_id,
                        "observation_revision": case.revision,
                        "fitted_rate_per_s": format(fit.rate(stress * 1e6), ".12g"),
                        "coefficient_per_s_MPa_to_minus_n": fit.A_per_s_MPa_to_minus_n,
                        "exponent": fit.exponent,
                        "fit_min_Pa": lo,
                        "fit_max_Pa": hi,
                        "fit_sha256": fit.snapshot()["sha256"],
                        "url": fit.source,
                        "locator": r.locator,
                        "fit_locator": fit.locator,
                    }
                )
    body.extend(
        (
            label(
                497,
                553,
                "Initial engineering stress (MPa) · logarithmic axes",
                20,
                "middle",
                INK,
            ),
            line(35, 573, 925, 573),
            label(
                35,
                604,
                "Symbols show tests. Each line spans one published fit within the tested range.",
                19,
            ),
            label(
                35,
                635,
                "de Groh et al. · NASA/TM–2007-214663 · Tables 10–11",
                18,
                color=MUTED,
            ),
        )
    )
    return plate(
        title,
        "Eighteen tests. The stress ranges for the two conditions do not overlap at 500 °C. Both run from 25 to 34 MPa at 650 °C.",
        body,
        660,
    ), table(rows)


def cold_fatigue():
    """Keep the two publications independent and plot observed endpoints only."""
    title = "IN718 · forged fatigue specimens"
    body = header(title, "Axial   /   R = 0.01")
    rows = []

    def y(amp):
        return 490 - (amp - 300) * 0.5

    for left, right, source, caption, groups in (
        (
            94,
            506,
            "ono04",
            "Ono 2004 · double aged",
            ((4, TEAL), (77, RUST), (293, INK)),
        ),
        (596, 918, "ono06", "Ono 2006 · AMS 5663", ((20, TEAL),)),
    ):

        def x(n, a=left, b=right):
            return a + (b - a) * (math.log10(n) - 4) / 3.55

        body.append(label((left + right) / 2, 119, caption, 22, "middle", INK, 715))
        for i, (T, color) in enumerate(groups):
            start = (left + right) / 2 + (i - 0.5 * (len(groups) - 1)) * 116
            body.append(marker(start - 27, 153, color, f"{T} K", T == 77))
            body.append(label(start - 11, 159, f"{T} K", 18, color=color))
        for amp in range(300, 901, 100):
            body.extend(
                [
                    line(left, y(amp), right, y(amp)),
                    label(left - 11, y(amp) + 6, amp, 17, "end", MUTED),
                ]
            )
        for i, text in enumerate(("10⁴", "10⁵", "10⁶", "10⁷"), 4):
            xx = x(10**i)
            body.extend(
                [
                    line(xx, y(300), xx, y(900), width=0.9),
                    label(xx, 517, text, 18, "middle", MUTED),
                ]
            )
        m = osl.get("obs:" + source + "-hcf-718")
        for t in m.fatigue_tests():
            T = int(t.temperature_K)
            color = dict(groups)[T]
            amp = t.stress_amplitude_Pa / 1e6
            a, b = x(t.cycles), y(amp)
            rr = t.record()
            text = (
                f"{T} K · "
                + ("chart reading · " if t.approximate else "caption · ")
                + f"{amp:g} MPa · {t.cycles:,.0f} cycles"
                + (" or more" if t.right_censored else "")
            )
            if t.right_censored:
                body.extend(
                    [
                        line(a, b, a + 24, b, color, 2.5),
                        line(a + 17, b - 5, a + 24, b, color, 2.5),
                        line(a + 17, b + 5, a + 24, b, color, 2.5),
                    ]
                )
            body.append(marker(a, b, color, text, T == 77, compact=True))
            if not t.approximate:
                body.append(
                    f'<circle cx="{a:.2f}" cy="{b:.2f}" r="2.7" fill="{color}"><title>{escape(text)}</title></circle>'
                )
            rows.append(
                {
                    "version": osl.__version__,
                    "condition_id": m.id,
                    "source": t.source_id,
                    "case_id": t.case_id,
                    "temperature_K": T,
                    "amplitude_Pa": t.stress_amplitude_Pa,
                    "derived_mean_stress_Pa": t.mean_stress_Pa,
                    "stress_ratio": t.ratio,
                    "frequency_Hz": rr.loading["nominal_loading_frequency_Hz"],
                    "frequency_options_Hz": "|".join(
                        map(str, rr.loading.get("frequency_options_Hz", ()))
                    ),
                    "cycles": t.count,
                    "right_censored": t.right_censored,
                    "approximate": t.approximate,
                    "log10_cycles_reading_allowance": t.log10_count_reading_allowance,
                    "amplitude_reading_allowance_Pa": t.stress_amplitude_reading_allowance_Pa,
                    "row_id": t.row_id,
                    "observation_revision": t.revision,
                    "url": rr.source.url,
                    "locator": rr.locator,
                }
            )
    body.extend(
        [
            label(
                482,
                554,
                "Stress amplitude (MPa) vs. cycles · logarithmic cycle axis",
                20,
                "middle",
                INK,
            ),
            line(35, 575, 925, 575),
            label(
                35,
                609,
                "Open symbols are chart readings. Two filled centres mark values from captions.",
                19,
            ),
            label(
                35,
                638,
                "The arrow marks a lower bound at 293 K. No fitted life or endurance limit.",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        title,
        "Tension–tension tests. The 4, 77 and 293 K points belong to the 2004 study. Only 20 K is taken from the 2006 study. The last 293 K specimen did not break.",
        body,
        663,
    ), table(rows)


def dlr_traces():
    """Independent test temperatures and prior exposures. No implicit path."""
    title = "CuCrZr · hot tensile tests"
    body = header(title, "DLR   /   rolled plate")
    rows = []
    legend = ((0, TEAL), (10, RUST), (20, "#524d99"))

    def symbol(x, y, hours, color, text, large=False):
        r = 5.5 if large else 2.8
        shape = {
            0: f'<circle r="{r}"/>',
            10: f'<rect x="{-r}" y="{-r}" width="{2 * r}" height="{2 * r}"/>',
            20: f'<path d="M0 {-r - 1}L{r + 0.8} {r}H{-r - 0.8}Z"/>',
        }[hours]
        return (
            f'<g transform="translate({x:.2f} {y:.2f})" stroke="{color}" stroke-width="1.7" '
            f'fill="{color}" fill-opacity="0.14"><title>{escape(text)}</title>{shape}</g>'
        )

    body.append(label(38, 122, "Prior exposure", 20))
    for j, (hours, color) in enumerate(legend):
        x = 225 + j * 108
        body.append(symbol(x, 116, hours, color, f"{hours} h", True))
        body.append(label(x + 16, 122, f"{hours} h", 20, color=color, weight=710))
    body.append(label(924, 122, "True stress (MPa)", 20, "end", MUTED))
    for origin, temp, top in ((88, 800, 300), (552, 1000, 100)):
        body.append(label(origin + 176, 172, f"{temp} K", 25, "middle", INK, 740))
        for j in range(6):
            y = 482 - 56 * j
            body.extend(
                [
                    line(origin, y, origin + 355, y),
                    label(origin - 12, y + 6, j * top // 5, 17, "end", MUTED),
                ]
            )
        for j in range(5):
            x = origin + 355 * j / 4
            body.append(line(x, 482, x, 488, MUTED))
            body.append(label(x, 512, f"{j / 2:g}", 17, "middle", MUTED))
        for hours, color in legend:
            m = osl.get(f"obs:dlr19-cucrzr-{temp}k-{hours}h")
            (test,) = m.stress_strain(temp)
            url = test.records()[0].source.url
            for strain, stress, row_id in zip(
                test.strain, test.stress_Pa, test.row_ids, strict=True
            ):
                x = origin + 355 * strain / 0.02
                y = 482 - 280 * (stress / 1e6) / top
                if not (origin <= x <= origin + 355 and 202 <= y <= 482):
                    raise ValueError("Off-chart DLR reading")
                text = f"{temp} K · {hours} h · {strain:.4%} · {stress * 1e-6:.1f} MPa"
                body.append(symbol(x, y, hours, color, text))
                rows.append(
                    {
                        "version": osl.__version__,
                        "condition_id": m.id,
                        "temperature_K": temp,
                        "prior_exposure_h": hours,
                        "strain": strain,
                        "true_stress_Pa": stress,
                        "series": test.specimen_id,
                        "source_id": test.source_id,
                        "source_url": url,
                        "figure": "4.7",
                        "basis": test.basis,
                        "strain_reading_allowance": test.strain_reading_allowance,
                        "stress_reading_allowance_Pa": test.stress_reading_allowance_Pa,
                        "row_id": row_id,
                        "numerical_hash": test.numerical_hash,
                    }
                )
    body.extend(
        [
            label(480, 551, "Mechanical strain (%)", 20, "middle", MUTED),
            line(37, 570, 923, 570),
            label(
                38,
                603,
                "The stress scales differ. Each exposure was at the test temperature.",
                20,
                weight=675,
            ),
            label(
                38,
                634,
                "Thiede (2019), Fig. 4.7   ·   Experimental markers only   ·   Approximate readings",
                18,
                color=MUTED,
            ),
        ]
    )
    return plate(
        title,
        "Cold-worked plate after 0, 10 or 20 hours at 800 or 1000 K. The plotted marks do not establish a continuous flow law.",
        body,
        660,
    ), table(rows)


def build_variation(rows, stats):
    """Show a build as a row, without joining successive powder histories."""
    g = header("GRCop-42 · Twelve LPBF builds", "M2   /   ROOM TEMP")
    g += [
        label(
            34,
            116,
            "Four machined coupons per build  ·  One reported value per property",
            21,
        ),
        label(61, 168, "Build", 18, "middle", MUTED, 650),
    ]
    panels = (
        ("Yield · MPa", 200, 210, RUST),
        ("Ultimate · MPa", 366, 372, TEAL),
        ("Elongation · %", 29.5, 30.7, INK),
    )
    for i in range(12):
        y = 230 + 29 * i
        if i % 2 == 0:
            g.append(
                f'<rect x="25" y="{y - 14}" width="910" height="28" fill="#ecece2"/>'
            )
        g.append(label(61, y + 6, i + 1, 18, "middle"))
    for panel, ((title, lo, hi, color), stats_row) in enumerate(
        zip(panels, stats, strict=True)
    ):
        left = 133 + panel * 280
        center = left + 106
        g.append(label(center, 168, title, 21, "middle", color, 720))
        for tick in range(3):
            x = left + 106 * tick
            g.append(line(x, 214, x, 565))
            g.append(
                label(x, 201, f"{lo + tick * (hi - lo) / 2:g}", 18, "middle", MUTED)
            )
        for row in rows:
            if row["property"] != stats_row["property"]:
                continue
            v, b = row["value"], row["build"]
            if not lo <= v <= hi:
                raise ValueError("Build summary outside chart axis")
            x = left + 212 * (v - lo) / (hi - lo)
            tip = f"Build {b} · {v:.2f} {row['units']} · {row['condition_id']}"
            g.append(marker(x, 230 + 29 * (b - 1), color, tip, square=panel == 1))
        g.append(
            label(
                center,
                600,
                f"Median  {stats_row['median']:.2f}",
                20,
                "middle",
                color,
                690,
            )
        )
        g.append(
            label(center, 627, f"SD  {stats_row['sample_sd']:.2f}", 18, "middle", MUTED)
        )
    g += [
        line(32, 648, 928, 648),
        label(
            34,
            678,
            "SD measures spread across builds. Recycled powder was topped up between builds.",
            19,
        ),
        label(
            34,
            709,
            "NASA MPFR-22-008 · pp. 3, 8 · ASTM E8 · Yield offset unspecified",
            18,
            color=MUTED,
        ),
    ]
    return plate(
        "GRCop-42 tensile properties across twelve M2 builds",
        "The twelve build summaries span 201 to 209 MPa in yield, 367 to 372 MPa in ultimate strength "
        "and 29.7 to 30.5 percent in elongation. The historical M2 baseline is excluded.",
        g,
        733,
    )


def transient_support(reports, window):
    """Show input intersections without joining isolated tests or crossing a jump."""
    entries = {
        "ref:in718-lpbf-as-deposited": "IN718 · LPBF as-deposited",
        "study:thiede19-cucrzr-plate": "CuCrZr · cold-worked plate",
        "study:pintsuk10-ic": "CuCrZr · aged forged bar",
        "table:cda-c10100": "C10100 · CDA",
        "table:cda-c11000": "C11000 · CDA",
        "table:snp-718": "IN718 · NASA handbook",
        "table:failla-718": "IN718 · Failla",
        "table:snp-84": "GRCop-84 · NASA handbook",
        "table:malmelov-625": "IN625 · Malmelöv",
        "table:moose-316": "SS316 · MOOSE",
        "study:thiede19-cucrzr-tmf": "CuCrZr · DLR panel",
        "table:ferraiuolo-c18150": "CuCrZr · Ferraiuolo",
        "table:su-etp": "Cu-ETP · Su",
        "table:wu-alsi10mg": "AlSi10Mg · Wu",
        "table:rong-6061": "Al6061 · Rong",
    }
    rows = {
        cid: r["analyses"]["transient_thermal"]
        for cid, r in reports.items()
        if r["analyses"]["transient_thermal"]["status"] != "unavailable"
    }
    if set(rows) != set(entries) or window != (80, 900):
        raise ValueError("Review thermal coverage chart labels and axes")

    def axis(k):
        return 318 + 446 * (k - window[0]) / (window[1] - window[0])

    g = header("Shared inputs for transient conduction", "80–900 K")
    g.append(
        label(
            32,
            116,
            "Each row keeps one condition. Bars require conductivity, heat capacity and density together.",
            19,
        )
    )
    y = 156
    for modeled, caption, color in (
        (False, "TESTS, FITS & DATA SHEETS", TEAL),
        (True, "INCLUDES MODEL INPUTS", RUST),
    ):
        block = [
            (cid, text)
            for cid, text in entries.items()
            if bool(rows[cid]["model_inputs"]) == modeled
        ]
        g.append(label(32, y, caption, 16, color=color, weight=750))
        for k in (80, 200, 300, 400, 500, 600, 700, 800, 900):
            g.append(label(axis(k), y, k, 15, "middle", MUTED, 650))
            g.append(line(axis(k), y + 12, axis(k), y + 36 * len(block) + 11))
        g.append(label(928, y, "SUPPORT  /  K", 15, "end", MUTED, 700))
        for cid, text in block:
            y += 36
            row = rows[cid]
            jumps = row["discontinuities_K"]
            g.extend(
                [
                    f'<g data-condition="{escape(cid)}"><title>{escape(cid)}</title>',
                    label(32, y + 1, text, 18),
                ]
            )
            spans = []
            for start, end in row["intervals_K"]:
                cuts = [start, *[t for t in jumps if start < t < end], end]
                for a, b in pairwise(cuts):
                    x0 = axis(a) + (3 if a in jumps else 0)
                    x1 = axis(b) - (3 if b in jumps else 0)
                    if x1 <= x0:
                        raise ValueError(f"Segment too small to draw for {cid}")
                    g.append(
                        f'<rect x="{x0:.3f}" y="{y - 12}" width="{x1 - x0:.3f}" height="13" rx="2" fill="{color}" data-low="{a}" data-high="{b}">'
                        f"<title>{escape(cid)} · {a:g}–{b:g} K</title></rect>"
                    )
                spans.append(f"{start:g}–{end:g}")
            for t in row["points_K"]:
                g.append(
                    f'<circle cx="{axis(t):.3f}" cy="{y - 6}" r="7" fill="{color}" data-point="{t}"><title>{escape(cid)} · {t:g} K only</title></circle>'
                )
                spans.append(f"{t:g} only")
            for t in jumps:
                g.append(
                    f'<path d="M{axis(t):.2f} {y - 16}v21" stroke="{INK}" stroke-width="1.6" data-jump="{t}"><title>Discontinuity at {t:g} K</title></path>'
                )
            g.extend([label(928, y, " · ".join(spans), 16, "end", color, 650), "</g>"])
        y += 52
    g.extend(
        [
            line(32, y - 22, 928, y - 22),
            label(
                32,
                y + 7,
                "A dot marks one temperature. The IN718 handbook has a gap from 100 to 150 K and a jump at 294 K.",
                17,
                color=MUTED,
            ),
            label(
                32,
                y + 34,
                "Intervals stop at the chart limits. Check phase, treatment, loading and source assumptions before use.",
                17,
                color=MUTED,
            ),
        ]
    )
    return plate(
        "Shared inputs for transient conduction",
        "Joint temperature support for k, cp and density by condition. Three study series have intervals, two CDA records have a single point and ten conditions include model inputs. None spans 80 to 900 K continuously.",
        g,
        y + 60,
    )


def files(root):
    assets = root / "docs/assets"
    example = runpy.run_path(str(root / "examples/23_build_variation.py"))
    summaries = list(example["builds"]())
    yield (
        assets / "plots/grcop-builds.svg",
        build_variation(summaries, example["summarize"](summaries)),
    )
    yield assets / "tables/grcop-builds.csv", table(summaries)
    cold = runpy.run_path(str(root / "examples/19_cryogenic_properties.py"))
    for name, draw, inputs in (
        ("cucrzr-lpbf-cold", printed_cold, cold["printed"]()),
        ("cucrzr-cryogenic", copper_cold, cold["conductivity"]()),
        ("in718-cryogenic", nickel_cold, cold["conductivity"](True)),
        ("in718-lpbf-cold", printed_nickel, cold["slm"]()),
        ("tension-cryogenic", tensile_cold, cold["tension"]()),
    ):
        rows = list(inputs)
        yield assets / "plots" / f"{name}.svg", draw(rows)
        yield assets / "tables" / f"{name}.csv", table(rows)
    routine = runpy.run_path(str(root / "examples/18_diffusivity_inputs.py"))["inputs"]
    for name, draw, steel in (
        ("grcop-diffusivity", copper_diffusivity, False),
        ("316l-diffusivity", steel_diffusivity, True),
    ):
        rows = list(routine(steel))
        yield assets / "plots" / f"{name}.svg", draw(rows)
        yield assets / "tables" / f"{name}.csv", table(rows)
    for name, generate in (
        ("grcop-42-gap", grcop),
        ("grcop-yield", copper_strength),
        ("cucrzr-creep", copper_creep),
        ("cucrzr-tension", dlr_traces),
        ("in718-cold-fatigue", cold_fatigue),
        ("wrought-aluminum-hot", aluminum_hot),
        ("srm1155a-fusion", pulse_enthalpy),
        ("316l-cold-tension", printed_steel_tension),
        ("grcop-lcf", copper_lcf),
        ("alsi10mg-yield", strength),
        ("alsi10mg-cast", sand_cast),
        ("in625-routes", routes),
        ("grcop-expansion", expansion),
        ("am-500k", snapshot),
    ):
        svg, data = generate()
        yield assets / "plots" / f"{name}.svg", svg
        yield assets / "tables" / f"{name}.csv", data
    yield (
        assets / "plots/priority-evidence.svg",
        evidence(root / "materials/priority_coverage.csv"),
    )
