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
    metal = osl.get("GRCop-42 AM")
    cold = osl.material("grcop-42-lpbf-ht-k").curve("k").temperatures
    hot = osl.material("grcop-42-1-lpbf-bhandari").curve("k").temperatures
    if (
        cold[-1] != 200
        or hot[0] != 298.15
        or metal.sweep("k", [250], missing="none") != (None,)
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
        label(312, 120, "Seven-series mean", 22),
        '<rect x="595" y="101" width="28" height="21" rx="3" fill="#f6c6a7"/>',
        label(636, 120, "Series min–max", 22),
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
    for temperatures, color, count in [(cold, TEAL, 1), (hot, RUST, 7)]:
        traces = metal.sweep("k", temperatures)
        points = []
        lower = []
        upper = []
        dots = []
        for trace in traces:
            raw = trace.records()
            t = trace.temperature_K
            values = [point.value for point in raw]
            if (
                len(values) != count
                or trace.proxy
                or trace.method != "point"
                or trace.units != "W/(m*K)"
                or not 0 <= t <= 1000
                or not 240 <= min(values) <= trace.value <= max(values) <= 350
            ):
                raise ValueError("Unexpected GRCop-42 basis, grade or scale")
            points.append((x(t), y(trace.value)))
            lower.append((x(t), y(min(values))))
            upper.append((x(t), y(max(values))))
            dots.append(
                marker(
                    x(t),
                    y(trace.value),
                    color,
                    f"{t:g} K · {trace.value:.2f} W/(m·K)",
                    count > 1,
                )
            )
            rows.append(
                {
                    "T_K": t,
                    "k_W_mK": trace.value,
                    "series": count,
                    "min_W_mK": min(values),
                    "max_W_mK": max(values),
                    "source": trace.source.url,
                    "method": trace.method,
                    "origin": trace.origin,
                    "row_ids": "|".join(trace.row_ids),
                    "version": osl.__version__,
                }
            )

        def coords(pairs):
            return " ".join(f"{a:.2f},{b:.2f}" for a, b in pairs)

        if count > 1:
            fig.append(
                f'<polygon points="{coords(lower + upper[::-1])}" fill="#f6c6a7" fill-opacity=".83"/>'
            )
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
        "Unconnected temperature domains. The first covers 40–200 K. The second shows the mean and range of seven series over 298.15–973.15 K. "
        "The shaded range is not a confidence interval. Adapted from Cortis et al., doi:10.3390/met15060604 and Bhandari et al., doi:10.3390/jmmp7050160, CC BY 4.0.",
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
    profiles = [
        osl.get(name)
        for name in osl.profiles(process="AM")
        if not osl.get(name).variant_of
    ]
    if len(profiles) != 9:
        raise ValueError("Review the AM table layout")
    fig = header("AM profiles at 500 K", "Preliminary estimates")
    fig += [label(26, 125, "Material", 20, color=MUTED)]
    for j, (_, name, _, symbol) in enumerate(COLUMNS):
        x = 284 + j * 145
        fig += [
            label(x, 113, name, 19, "middle", weight=680),
            label(x, 139, symbol, 18, "middle", MUTED),
        ]
    rows = []
    for i, metal in enumerate(profiles):
        y = 152 + i * 47
        fig.append(label(25, y + 29, metal.name.removesuffix(" AM"), 22, weight=640))
        available = metal.at(500)
        for j, (key, _, unit, _) in enumerate(COLUMNS):
            x = 284 + j * 145
            trace = metal.estimate(key, 500, units=unit) if key in available else None
            if trace is None:
                status, display, background, ink = "gap", "—", "#eae9e1", "#667883"
            elif trace.proxy:
                status, display, background, ink = (
                    "proxy",
                    f"{trace.value:.4g} *",
                    "#ffe1b7",
                    "#79370d",
                )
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
                    "profile": metal.name,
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
            "*  Other condition or model",
            20,
            color="#79370d",
            weight=660,
        ),
        label(926, 610, "—  No estimate", 21, "end", MUTED),
    ]
    return plate(
        "AM profile estimates and gaps at 500 K",
        "Nine profiles and five properties. Stars mark proxies. Each other number uses an AM source, including interpolation. "
        "≈ flags one or more inputs read from a chart. A row can combine conditions. See the companion CSV for provenance and the original sources in NOTICE.md.",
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
    for grade, color, n in [(42, TEAL, 4), (84, RUST, 2)]:
        metal = osl.get(f"GRCop-{grade} AM")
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
                or r.origin != "observation_mean"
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
                        "profile": metal.name,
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
        "Change in a hypothetical unrestrained 100 mm gauge length relative to 20 °C. Computed from the mean coefficients for cycles two and three, with linear interpolation of each coefficient between endpoints. "
        "Adapted from Chen et al., Appendix A, doi:10.1016/j.mtcomm.2023.106665, CC BY 4.0.",
        fig,
        541,
    ), table(rows)


def copper_diffusivity(rows):
    """Five visible series and their means, with no reconstructed hidden markers."""
    fig = header("Thermal diffusivity", "GRCop  /  LPBF + HIP")
    fig += [
        label(32, 122, "mm²/s", 22, weight=720),
        marker(279, 115, TEAL, "GRCop-42 build group"),
        marker(301, 115, RUST, "GRCop-84 build group", True),
        label(322, 122, "Digitized build groups", 21, color=MUTED),
        line(679, 115, 720, 115, INK, 4),
        label(736, 122, "Profile mean", 21, color=MUTED),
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
        profile = f"GRCop-{grade} AM"
        points = []
        symbols = []
        for c in grid:
            block = [r for r in rows if r["profile"] == profile and r["T_C"] == c]
            if len(block) != count or any(
                r["basis"] != "digitized" or r["chart_allowance_mm2_s"] != 0.4
                for r in block
            ):
                raise ValueError(
                    "Recheck selected GRCop build groups and reading allowance"
                )
            (average,) = {r["profile_mean_mm2_s"] for r in block}
            points.append(f"{x(c):.2f},{y(average):.2f}")
            for r in block:
                reading = float(r["input_mm2_s"])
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
        mid = y(average)
        fig += [
            f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="3.7" stroke-linejoin="round"/>',
            *symbols,
            line(x(700) + 11, mid, 773, mid, color, 3.5),
            label(786, mid - 1, f"GRCop-{grade}", 23, color=color, weight=730),
            label(786, mid + 24, f"{count} groups", 18, color=MUTED),
        ]
    return plate(
        "Thermal diffusivity of five LPBF copper build groups after HIP",
        "Circles show GRCop-42 blocks 6, 7 and 8. Squares show GRCop-84 blocks 1 and 2. Lines interpolate each grade’s equal-weight means from 25 to 700 °C. "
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
        label(478, 122, "Profile mean", 21, color=MUTED),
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
        (avg,) = {r["profile_mean_mm2_s"] for r in block}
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
    metal = osl.get("IN718 LPBF aged")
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


def files(root):
    assets = root / "docs/assets"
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
        ("alsi10mg-yield", strength),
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
