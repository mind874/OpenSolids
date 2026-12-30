"""Build the GitHub material pages, plot data, offline browser previews and machine index."""

from __future__ import annotations

import argparse
import html
import json
import math
from collections import defaultdict
from functools import cache, lru_cache
from pathlib import Path

import numpy as np

import opensolids as osl
from opensolids._explorer import slug
from opensolids._profiles import _ROUTES, ENTRIES, _handbook
from opensolids._profiles._series import DEFAULT_K, ROOM, celsius
from opensolids.units import convert_values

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
        "support": "Only linear series interpolate. Point series require exact setpoints. "
        "For equations use the installed fit in material_ids. For polynomial series evaluate "
        "sum(c[i]*T**i) with coefficients in ascending order and T in K. "
        "For handbook fits, use the coefficients with the expression in source.notes, or call estimate. "
        "For all three fit types the two temperatures are closed limits. "
        "No strength interpolation. An empty temperatures list denotes an assumed room value.",
        "source_selection": "Pass the exact series source.identifier as source= to a property call or estimate. The property and source must match one dataset. No fallback.",
        "profile_names": "Use get(name) with the profile name. Stock is the default when an alias exists in both branches.",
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
    special = {
        *ROOM,
        DEFAULT_K,
        77,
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
    return sorted(knots | special | set(hot))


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
    data["initial_K"] = DEFAULT_K if "298.15" in snap else float(next(iter(snap)))
    return data


@lru_cache(maxsize=1)
def interactive():
    return {
        "profiles": [preview(e) for e in ENTRIES],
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
        f'<rect width="{width}" height="{height}" rx="12" fill="#f4f7f7"/>',
        '<g font-family="system-ui,sans-serif" fill="#123341">',
        f'<text x="26" y="36" font-size="23" font-weight="700">{esc(data["name"])}</text>',
        '<text x="26" y="63" fill="#486372" font-size="14">Estimate inputs by temperature · Each number identifies a source below</text>',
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
                '<rect x="13" y="1" width="534" height="280" rx="9" fill="white" stroke="#dce6e8"/>',
                f'<text x="32" y="33" font-size="17" font-weight="600">{esc(display)}</text>',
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
        out.append(
            '<text x="517" y="267" text-anchor="end" font-size="13" fill="#476573">Temperature (K)</text>'
        )
        for j, s in enumerate(group):
            color = (
                ("#a65315", "#844c91", "#8f372b")[j % 3]
                if s["proxy"]
                else ("#00756c", "#315999", "#7b5592")[j % 3]
            )
            dash = ' stroke-dasharray="7 4"' if s["proxy"] else ""
            pts = s["points"]
            if s["method"] in ("linear", "equation", "polynomial", "handbook"):
                path = " ".join(
                    ("M" if i == 0 or i in s["breaks"] else "L")
                    + f"{sx(px):.2f} {sy(py):.2f}"
                    for i, (px, py) in enumerate(pts)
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
            label = f"{s['number'] + 1:02d}" + (" proxy" if s["proxy"] else "")
            out.append(
                f'<path d="M{lx} 263h24" stroke="{color}" stroke-width="3"{dash}/><text x="{lx + 30}" y="267" font-size="13" fill="{color}" font-weight="600">{label}</text>'
            )
        out.append("</g>")
    out.append(
        f'<text x="26" y="{height - 18}" font-size="14" fill="#466371">OpenSolids · See the table for nominal values and sources.</text></g></svg>'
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
            "| Reference ID | Process | Condition | Properties |",
            "| --- | --- | --- | --- |",
        ]
        for hit in refs:
            state = hit.state or "Unspecified"
            if hit.orientation and hit.orientation != "unknown":
                state += " · " + hit.orientation
            if hit.route in AM_ROUTES and not hit.state:
                state = hit.name
            lines.append(
                f"| `{hit.id}` | {cell(hit.route)} | {cell(state)} | {', '.join(hit.property_coverage)} |"
            )
    if obs:
        lines += [
            "",
            "| Specimen source | Route | Pack | Results | Held |",
            "| --- | --- | --- | ---: | ---: |",
        ]
        for (_, r, p, s), rows in sorted(obs.items()):
            lines.append(
                f"| [{s}]({rows[0].source.url}) | {r} | `{p}` | {len(rows)} | {sum(row.held for row in rows)} |"
            )
    lines += ["", "```python", "import opensolids as osl"]
    if refs:
        lines += [f'print(osl.describe("{refs[0].id}")["properties"].keys())']
    if obs:
        lines += [
            f'groups = osl.observations.bundled().discover(material="{family}")',
            "print(len(groups))",
        ]
    return [*lines, "```"]


def page(data, chart):
    name = data["name"]
    slug_id = data["slug"]
    process = (
        "Additive manufacturing" if data["process"] == "AM" else "Stock and machined"
    )
    related_links = " · ".join(
        f"[{other}]({slug(other)}.md)" for other in data["related"]
    )
    T = data["initial_K"]
    sample = data["samples"][kelvin_text(T)]
    key = next(iter(sample))
    series = data["series"]
    top = [
        f"[All materials](README.md) / {process} · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)",
        "",
        f"# {name}",
        "",
        data["description"],
        "",
    ]
    if related_links:
        top += [f"**Related profiles**  {related_links}", ""]
    top += [
        "```python",
        "import opensolids as osl",
        "",
        f'metal = osl.get("{name}")',
        f"print(metal.at({kelvin_text(T)}))",
        f'print(metal.estimate("{key}", {kelvin_text(T)}).source)',
        "```",
        "",
        f"## Estimates at {T - 273.15:g} °C",
        "",
        "| Property | Value | Basis | Source |",
        "| --- | ---: | --- | --- |",
    ]
    for k, (value, i, method, _) in sample.items():
        s = series[i]
        label, _, unit = UNITS[k]
        basis = {
            "ambient": "nearby room value",
            "nominal": "nominal room value",
            "point": "source point",
            "linear": "linear estimate",
            "equation": "equation",
            "polynomial": "published fit",
            "handbook": "handbook fit",
        }[method]
        if s["proxy"]:
            basis = "**Proxy** · " + basis
        src = s["source"]
        top.append(
            f"| {label} (`{k}`) | {value:.5g} {unit} | {basis} | {i + 1:02d} · {src['material']} · {src['route']} |"
        )
    top += [
        "",
        (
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
    top += [
        "## Sources and conditions",
        "",
        (
            f'Use an ID in the last column to keep one dataset, for example `metal.estimate("{key}", {kelvin_text(T)}, '
            f'source="{series[sample[key][1]]["source"]["identifier"]}")`. Outside its support the call raises `NoEstimateError`.'
        ),
        "",
        "| No. | Key | Support | Material and process | Source and condition |",
        "| ---: | --- | --- | --- | --- |",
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
            f"| {i + 1:02d} | `{s['key']}` | {scope} | {src['material']} · {src['route']} | {prefix}[{label}]({src['url']}) · {cell(src['condition'])} |"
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
        notes[detail].append(f"{i + 1:02d}")
    top.extend(f"- **{', '.join(ids)}**  {text}" for text, ids in notes.items())
    top += [
        "",
        "## Exact records and observations",
        "",
        *evidence_lines(data["family"]),
        "",
        f"[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids {osl.__version__} · `{data['revision'][:16]}`",
    ]
    return "\n".join(top) + "\n"


def cards(entries, prefix, asset):
    items = []
    for e in entries:
        target = f"{prefix}{slug(e.name)}.md"
        tile = TILES[e.surface]
        items.append(
            f"[![Open {e.name} plots and sources]({asset}{tile}.jpg)]({target})<br>**[{e.name}]({target})**"
        )
    return [
        "| " + " | ".join(items[:3]) + " |",
        "| :--- | :--- | :--- |",
        *["| " + " | ".join(items[i : i + 3]) + " |" for i in range(3, len(items), 3)],
    ]


def index():
    out = [
        "# Material library",
        "",
        (
            "Open a material to see its temperature plots, original sources and Python examples. "
            "The surface illustrations help you navigate. They do not identify tested specimens."
        ),
        "",
        "[Quickstart](../../README.md) · [Profile conventions](../../docs/profiles.md) · [JSON](../profiles.json) · [Offline explorer](../explorer.html)",
        "",
    ]
    for category in ("AM", "stock"):
        title = "Additive manufacturing" if category == "AM" else "Stock and machined"
        out += [
            f"## {title}",
            "",
            *cards(
                [e for e in ENTRIES if e.process == category and not e.variant_of],
                "",
                "../../docs/assets/materials/",
            ),
            "",
        ]
        variants = [e for e in ENTRIES if e.process == category and e.variant_of]
        if variants:
            out += [
                "**Single-condition profiles**  "
                + " · ".join(f"[{e.name}]({slug(e.name)}.md)" for e in variants),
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
        "| Material | Processes | Properties |",
        "| --- | --- | --- |",
    ]
    for entry in reference_only():
        name = entry["family"]
        rows = entry["records"]
        label = name.lower().replace(",", "").replace(" ", "-")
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
        'for match in osl.search("Haynes 230", route="LPBF"):',
        '    print(match.id, osl.describe(match.id)["properties"].keys())',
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
    return "\n".join(out)


def files():
    table = export()
    yield (
        DEST.with_suffix(".json"),
        json.dumps(table, allow_nan=False, ensure_ascii=False, indent=2) + "\n",
    )
    yield DEST / "README.md", index()
    for data in interactive()["profiles"]:
        slug_id = data["slug"]
        chart = figure(data)
        if chart:
            yield DEST / "plots" / f"{slug_id}.svg", chart
        yield DEST / f"{slug_id}.md", page(data, chart)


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
