"""Build the GitHub material pages, plot data, offline browser previews and machine index."""

from __future__ import annotations

import argparse
import html
import json
import math
import re
from collections import defaultdict
from functools import cache, lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

import opensolids as osl
from opensolids._explorer import slug
from opensolids._profiles import _ROUTES, ENTRIES, _handbook
from opensolids._profiles._series import DEFAULT_K, ROOM, celsius
from opensolids.units import convert_values

if __package__:
    from . import guide_plots
else:
    import guide_plots

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "materials/profiles"
UNITS = {
    "k": ("Thermal conductivity", "W/(m*K)", "W/(m·K)"),
    "cp": ("Specific heat", "J/(kg*K)", "J/(kg·K)"),
    "rho": ("Density", "kg/m^3", "kg/m³"),
    "diffusivity": ("Thermal diffusivity", "mm^2/s", "mm²/s"),
    "E": ("Young’s modulus", "GPa", "GPa"),
    "E_dynamic": ("Dynamic modulus", "GPa", "GPa"),
    "nu": ("Poisson’s ratio", "1", ""),
    "nu_dynamic": ("Dynamic Poisson’s ratio", "1", ""),
    "alpha": ("Expansion derivative", "ppm/K", "ppm/K"),
    "alpha_mean": ("Mean expansion", "ppm/K", "ppm/K"),
    "alpha_model": ("Expansion input", "ppm/K", "ppm/K"),
    "eps_th": ("Thermal strain", "ppm", "µm/m"),
    "sigma_y": ("Yield strength", "MPa", "MPa"),
    "sigma_uts": ("Ultimate tensile strength", "MPa", "MPa"),
}
TILES = (
    "copper-fins",
    "nickel-lattice",
    "aluminum-waves",
    "aluminum-channels",
    "copper-wall",
    "aluminum-cells",
    "steel-struts",
    "nickel-turning",
    "milled",
    "turned-copper",
    "ground-steel",
    "extrusion",
    "copper-gyroid",
    "copper-rods",
    "steel-coil",
    "milled-copper",
    "turned-nickel",
    "nickel-bars",
)
GROUPS = {
    "6061": ("Al6061", "Al6061-modified", "Al6061-T6", "Al6061-T6511"),
    "copper": ("C101", "C110"),
    "grade-316": ("SS316", "SS316L"),
    "grcop": ("GRCop-42", "GRCop-84"),
}
SECTIONS = {"AM": "Additive manufacturing", "stock": "Conventional"}
PROPERTY_GROUPS = {
    "Heat and mass": ("k", "cp", "rho", "diffusivity"),
    "Elasticity and strength": (
        "E",
        "E_dynamic",
        "nu",
        "nu_dynamic",
        "sigma_y",
        "sigma_uts",
    ),
    "Expansion and strain": ("alpha", "alpha_mean", "alpha_model", "eps_th"),
}
METHODS = {
    "ambient": "nearby room value",
    "nominal": "nominal room value",
    "point": "source point",
    "linear": "linear estimate",
    "secant": "strain from interpolated mean expansion",
    "equation": "equation",
    "polynomial": "published fit",
    "handbook": "handbook fit",
}
BRAND = ROOT / "docs/assets/brand"


def artwork(name):
    """Embed one group from the field guide cover without external resources."""
    cover = ET.parse(BRAND / "opensolids.svg")
    mark = cover.find(f"{{*}}defs/{{*}}g[@id='{name}']")
    if mark is None:
        raise ValueError(f"Missing OpenSolids logo element {name}")
    # The containing SVG already declares the namespace.
    for node in mark.iter():
        node.tag = node.tag.removeprefix("{http://www.w3.org/2000/svg}")
    return ET.tostring(mark, encoding="unicode").strip()


def stripe_icon():
    """Center the cover's three stripes on a navy square for tabs and links."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 250" '
        'width="256" height="256" role="img" aria-labelledby="title">\n'
        '  <title id="title">OpenSolids racing stripes</title>\n'
        '  <rect width="250" height="250" rx="13" fill="#0c283e"/>\n'
        f'  <g transform="translate(114 0)">{artwork("stripes")}</g>\n</svg>\n'
    )


def conductivity_plate():
    """Illustrate the first Python example using one continuous profile series."""
    name = "Inconel 718 as-deposited"
    profile = next(p for p in interactive()["profiles"] if p["name"] == name)
    (series,) = (s for s in profile["series"] if s["key"] == "k")
    points = series["points"]
    t = 473.15
    sample = osl.get(name).estimate("k", t)
    if (
        series["method"] != "linear"
        or series["breaks"]
        or series["proxy"]
        or sample.method != "point"
        or sample.value != dict(points)[t]
        or not all(300 <= x <= 1200 and 10 <= y <= 30 for x, y in points)
    ):
        raise ValueError("Review the 718 chart scale and the introductory example")

    def sx(x):
        return 348 + 560 * (x - 300) / 900

    def sy(y):
        return 248 - (y - 10) * 9

    content = [
        '<rect width="287" height="318" rx="16" fill="#0c283e"/>',
        '<rect x="260" width="27" height="318" fill="#0c283e"/>',
        (
            '<g transform="translate(42 0) skewX(-22)">'
            '<rect width="16" height="34" fill="#ff792e"/>'
            '<rect x="21" width="16" height="34" fill="#ffcf65"/>'
            '<rect x="42" width="16" height="34" fill="#80d8c9"/></g>'
        ),
        '<g fill="#fff5db">',
        '<text x="27" y="85" font-size="36" font-weight="750">Inconel 718</text>',
        '<text x="28" y="121" font-size="21" fill="#bbd7dc">LPBF · as-deposited</text>',
        '<path d="M28 147H257" stroke="#516574" stroke-width="2"/>',
        f'<text x="24" y="213" font-size="64" font-weight="750" letter-spacing="-2" fill="#ff9250">{sample.value:g}</text>',
        f'<text x="28" y="252" font-size="25" font-weight="600">{UNITS["k"][2]}</text>',
        f'<text x="28" y="287" font-size="23">at {t:g} K</text></g>',
        '<text x="320" y="41" font-size="26" font-weight="700">Thermal conductivity</text>',
        '<text x="924" y="41" text-anchor="end" font-size="21">W/(m·K)</text>',
        '<g font-size="20" fill="#3b5868">',
    ]
    for y in range(10, 31, 5):
        content.append(
            f'<path d="M348 {sy(y)}H908" stroke="#c8d3d0" stroke-width="1.6"/>'
            f'<text x="334" y="{sy(y) + 7}" text-anchor="end">{y}</text>'
        )
    for x in range(300, 1201, 300):
        content.append(
            f'<path d="M{sx(x):.2f} 68V248" stroke="#d9ded9" stroke-width="1.5"/>'
            f'<text x="{sx(x):.2f}" y="274" text-anchor="middle">{x}</text>'
        )
    line = " ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in points)
    content += [
        '<text x="628" y="304" text-anchor="middle" font-weight="600">Temperature (K)</text></g>',
        f'<path d="M{sx(t):.2f} 248V{sy(sample.value):.2f}" stroke="#bf501d" stroke-width="3" stroke-dasharray="6 4"/>',
        f'<polyline points="{line}" fill="none" stroke="#006f69" stroke-width="5" stroke-linejoin="round"/>',
    ]
    for x, y in points:
        color, radius, edge = (
            ("#ff792e", 10, "#0c283e") if x == t else ("#f8f4e9", 6, "#006f69")
        )
        content.append(
            f'<circle cx="{sx(x):.2f}" cy="{sy(y):.2f}" r="{radius}" fill="{color}" stroke="{edge}" stroke-width="3.5">'
            f"<title>{x:g} K · {y:g} W/(m·K)</title></circle>"
        )
    return guide_plots.plate(
        f"{name} · thermal conductivity",
        f"{len(points)} reported inputs from {points[0][0]:g} to {points[-1][0]:g} K. "
        f"Linear estimates between inputs. Highlighted value {sample.value:g} W/(m·K) at {t:g} K. "
        "Adapted from Arrizubieta et al., Table A1, doi:10.3390/app15031372, CC BY 4.0.",
        content,
        318,
    )


def treatment_plate():
    """Compare only the four LPBF CuCrZr treatments from one table."""
    cases = (
        ("ab", "As-built"),
        ("st", "Solution treated"),
        ("sat", "Solution treated + aged"),
        ("dat", "Direct aged"),
    )
    content = [
        '<text x="30" y="49" font-size="33" font-weight="750">CuCrZr · LPBF</text>',
        '<text x="930" y="48" text-anchor="end" font-size="24" font-weight="600">Conductivity at 25 °C · W/(m·K)</text>',
        '<path d="M30 74H930" stroke="#ccd5cf" stroke-width="2"/>',
    ]
    for index, (key, label) in enumerate(cases):
        record = f"cucrzr-lpbf-{key}-zheng"
        result = osl.evaluate(record, "k", 298.15, purpose="reference")
        if result.units != UNITS["k"][1] or not 0 <= result.value <= 350:
            raise ValueError(f"Check CuCrZr plot units or scale for {record}")
        y = 113 + index * 56
        color = "#cf5319" if key == "dat" else "#00756c"
        content.extend(
            [
                f'<text x="30" y="{y + 8}" font-size="23" font-weight="600">{label}</text>',
                f'<rect x="315" y="{y - 12}" width="{result.value * 1.25:.2f}" height="24" fill="{color}"/>',
                (
                    f'<text x="930" y="{y + 9}" font-size="23" text-anchor="end" font-family="monospace" font-weight="bold">'
                    f"{result.value:.2f} ± {result.uncertainty[0]['reported']}</text>"
                ),
            ]
        )
    return guide_plots.plate(
        "CuCrZr · thermal conductivity after four treatments",
        "Values at 25 °C in W/(m·K). Each bar starts at zero. The article does not define the type of reported spread. "
        "Adapted from Zheng et al., Table 4, doi:10.3390/coatings16060705, CC BY 4.0.",
        content,
        326,
    )


def anchor(title):
    return re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")


def property_link(key, *, here=False):
    label = UNITS[key][0]
    return f"[{label}]({'' if here else 'properties.md'}#{anchor(label)})"


def displayed(series, value):
    """Avoid excess digits for preliminary readouts of the SLM charts."""
    if series["source"]["identifier"] == "lt-weiss" and value:
        return f"≈ {value:.3g}"
    return f"{value:.6g}"


def basis_for(s, method):
    proxy = "**Proxy** · " if s["proxy"] else ""
    model = "model input · " if s["origin"].endswith("model") else ""
    if s["origin"] == "chart_estimate":
        return proxy + "resampled chart estimate"
    if s["source"]["identifier"] == "lt-weston":
        return proxy + "digitized ultrasonic fit"
    if s["source"]["identifier"] == "lt-weiss" and s["key"] == "eps_th":
        return "digitized strain · 290 K reference"
    if s["source"]["identifier"] in ("lt-umezawa", "lt-weiss"):
        return proxy + (
            "digitized marker" if method == "point" else "interpolated chart reading"
        )
    if s["source"]["identifier"] == "lt-ono-2006":
        return "reported tensile mean"
    if s["source"]["identifier"] == "lt-ahmad":
        return proxy + "digitized strength"
    if method == "point":
        if s["method"] == "secant":
            return proxy + "strain from mean expansion"
        if s["origin"] in ("observation_mean", "reference_mean"):
            return proxy + (
                "mean of chart readings"
                if "digitized" in s["input_basis"]
                else "mean of inputs"
            )
    return proxy + model + METHODS[method]


def source_link(data, index, *, here=False):
    src = data["series"][index]["source"]
    number = f"{index + 1:02d}"
    path = "" if here else data["slug"] + ".md"
    return f"[S{number} · {src['material']} · {src['route']}]({path}#s{number})"


def summary(data):
    n = len(data["properties"])
    sources = len({s["source"]["url"] for s in data["series"]})
    return f"{n} {'property' if n == 1 else 'properties'} · {sources} source{'s' if sources != 1 else ''}"


def library_nav():
    return (
        '[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · '
        "[Additive](README.md#additive-manufacturing) · "
        "[Conventional](README.md#conventional) · "
        "[By property](properties.md) · [Exact records](../material_sources.md)"
    )


def related(entry):
    family = next((x for x in GROUPS.values() if entry.family in x), (entry.family,))
    return [e.name for e in ENTRIES if e.family in family and e != entry]


def details(entry):
    model = osl.get(entry.name)
    return {
        **model.describe(),
        "related": related(entry),
        "slug": slug(entry.name),
        "surface": entry.surface,
    }


@cache
def reference_only():
    """Families with numerical references that have no preliminary profile."""
    profiled = {e.family for e in ENTRIES}
    extra = defaultdict(list)
    for item in osl.search():
        if item.family in profiled:
            continue
        extra[item.family].append(
            {
                "id": item.id,
                "aliases": list(item.aliases),
                "grade": item.grade,
                "route": item.route,
                "process_variant": item.process_variant,
                "properties": list(item.property_coverage),
            }
        )
    return [{"family": name, "records": rows} for name, rows in sorted(extra.items())]


def export():
    return {
        "version": osl.__version__,
        "purpose": "estimate",
        "default_K": DEFAULT_K,
        "temperature_unit": "K",
        "process_aliases": _ROUTES,
        "reference_only": reference_only(),
        "native_values": "Each series uses its own unit. Convert to output_unit for SI.",
        "resolution": "By property, take the first applicable series in each tier. "
        "Direct numeric, direct ambient, proxy numeric, then proxy ambient. "
        "Ambient applies only when room is true, within ambient_window_K. "
        "For ambient use the knot closest to 298.15 K or the single nominal value.",
        "support": "Point series require exact setpoints. Linear series interpolate values. "
        "For secant series, interpolate value/(T-reference_K) linearly, then multiply by "
        "the requested interval T-reference_K. Stay within the closed setpoint range. "
        "For equations use the installed fit in material_ids. For polynomial series evaluate "
        "sum(c[i]*T**i) with coefficients in ascending order and T in K. "
        "For handbook fits, use the coefficients with the expression in source.notes, or call estimate. "
        "For all three fit types the two temperatures are closed limits. "
        "No strength interpolation. An empty temperatures list denotes an assumed room value.",
        "source_selection": "Pass the exact series source.identifier as source= to a property call or estimate. The property and source must match one dataset. No fallback.",
        "process_labels": SECTIONS,
        "profile_names": "When a name has two matches, get(name) chooses Conventional (process token stock). The source route is separate.",
        "temperature_warning": "Changing temperature can change the source and condition. The profiles are preliminary estimates.",
        "profiles": [details(e) for e in ENTRIES],
    }


def tidy(v):
    # Keep the browser reproducible across libm implementations.
    return float(format(v, ".9g"))


@cache
def fit_preview(material_id, key):
    """Sample verified equations in Python. Never draw through a branch change."""
    curve = osl.material(material_id).curve(key)
    lo, hi = curve.valid_T_min, curve.valid_T_max
    columns = curve.metadata["source_fits"]
    cuts = sorted(
        {c["equation_K"][0] for c in columns if c["equation_K"][0] > lo}
        | {c["below_K"] for c in columns if c.get("below_K") is not None}
    )
    points = []
    breaks = []
    for start, end in zip([lo, *cuts], [*cuts, hi], strict=True):
        if points:
            breaks.append(len(points))
        stop = math.nextafter(end, -math.inf) if end != hi else end
        # Half-kelvin sampling resolves the low-temperature peaks of copper fits.
        xs = np.linspace(start, stop, math.ceil(2 * (stop - start)) + 1)
        ys = curve(xs, units=UNITS[key][1])
        points.extend([float(t), tidy(y)] for t, y in zip(xs, ys, strict=True))
    return {
        "points": points,
        "breaks": breaks,
        "unit": UNITS[key][1],
        "symbol": UNITS[key][2],
    }


def plotted(s):
    if not s.temperatures:
        return [], []
    breaks = []
    if s.method == "handbook":
        lo, hi = s.temperatures
        xs = np.arange(lo, hi + 1.0)
        for boundary in s.breakpoints_K:
            pivot = int(np.searchsorted(xs, boundary, side="right"))
            xs = np.insert(xs, pivot, math.nextafter(boundary, math.inf))
            breaks.append(pivot)
        vals = convert_values(_handbook.evaluate(s, xs), s.unit, UNITS[s.key][1])
    elif s.coefficients:
        xs = np.linspace(*s.temperatures, 181)
        vals = convert_values(
            np.polynomial.polynomial.polyval(xs, s.coefficients),
            s.unit,
            UNITS[s.key][1],
        )
    elif s.equation:
        graph = fit_preview(s.material_ids[0], s.key)
        return graph["points"], graph["breaks"]
    else:
        xs = s.temperatures
        vals = convert_values(s.values, s.unit, UNITS[s.key][1])
    return [[float(x), tidy(y)] for x, y in zip(xs, vals, strict=True)], breaks


def _temperatures(entry):
    # Keep the selected temperature when switching between related profiles
    # whenever the target has any coverage there. No values are shared.
    knots = {
        x
        for name in [entry.name, *related(entry)]
        for s in osl.get(name)._series
        for x in (*s.temperatures, *s.breakpoints_K)
    }
    return sorted(knots | shared_temperatures())


def shared_temperatures():
    """Every profile attempts these previews, including those without a value."""
    special = {
        *ROOM,
        DEFAULT_K,
        8,
        76,
        77,
        78.15,
        90,
        111,
        293,
        294,
        295,
        4,
        20,
        40,
        100,
        150,
        200,
        250,
        *range(300, 1600, 100),
    }
    hot = celsius(0, 24, 40, 50, *range(75, 1100, 25))
    return special | set(hot)


def kelvin_text(t):
    """Round-trip decimal keys, including Fahrenheit readings that repeat in kelvin."""
    return str(int(t)) if t == int(t) else repr(float(t))


def preview(entry):
    model = osl.get(entry.name)
    data = details(entry)
    # A single-condition page opens on its first reported property.
    data["display_order"] = (
        data["properties"]
        if entry.variant_of
        else [k for k in UNITS if k in data["properties"]]
    )
    snap = {}
    for i, (series, record) in enumerate(
        zip(model._series, data["series"], strict=True)
    ):
        record["points"], record["breaks"] = plotted(series)
        if series.method == "secant":
            # Preserve the actual inputs as markers. Between them the product of
            # the interval and the linear mean coefficient is curved.
            lo, hi = series.temperatures[0], series.temperatures[-1]
            grid = sorted(set(series.temperatures).union(np.linspace(lo, hi, 151)))
            strain = model.eps_th(
                grid, units=UNITS["eps_th"][1], source=series.source.identifier
            )
            record["line_points"] = [
                [float(x), tidy(y)] for x, y in zip(grid, strain, strict=True)
            ]
        record["number"] = i
        record["nominal"] = (
            tidy(convert_values(series.values[0], series.unit, UNITS[series.key][1]))
            if not series.temperatures
            else None
        )
    # A browser preview is always backed by a Python lookup, never a JS model.
    for t in _temperatures(entry):
        rows = {}
        for key in data["display_order"]:
            try:
                trace = model.estimate(key, t, units=UNITS[key][1])
            except osl.NoEstimateError:
                continue
            hits = [
                i
                for i, s in enumerate(model._series)
                if s.key == key
                and s.source == trace.source
                and s.revision == trace.revision
                and s.proxy == trace.proxy
            ]
            if hits != [trace.series_number - 1]:
                raise ValueError(f"Ambiguous preview source {entry.name} {key} {t}")
            rows[key] = [tidy(trace.value), hits[0], trace.method, trace.basis_K]
        if rows:
            snap[kelvin_text(t)] = rows
    # Preserve overlapping sources independently, including ones superseded by
    # direct evidence at the same temperature in the default profile.
    for i, item in enumerate(data["series"]):
        key = item["key"]
        readings = {}
        for tk, rows in snap.items():
            if key not in rows:
                continue
            value, selected, method, basis = rows[key]
            if selected != i:
                try:
                    other = model.estimate(
                        key,
                        float(tk),
                        units=UNITS[key][1],
                        source=item["source"]["identifier"],
                    )
                except osl.NoEstimateError:
                    continue
                if other.series_number != i + 1:
                    raise ValueError(f"Wrong source preview for {entry.name} / {key}")
                value, method, basis = tidy(other.value), other.method, other.basis_K
            readings[tk] = [value, method, basis]
        if not readings:
            raise ValueError(f"No source preview for {entry.name} / {key}")
        item["readings"] = readings
    data["samples"] = snap
    if entry.variant_of == "CuCrZr AM" or entry.name == "Inconel 718 LPBF aged":
        # At 77 K these profiles can show all three of their properties.
        data["initial_K"] = 77
    else:
        data["initial_K"] = DEFAULT_K if "298.15" in snap else float(next(iter(snap)))
    return data


@lru_cache(maxsize=1)
def interactive():
    return {
        "profiles": [preview(e) for e in ENTRIES],
        "comparison_K": sorted(shared_temperatures()),
        "default_K": DEFAULT_K,
        "units": UNITS,
        "process_aliases": _ROUTES,
        "reference_only": reference_only(),
    }


def grid_span(lo, hi):
    """Readable axis marks that include negative thermal strain."""
    if hi == lo:
        radius = max(abs(lo) * 0.05, 1.0e-6)
        hi, lo = hi + radius, lo - radius
    raw = (hi - lo) / 3.6
    factor = 10 ** math.floor(math.log10(raw))
    step = next(n * factor for n in (1, 2, 2.5, 5, 10) if n * factor >= raw)
    start, end = math.floor(lo / step), math.ceil(hi / step)
    return [i * step for i in range(start, end + 1)]


def figure(data):
    """A chart per property. Separate traces never join incompatible sources."""
    groups = defaultdict(list)
    for s in data["series"]:
        if s["points"]:
            groups[s["key"]].append(s)
    if not groups:
        return None
    keys = [k for k in UNITS if k in groups]
    cols = min(len(keys), 2)
    width = 560 * cols
    height = 88 + 296 * math.ceil(len(keys) / cols) + 45
    esc = html.escape
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="name desc">',
        f'<title id="name">{esc(data["name"])} · property estimates</title>',
        '<desc id="desc">Temperature in kelvin. Each line represents a single source or fixed group. Circles mark tabulated values. Dashed traces use proxies. Nominal values without temperatures appear in the accompanying table.</desc>',
        f'<rect width="{width}" height="{height}" rx="10" fill="#f5f1e8"/>',
        '<g font-family="system-ui,sans-serif" fill="#0c283e">',
        f'<rect width="{width}" height="72" fill="#0c283e"/>',
        f'<text x="26" y="33" fill="#fff5db" font-size="24" font-weight="750">{esc(data["name"])}</text>',
        '<text x="26" y="56" fill="#fff5db" font-size="15">Temperature in kelvin · See source numbers below</text>',
        (
            f'<g transform="translate({width - 67} 0) skewX(-22)">'
            '<rect width="15" height="72" fill="#ff792e"/>'
            '<rect x="19" width="15" height="72" fill="#ffcf65"/>'
            '<rect x="38" width="15" height="72" fill="#80d8c9"/></g>'
        ),
    ]
    for ix, key in enumerate(keys):
        x0, y0 = ix % cols * 560, (ix // cols) * 296 + 82
        x, y, w, h = 88, 59, 428, 159
        group = groups[key]
        samples = [p for s in group for p in s["points"]]
        tx, ty = zip(*samples, strict=True)
        xt = grid_span(min(tx), max(tx))
        yt = grid_span(min(ty), max(ty))

        def sx(v, x=x, xt=xt, w=w):
            return x + (v - xt[0]) * w / (xt[-1] - xt[0])

        def sy(v, y=y, yt=yt, h=h):
            return y + h - (v - yt[0]) * h / (yt[-1] - yt[0])

        title, _, unit = UNITS[key]
        display = title + ("  ·  " + unit if unit else "")
        out.extend(
            [
                f'<g transform="translate({x0} {y0})">',
                '<rect x="13" y="1" width="534" height="280" rx="6" fill="#fffefa" stroke="#dbd8cd"/>',
                f'<text x="32" y="33" font-size="18" font-weight="700">{esc(display)}</text>',
                '<text x="517" y="33" text-anchor="end" font-size="14" fill="#495b67">T (K)</text>',
            ]
        )
        for t in xt:
            out.append(
                f'<path d="M{sx(t):.2f} {y}v{h}" stroke="#edf2f3"/><text x="{sx(t):.2f}" y="240" font-size="13" text-anchor="middle" fill="#466371">{t:g}</text>'
            )
        for t in yt:
            out.append(
                f'<path d="M{x} {sy(t):.2f}h{w}" stroke="#dfe9e9"/><text x="77" y="{sy(t) + 4:.2f}" font-size="13" text-anchor="end" fill="#466371">{t:g}</text>'
            )
        for j, s in enumerate(group):
            color = (
                ("#ac4514", "#814691", "#9b342b")[j % 3]
                if s["proxy"]
                else ("#00756c", "#315999", "#7b5592")[j % 3]
            )
            dash = ' stroke-dasharray="7 4"' if s["proxy"] else ""
            pts = s["points"]
            if s["method"] in (
                "linear",
                "secant",
                "equation",
                "polynomial",
                "handbook",
            ):
                path = " ".join(
                    ("M" if i == 0 or i in s["breaks"] else "L")
                    + f"{sx(px):.2f} {sy(py):.2f}"
                    for i, (px, py) in enumerate(s.get("line_points", pts))
                )
                out.append(
                    f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.6"{dash}/>'
                )
            if s["method"] not in ("equation", "polynomial", "handbook"):
                out.extend(
                    f'<circle cx="{sx(px):.2f}" cy="{sy(py):.2f}" r="4.2" fill="{color}" stroke="white" stroke-width="1"/>'
                    for px, py in pts
                )
            if len(samples) == 1:
                px, py = pts[0]
                out.append(
                    f'<text x="{sx(px):.2f}" y="{sy(py) - 14:.2f}" fill="{color}" text-anchor="middle" font-size="14" font-weight="600">{py:.6g} at {px:g} K</text>'
                )
            lx = 37 + j * 116
            label = f"S{s['number'] + 1:02d}" + (" proxy" if s["proxy"] else "")
            out.append(
                f'<path d="M{lx} 263h24" stroke="{color}" stroke-width="3"{dash}/><text x="{lx + 30}" y="267" font-size="13" fill="{color}" font-weight="600">{label}</text>'
            )
        out.append("</g>")
    out.append(
        f'<text x="26" y="{height - 18}" font-size="15" fill="#415466">OpenSolids · Preliminary estimates only</text></g></svg>'
    )
    return "\n".join(out) + "\n"


def cell(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


@lru_cache(maxsize=1)
def evidence_groups():
    db = osl.observations.bundled()
    records = defaultdict(list)
    for r in db.find():
        records[
            (r.condition.material, r.condition.route, r.pack_id, r.source_id)
        ].append(r)
    return records


def evidence_lines(family):
    from opensolids.canonical_catalog import AM_ROUTES

    refs = osl.search(family=family)
    obs = {k: v for k, v in evidence_groups().items() if k[0] == family}
    if not refs and not obs:
        return [
            "This formulation currently has estimate inputs only. No exact reference or specimen pack is assigned to it."
        ]
    lines = [
        (
            "These records cover the family across **all routes**. Check each condition before using it. "
            "Observations and review holds stay separate from reference calculations."
        )
    ]
    if refs:
        lines += [
            "",
            "Select a reference ID for temperatures, units and sources.",
            "",
            "| Reference ID and properties | Process and condition |",
            "| --- | --- |",
        ]
        for hit in refs:
            state = hit.state or "Unspecified"
            if hit.orientation and hit.orientation != "unknown":
                state += " · " + hit.orientation
            if hit.route in AM_ROUTES and not hit.state:
                state = hit.name
            lines.append(
                f"| [{hit.id}](../material_sources.md#record-{hit.id})<br>{', '.join(hit.property_coverage)} | "
                f"**{cell(hit.route)}** · {cell(state)} |"
            )
    if obs:
        lines += [
            "",
            "| Specimen source, route and pack | Results |",
            "| --- | ---: |",
        ]
        for (_, r, p, s), rows in sorted(obs.items()):
            pack = (
                f"[`{p}`](../../docs/thermomechanical_observations.md)"
                if p == "thermomechanical"
                else f"[`{p}`](../../docs/low_temperature.md)"
                if p == "low-temperature"
                else f"`{p}`"
            )
            lines.append(
                f"| [{s}]({rows[0].source.url}) · {r} · {pack} | {len(rows)} ({sum(row.held for row in rows)} held) |"
            )
    lines += ["", "```python", "import opensolids as osl"]
    if refs:
        lines += [
            "",
            f'record = "{refs[0].id}"',
            "data = osl.describe(record)",
            'print(list(data["properties"]))',
        ]
    if obs:
        lines += [
            "",
            "tests = osl.observations.bundled()",
            "groups = tests.discover(",
            f'    material="{family}"',
            ")",
            "print(len(groups))",
        ]
    return [*lines, "```"]


def page(data, chart, neighbors):
    name = data["name"]
    slug_id = data["slug"]
    process = SECTIONS[data["process"]]
    tile = TILES[data["surface"]]
    previous, following = neighbors
    jump = "[Plots](#temperature-plots) · " if chart else ""
    related_links = " · ".join(
        f"[{other}]({slug(other)}.md)" for other in data["related"]
    )
    T = data["initial_K"]
    sample = data["samples"][kelvin_text(T)]
    key = next(iter(sample))
    series = data["series"]
    value, index, method, _ = sample[key]
    selected = series[index]
    label, unit, symbol = UNITS[key]
    display = (
        "" if unit == osl.get(name).estimate(key, T).units else f', units="{unit}"'
    )
    call = f'metal = osl.get("{name}")'
    if len(call) > 36:
        call = f'alloy = "{name}"\nmetal = osl.get(alloy)'
    lookup = f'reading = metal.estimate("{key}", {kelvin_text(T)}{display})'
    if len(lookup) > 37:
        lookup = f'reading = metal.estimate(\n    "{key}", {kelvin_text(T)}{display}\n)'
    top = [
        library_nav(),
        "",
        f"# {name}",
        "",
        f'<img align="right" width="27%" src="../../docs/assets/materials/{tile}.jpg" alt="">',
        "",
        f"**[{process}](README.md#{anchor(process)})** · {summary(data)}",
        "",
        data["description"],
        "",
        f"[Python](#use-in-python) · {jump}[Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)",
        "",
    ]
    if related_links:
        top += [f"**Related profiles**  {related_links}", ""]
    examples = {
        "GRCop-42 AM": ("grcop-diffusivity", "Compare five build groups"),
        "GRCop-84 AM": ("grcop-diffusivity", "Compare five build groups"),
        "SS316L AM": ("316l-diffusivity", "Inspect all nine flash readings"),
        "Inconel 625 AM": ("inconel-625-by-process", "Compare deposition routes"),
        "Inconel 625": ("inconel-625-by-process", "Compare deposition routes"),
        "AlSi10Mg AM": ("alsi10mg-yield-strength", "Compare build orientations"),
        "CuCrZr AM": ("printed-cucrzr", "Compare four LPBF conditions"),
        **{
            v.name: ("printed-cucrzr", "Compare four LPBF conditions")
            for v in ENTRIES
            if v.variant_of == "CuCrZr AM"
        },
        "CuCrZr": ("cucrzr-in-the-cold", "Compare conventional treatments"),
        "Inconel 718": (
            "inconel-718-at-low-temperatures",
            "Compare cold conductivity sources",
        ),
        "Inconel 718 AM": (
            "printed-inconel-718",
            "See cold conductivity, heat capacity and strain",
        ),
        "Inconel 718 LPBF aged": (
            "printed-inconel-718",
            "Compare all three tests at 77 K",
        ),
        "Inconel 718 as-deposited": (
            "inconel-718-thermal-properties",
            "Plot a temperature sweep",
        ),
    }
    if name in examples:
        destination, text = examples[name]
        top += [f"**Example**  [{text}](../../examples/plots.md#{destination})", ""]

    top += [
        "## Use in Python",
        "",
        f"{label} at {kelvin_text(T)} K · **{displayed(selected, value)} {symbol}** · {basis_for(selected, method)} · {source_link(data, index, here=True)}",
        "",
        "```python",
        "import opensolids as osl",
        "",
        call,
        lookup,
        "print(reading.value, reading.units)",
        "print(reading.source.url)",
        *(["print(reading.proxy)"] if selected["proxy"] else []),
        "```",
        "",
        (
            f"Use `metal.at({kelvin_text(T)})` for all available estimates in SI units. "
            "[Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)"
        ),
        "",
        f"## Estimates at {T - 273.15:g} °C",
        "",
        "| Property, basis and source | Value |",
        "| --- | ---: |",
    ]
    for k, (value, i, method, _) in sample.items():
        s = series[i]
        unit = UNITS[k][2]
        reading = f"{displayed(s, value)} {unit}".rstrip()
        top.append(
            f"| **{property_link(k)}** `{k}`<br>{basis_for(s, method)} · {source_link(data, i, here=True)} | {reading} |"
        )
    top += [
        "",
        (
            "Select a property to compare profiles or a source to check the condition. "
            "The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. "
            "Values are for preliminary comparison only. No design allowables are provided."
        ),
        "",
    ]
    if chart:
        top += [
            "## Temperature plots",
            "",
            f"![{name} property inputs by temperature, with source numbers](plots/{slug_id}.svg)",
            "",
            (
                "Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. "
                "Dashed lines indicate proxies. The plot includes alternatives where sources overlap. "
                "Use `estimate` to see which one supplies a particular value."
            ),
            "",
        ]
    else:
        top += [
            "This profile only has nominal room values. There are no numerical test temperatures to plot.",
            "",
        ]
    top += [
        "## Sources and conditions",
        "",
        (
            f'Use the linked source ID to keep one dataset, for example `metal.estimate("{key}", {kelvin_text(T)}, '
            f'source="{series[sample[key][1]]["source"]["identifier"]}")`. Outside its support the call raises `NoEstimateError`.'
        ),
        "",
        "| Dataset and temperature | Material, process and source |",
        "| --- | --- |",
    ]
    for i, s in enumerate(series):
        src = s["source"]
        label = src["identifier"]
        scope = s["support"]
        # Show the exact native span in the reader-facing table. Fahrenheit
        # setpoints can become long repeating decimals on the Kelvin scale.
        original = s["original_temperatures"]
        if (
            original
            and s["method"] == "linear"
            and all(u == "degF" for _, u in original)
        ):
            _, separator, ambient = scope.partition(", ")
            scope = f"{original[0][0]:g}–{original[-1][0]:g} °F" + separator + ambient
        if s["reference_K"] is not None:
            scope += f" from {s['reference_K']:g} K"
        prefix = "**Proxy** · " if s["proxy"] else ""
        top.append(
            f'| <a name="s{i + 1:02d}"></a>**S{i + 1:02d}** · `{s["key"]}`<br>{scope} | '
            f"{prefix}{src['material']} · {src['route']} · [{label}]({src['url']})<br>{cell(src['condition'])} |"
        )
    top += ["", "### How to read the sources", ""]
    notes = defaultdict(list)
    for i, s in enumerate(series):
        src = s["source"]
        basis = ", ".join(dict.fromkeys(b.replace("_", " ") for b in s["input_basis"]))
        method = src["test_method"].replace("_", " ")
        info = (
            " · ".join(
                filter(None, (basis.capitalize(), method, src["locator"]))
            ).rstrip(".")
            + "."
        )
        notes_text = src["notes"].replace("\n", " ")
        detail = " ".join(filter(None, (info, notes_text, s["proxy"])))
        if s["method"] == "handbook":
            detail += f" The fit returns `{s['unit']}` using coefficients `{list(s['coefficients'])}`."
        notes[detail].append(f"S{i + 1:02d}")
    top.extend(f"- **{', '.join(ids)}**  {text}" for text, ids in notes.items())
    top += [
        "",
        "## Exact records and observations",
        "",
        *evidence_lines(data["family"]),
        "",
        f"[← {previous['name']}]({previous['slug']}.md) · [All materials](README.md) · [{following['name']} →]({following['slug']}.md)",
        "",
        f"[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids {osl.__version__} · `{data['revision'][:16]}`",
    ]
    return "\n".join(top) + "\n"


def variants(data):
    return [p for p in interactive()["profiles"] if p["variant_of"] == data["name"]]


def cards(entries):
    """Keep the image strips aligned even when one grade has more treatments."""
    items = []
    for p in entries:
        target = p["slug"] + ".md"
        tile = TILES[p["surface"]]
        name = p["name"]
        count = len({s["key"] for s in p["series"] if s["points"]})
        charts = (
            f"[{count}\u00a0{'plot' if count == 1 else 'plots'}]({target}#temperature-plots) · "
            if count
            else ""
        )
        sources = len({s["source"]["url"] for s in p["series"]})
        links = [
            f"[{v['name'].removeprefix(name.removesuffix(' AM') + ' ')}]({v['slug']}.md)"
            for v in variants(p)
        ]
        more = "<br>" + " · ".join(links) if links else ""
        items.append(
            (
                f"[![Open {name} plots and sources](../../docs/assets/materials/{tile}.jpg)]({target})",
                f"**[{name}]({target})**<br>{charts}[{sources} {'source' if sources == 1 else 'sources'}]({target}#sources-and-conditions){more}",
            )
        )
    rows = []
    for pos in range(0, len(items), 3):
        for cells in zip(*items[pos : pos + 3], strict=True):
            rows.append("| " + " | ".join(cells) + " |")
    rows.insert(1, "| :---: | :---: | :---: |")
    return rows


def index():
    out = [
        "[![OpenSolids · Materials field guide](../../docs/assets/brand/opensolids.svg)](../../README.md)",
        "",
        "# Material library",
        "",
        (
            "[Additive](#additive-manufacturing) · [Conventional](#conventional) · "
            "[By property](properties.md) · [More metals](#more-metals-with-exact-records) · "
            "[Exact records](../material_sources.md)"
        ),
        "",
        (
            "Pick a metal to get a Python example, or choose a treatment under its name. "
            "The counts link to plots and sources. [Install OpenSolids](../../README.md#quick-start) · "
            "[Python guide](../../docs/profiles.md) · [Worked plots](../../examples/plots.md)"
        ),
        "",
        (
            "These are preliminary estimates. **Proxy** marks a borrowed input. "
            "The [surface illustrations](../../docs/assets/materials/README.md) are for navigation only."
        ),
        "",
    ]
    for category, title in SECTIONS.items():
        if category == "stock":
            # Preserve incoming links from earlier versions of the field guide.
            out += ['<a name="stock-and-machined"></a>', ""]
        out += [
            f"## {title}",
            "",
            *(
                [
                    (
                        'Use `osl.profiles(process="conventional")`. This group includes wrought products, alloy models and records without a stated route. '
                        "Check each source for the actual manufacturing history. [How to filter](../../docs/profiles.md#pick-the-level-of-detail)"
                    ),
                    "",
                ]
                if category == "stock"
                else []
            ),
            *cards(
                [
                    p
                    for p in interactive()["profiles"]
                    if p["process"] == category and not p["variant_of"]
                ]
            ),
            "",
            "[↑ Material library](#material-library) · [Compare properties](properties.md) · [Coverage by alloy](../../docs/coverage.md)",
            "",
        ]
    out += [
        "## More metals with exact records",
        "",
        (
            "These materials have individual tests or equations. Open a link for the exact temperatures and units. "
            "Use `osl.search` to choose a condition."
        ),
        "",
        "| Material | Routes | Keys |",
        "| --- | --- | --- |",
    ]
    for entry in reference_only():
        name = entry["family"]
        rows = entry["records"]
        label = anchor(name)
        routes = sorted({r["process_variant"] or r["route"] for r in rows})
        props = sorted({p for r in rows for p in r["properties"]})
        out.append(
            f"| [{name}](../material_sources.md#{label}) | {', '.join(routes)} | {', '.join(props)} |"
        )
    out += [
        "",
        "```python",
        "import opensolids as osl",
        "",
        "matches = osl.search(",
        '    "Haynes 230", route="LPBF"',
        ")",
        "for item in matches:",
        "    data = osl.describe(item.id)",
        '    keys = list(data["properties"])',
        "    print(item.id, keys)",
        "```",
        "",
    ]

    out += [
        "## Exact lookups",
        "",
        (
            "Use [the reference index](../material_sources.md) to look up an individual condition. "
            "The [observation guide](../../docs/observations.md) covers individual specimens, uncertainty and review holds. "
            "The [priority matrix](../priority_coverage.csv) counts only the separate reference and observation records."
        ),
        "",
    ]
    out += [
        library_nav(),
        "",
        "[Profile guide](../../docs/profiles.md) · [JSON](../profiles.json) · [Offline plots](../README.md#browse-the-field-guide)",
        "",
    ]
    return "\n".join(out)


def property_index(profiles):
    """Compare one temperature only. Other temperatures stay discoverable as gaps."""
    out = [
        library_nav(),
        "",
        "# Browse by property",
        "",
        (
            "[Python guide](../../docs/profiles.md) · [Units](../../docs/profiles.md#know-the-units) · "
            "[Source selection](../../docs/profiles.md#how-values-are-selected) · [Coverage by alloy](../../docs/coverage.md)"
        ),
        "",
        (
            "Pick a property to compare preliminary estimates at **25 °C (298.15 K)**. "
            "Open a profile for plots or select the source number for the exact inputs. "
            "A dash leaves the 25 °C value blank and points to the nearest available preview."
        ),
        "",
        (
            "A **proxy** borrows a condition or model. Nearby and nominal room values use the "
            "20 to 30 °C window. Grades and methods can differ, and equal values may share an input. "
            "These estimates provide no design allowables."
        ),
        "",
    ]
    for group, keys in PROPERTY_GROUPS.items():
        out += [
            f"**{group}**  " + " · ".join(property_link(k, here=True) for k in keys),
            "",
        ]
    for keys in PROPERTY_GROUPS.values():
        for key in keys:
            label, _, symbol = UNITS[key]
            unit = symbol or "dimensionless"
            out += [
                f"## {label}",
                "",
                f"`{key}` · {unit} · [↑ All properties](#browse-by-property)",
                "",
                "| 25 °C | Profile, basis and source |",
                "| ---: | --- |",
            ]
            for p in profiles:
                if key not in p["properties"]:
                    continue
                row = p["samples"].get(kelvin_text(DEFAULT_K), {}).get(key)
                name = f"[{p['name']}]({p['slug']}.md)"
                if row:
                    value, i, method, _ = row
                    basis = basis_for(p["series"][i], method)
                    out.append(
                        f"| {displayed(p['series'][i], value)} | **{name}** · {basis} · {source_link(p, i)} |"
                    )
                else:
                    nearest = min(
                        (t for t, samples in p["samples"].items() if key in samples),
                        key=lambda t: abs(float(t) - DEFAULT_K),
                    )
                    _, i, _, _ = p["samples"][nearest][key]
                    proxy = "**Proxy** · " if p["series"][i]["proxy"] else ""
                    out.append(
                        f"| — | **{name}** · {proxy}Preview at {float(nearest) - 273.15:g} °C · {source_link(p, i)} · [Plots]({p['slug']}.md#temperature-plots) |"
                    )
            out += [""]
    return "\n".join([*out, library_nav(), ""])


def files():
    table = export()
    yield (
        DEST.with_suffix(".json"),
        json.dumps(table, allow_nan=False, ensure_ascii=False, indent=2) + "\n",
    )
    yield BRAND / "stripes.svg", stripe_icon()
    yield BRAND.parent / "plots/718-conductivity.svg", conductivity_plate()
    yield BRAND.parent / "plots/cucrzr-treatments.svg", treatment_plate()
    yield from guide_plots.files(ROOT)
    yield DEST / "README.md", index()
    # Follow the visible card order and keep each treatment beside its parent.
    ordered = [
        p
        for parent in interactive()["profiles"]
        if not parent["variant_of"]
        for p in [parent, *variants(parent)]
    ]
    yield DEST / "properties.md", property_index(ordered)
    for number, data in enumerate(ordered):
        neighbors = (ordered[number - 1], ordered[(number + 1) % len(ordered)])
        slug_id = data["slug"]
        chart = figure(data)
        if chart:
            yield DEST / "plots" / f"{slug_id}.svg", chart
        yield DEST / f"{slug_id}.md", page(data, chart, neighbors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    total = 0
    for dest, content in files():
        raw = content.encode("utf-8")
        if args.check:
            if not dest.exists() or dest.read_bytes() != raw:
                raise ValueError(f"Stale profile asset {dest.relative_to(ROOT)}")
        else:
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(raw)
        total += 1
    print(f"Verified {total} profile pages, plots and indexes")


if __name__ == "__main__":
    main()
