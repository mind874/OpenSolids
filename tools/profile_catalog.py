"""Build the GitHub material pages, plot data, offline browser previews and machine index."""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import math
from collections import defaultdict
from functools import cache
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

import opensolids as osl
from opensolids._conditions._coverage import _EXTERNAL, ANALYSES, DEFAULT_PROPERTIES
from opensolids._conditions._select import aliases
from opensolids._explorer import slug
from opensolids._profiles import ENTRIES
from opensolids._profiles._series import UNITS as SI
from opensolids._temperature import coordinate
from opensolids.units import conversion_factor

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
    "rho_corrected": ("Density, expansion-corrected", "kg/m^3", "kg/m³"),
    "diffusivity": ("Thermal diffusivity", "mm^2/s", "mm²/s"),
    "E": ("Young’s modulus", "GPa", "GPa"),
    "E_dynamic": ("Dynamic modulus", "GPa", "GPa"),
    "E_unspecified": ("Young’s modulus, method unknown", "GPa", "GPa"),
    "G_unspecified": ("Shear modulus, method unknown", "GPa", "GPa"),
    "nu_unspecified": ("Poisson’s ratio, method unknown", "1", ""),
    "nu": ("Poisson’s ratio", "1", ""),
    "nu_dynamic": ("Dynamic Poisson’s ratio", "1", ""),
    "alpha": ("Expansion derivative", "ppm/K", "ppm/K"),
    "alpha_mean": ("Mean expansion", "ppm/K", "ppm/K"),
    "alpha_model": ("Expansion input", "ppm/K", "ppm/K"),
    "eps_th": ("Thermal strain", "ppm", "µm/m"),
    "sigma_y": ("Yield strength", "MPa", "MPa"),
    "sigma_uts": ("Ultimate tensile strength", "MPa", "MPa"),
}
UNITS.update(
    {
        "G": ("Shear modulus", "GPa", "GPa"),
        "K": ("Bulk modulus", "GPa", "GPa"),
        "G_dynamic": ("Dynamic shear modulus", "GPa", "GPa"),
        "K_dynamic": ("Dynamic bulk modulus", "GPa", "GPa"),
        "M_dynamic": ("Dynamic longitudinal modulus", "GPa", "GPa"),
        "porosity": ("Porosity", "%", "%"),
        "relative_density": ("Relative density", "%", "%"),
        **{
            f"C{ij}_dynamic": (f"Dynamic stiffness C{ij}", "GPa", "GPa")
            for ij in (11, 13, 33, 44, 66)
        },
        "elongation": ("Elongation at fracture", "%", "%"),
        "reduction_of_area": ("Reduction of area", "%", "%"),
        "sigma_y_model": ("Initial model yield threshold", "MPa", "MPa"),
        "sigma_y_02": ("0.2% offset yield strength", "MPa", "MPa"),
        "stress_at_005": ("Stress at 0.5% total strain", "MPa", "MPa"),
        "uniform_elongation": ("Uniform elongation", "%", "%"),
        "fatigue_cycles": ("Reported fatigue count", "1", "cycles"),
        "fatigue_strength_2e6_50": (
            "Fatigue strength · 50% failure at 2M cycles",
            "MPa",
            "MPa",
        ),
        "sigma_y_loss": ("Yield loss vs. room temperature", "%", "%"),
        "sigma_uts_loss": ("Ultimate strength loss vs. room temperature", "%", "%"),
        "hollomon_n": ("Hollomon hardening exponent", "1", ""),
        "brinell_hardness": ("Brinell hardness", "1", "HB"),
        "rockwell_b": ("Rockwell B hardness", "1", "HRB"),
        "rockwell_c": ("Rockwell C hardness", "1", "HRC"),
        "roughness_Ra": ("Surface roughness Ra", "micrometer", "µm"),
        "vickers_hardness": ("Vickers hardness", "MPa", "MPa"),
        "compressive_yield": ("Compressive yield strength", "MPa", "MPa"),
        "shear_strength": ("Shear strength", "MPa", "MPa"),
        "J_Ic": ("Fracture initiation, J_Ic", "kJ/m^2", "kJ/m²"),
        "fracture_toughness": ("Fracture toughness", "MPa*m^0.5", "MPa·√m"),
        "electrical_conductivity": ("Electrical conductivity", "MS/m", "MS/m"),
        "electrical_resistivity": ("Electrical resistivity", "microohm*m", "µΩ·m"),
        "lorenz_number": ("Lorenz number", "V^2/K^2", "V²/K²"),
        "emissivity": ("Total hemispherical emissivity", "1", ""),
        "emissivity_ir": ("Effective infrared emissivity", "1", ""),
        "tmf_cycles": ("Thermomechanical fatigue", "1", "cycles"),
        "latent_heat": ("Latent heat of fusion", "J/kg", "J/kg"),
        "enthalpy": ("Specific enthalpy", "J/kg", "J/kg"),
        "joint_k": ("Bonded coupon conductivity", "W/(m*K)", "W/(m·K)"),
        "E_compression": ("Compressive modulus", "GPa", "GPa"),
        "joint_E_compression": ("Bonded coupon compressive modulus", "GPa", "GPa"),
        "joint_compressive_yield": ("Bonded coupon compressive yield", "MPa", "MPa"),
        "joint_shear": ("Joint shear strength", "MPa", "MPa"),
        "joint_yield_02": ("Joint 0.2% offset yield strength", "MPa", "MPa"),
        "joint_elongation": ("Joint elongation at fracture", "%", "%"),
        "joint_reduction_of_area": ("Joint reduction of area", "%", "%"),
        "joint_uts": ("Bonded coupon tensile strength", "MPa", "MPa"),
        "contact_conductance": ("Thermal contact conductance", "W/m^2/K", "W/(m²·K)"),
        "contact_resistance": ("Thermal contact resistance", "m^2*K/W", "m²·K/W"),
    }
)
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
    name = "ref:in718-lpbf-as-deposited"
    (series,) = (s for s in osl.get(name).datasets if s.key == "k")
    points = list(zip(series.temperatures, series.values, strict=True))
    t = 473.15
    sample = osl.get(name).estimate("k", t)
    if (
        series.method != "linear"
        or series.breakpoints_K
        or series.proxy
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


ORDER = (
    "CuCrZr",
    "IN718",
    "GRCop-42",
    "GRCop-84",
    "SS316L",
    "IN625",
    "AlSi10Mg",
    "Al6061",
    "A6061-RAM2",
    "C10100",
    "C11000",
    "SS316",
)
TILE = {
    "CuCrZr": (0, 15),
    "IN718": (1, 16),
    "Al6061": (2, 8),
    "Al5083": (2, 8),
    "A6061-RAM2": (3, 11),
    "GRCop-42": (4, 9),
    "AlSi10Mg": (5, 11),
    "SS316L": (6, 10),
    "IN625": (7, 17),
    "GRCop-84": (12, 13),
    "SS316": (6, 14),
    "C10100": (4, 9),
    "C11000": (0, 15),
    "OFHC": (4, 13),
    "SRM 736": (0, 9),
    "Cu-ETP": (0, 15),
    "Cu-HCP": (4, 15),
}
KEYS = (*UNITS, *sorted(_EXTERNAL))
WINDOW = (80, 900)


def artwork_index(c):
    return TILE.get(c.alloy, (6, 10) if c.family == "Steel" else (1, 17))[
        int(c.process != "AM")
    ]


def order(grade):
    return (ORDER.index(grade) if grade in ORDER else len(ORDER), grade)


def compact(value):
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


@cache
def reports():
    return {c.id: osl.get(c.id).check_coverage(WINDOW, KEYS) for c in osl.conditions()}


@cache
def snapshots():
    return {c.id: osl.get(c.id).snapshot() for c in osl.conditions()}


def export():
    """One entry per material selection, including entries without numerical data."""
    from opensolids._conditions._pin import CATALOG_SHA256

    return {
        "schema": "opensolids.catalog/1",
        "version": osl.__version__,
        "catalog_sha256": CATALOG_SHA256,
        "profiles": list(snapshots().values()),
        "units": dict(SI),
        "analyses": dict(ANALYSES),
    }


def search_index():
    """Whole-grade and compound selectors for the offline browser, from Python's rules."""
    from opensolids._conditions._select import _index, _matches, _state

    exact, grades, routes, states = _index()
    ids = osl.conditions()
    return {
        "exact": {k: sorted(v) for k, v in exact.items()},
        "grades": grades,
        "routes": routes,
        "states": states,
        "families": {
            word: [c.id for c in osl.conditions(word)]
            for word in (
                "copper",
                "nickel",
                "steel",
                "aluminum",
                "aluminium",
                "etp",
                "etpcopper",
            )
        },
        "processes": {
            v: [c.id for c in ids if _matches(v, c)]
            for v in sorted(set(routes.values()))
        },
        "treatments": {
            v: [c.id for c in ids if _state(c, v)] for v in sorted(set(states.values()))
        },
    }


def interactive():
    """Use the same snapshot and preserve its exact JSON spelling for offline restoration."""
    if set(UNITS) != set(SI):
        raise ValueError("Review units and labels for new properties")
    identifiers = {}
    coordinate_map = {}
    originals = {}
    routes = {}
    factors = {}
    tensors = {}
    for c in osl.conditions():
        m = osl.get(c.id)
        identifiers[c.id] = slug(c.id)
        routes[c.alloy] = aliases(c.alloy)
        if "C11_dynamic" in c.nominal_properties:
            tensor = m.dynamic_stiffness()
            tensors[c.id] = {
                "matrix": tensor.matrix.tolist(),
                "axis": tensor.axis_3,
                # LAPACK backends can disagree in the last bit of an inverse.
                # Apply the same precision as other previews. Keep Cij and
                # the numerical API at their original precision.
                "young": [
                    tidy(value)
                    for value in tensor.young([[0, 0, 1], [1, 0, 1], [1, 0, 0]])
                ],
            }
        for d in m.datasets:
            factors.setdefault(d.key, {})[d.unit] = conversion_factor(d.unit, SI[d.key])
            for t in (*d.temperatures, *d.breakpoints_K):
                coordinate_map[str(float(t))] = [
                    t,
                    coordinate(t, "degree_Celsius"),
                    coordinate(t, "degree_Fahrenheit"),
                ]
            if d.original_temperatures:
                originals[d.dataset_hash] = [
                    [
                        t,
                        coordinate(t, "degree_Celsius", x, u),
                        coordinate(t, "degree_Fahrenheit", x, u),
                    ]
                    for t, (x, u) in zip(
                        d.temperatures, d.original_temperatures, strict=True
                    )
                ]
    if len(set(identifiers.values())) != len(identifiers):
        raise ValueError("Ambiguous links in material catalog")
    return {
        "search": search_index(),
        "grades": sorted(routes, key=order),
        "aliases": routes,
        "slugs": identifiers,
        "units": UNITS,
        "snapshots": [compact(snapshot) for snapshot in snapshots().values()],
        "textures": {c.id: artwork_index(c) for c in osl.conditions()},
        "factors": factors,
        "tensors": tensors,
        "coordinates": list(coordinate_map.values()),
        "originals": originals,
        "legacy": {slug(e.name): e.name for e in ENTRIES},
        "si": dict(SI),
        "scale": {
            k: conversion_factor(SI[k], unit) for k, (_, unit, _) in UNITS.items()
        },
        "keys": KEYS,
        "defaultProperties": DEFAULT_PROPERTIES,
        "analyses": dict(ANALYSES),
        "limitations": next(iter(reports().values()))["limitations"],
    }


def matrix():
    """Full property matrix in long format, with exact holes, point sets and joins."""
    for c in osl.conditions():
        report = reports()[c.id]
        nominal = {
            k
            for d in osl.get(c.id).datasets
            if not d.temperatures
            for k in d.selection_keys
        }
        for key, p in report["properties"].items():
            yield {
                "condition_id": c.id,
                "family": c.family,
                "alloy": c.alloy,
                "route": c.route,
                "treatment": c.treatment,
                "orientation": c.orientation,
                "kind": c.kind,
                "property": key,
                "unit": p["units"] or "",
                "min_K": WINDOW[0],
                "max_K": WINDOW[1],
                "status": p["status"],
                "basis": "|".join(p["basis"]),
                "simulation_input": int(p["simulation_input"]),
                "reasons": "|".join(p["reasons"]),
                "full_intervals_K": compact(p["full_domain"]["intervals_K"]),
                "all_points_K": compact(p["full_domain"]["points_K"]),
                "missing_K": compact(p["missing_K"]),
                "internal_gaps_K": compact(p["internal_gaps_K"]),
                "discontinuities_K": compact(p["discontinuities_K"]),
                "sources": "|".join(p["sources"]),
                "nominal": int(key in nominal),
                "phase_events": compact(report["phase_events"]),
                "condition_revision": report["revision"],
            }


def sheet(items):
    data = iter(items)
    first = next(data)
    out = io.StringIO()
    writer = csv.DictWriter(out, list(first), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(data)
    return out.getvalue()


def grades():
    rows = defaultdict(list)
    for c in osl.conditions():
        rows[c.alloy].append(c)
    return {grade: rows[grade] for grade in sorted(rows, key=order)}


def link(grade):
    return slug(grade) + ".md"


def nav():
    return "[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)"


def index():
    lines = [
        nav(),
        "",
        "# Materials field guide",
        "",
        (
            "Choose an alloy, then a specific process and treatment. Each condition keeps its own sources and support. "
            "The textures are illustrations."
        ),
        "",
        "[Offline explorer](../../docs/explorer.md) · [All snapshots](../profiles.json) · [Dataset sources](../profile_sources.csv) · [Migration from 0.8.0](../../docs/migration/conditions.md)",
        "",
    ]
    for group in ("AM", "conventional", "other"):
        heading = {
            "AM": "Additive manufacturing",
            "conventional": "Conventional products",
            "other": "Joints, other routes, models and calculations",
        }[group]
        lines += ["## " + heading, ""]
        cards = []
        for grade, records in grades().items():
            typed = [
                r
                for r in records
                if (r.process if r.process in ("AM", "conventional") else "other")
                == group
            ]
            if not typed:
                continue
            first = typed[0]
            picture = f"../../docs/assets/materials/{TILES[artwork_index(first)]}.jpg"
            label = f"{grade} · {len(typed)} condition" + (
                "s" if len(typed) != 1 else ""
            )
            cards.append(
                f'<td width="33%" valign="top"><a href="{link(grade)}#{group.lower()}"><img src="{picture}" alt="" width="280"><br><strong>{label}</strong></a><br><sub>{sum(bool(r.properties) for r in typed)} with temperature data</sub></td>'
            )
        lines += (
            ["<table>"]
            + [
                "<tr>" + "".join(cards[i : i + 3]) + "</tr>"
                for i in range(0, len(cards), 3)
            ]
            + ["</table>", ""]
        )
    lines += [
        "## Use one condition",
        "",
        "```python",
        "import opensolids as osl",
        'm = osl.get("obs:lt-cucrzr-lpbf-da")',
        'print(m.estimate("k", 80))',
        'print(m.check_coverage((80, 293), ["k"])["status"])',
        "```",
        "",
        "A continuous interval supports interpolation or a published formula. A set of points supports only those temperatures. Nominal values have no assigned Kelvin temperature. No record establishes a design allowable.",
        "",
    ]
    return "\n".join(lines)


def span(d):
    if not d.temperatures:
        return "nominal"
    x = d.temperatures
    if d.method == "point":
        if len(x) > 5:
            return f"{len(x)} points · {x[0]} to {x[-1]} K · no interpolation"
        return ", ".join(map(str, x)) + " K"
    extra = (
        " · split at " + ", ".join(map(str, d.breakpoints_K)) + " K"
        if d.breakpoints_K
        else ""
    )
    return f"{x[0]}–{x[-1]} K · {d.method}" + extra


def cell(x):
    return html.escape(x).replace("|", "&#124;").replace("\n", " ")


def _sections(subset):
    """Use a short route index for large families, with separate links to repeated treatments."""
    if len(subset) < 10:
        return {"": subset}
    buckets = defaultdict(list)
    for c in subset:
        buckets[c.route].append(c)
    result = {}
    for route, rows in sorted(
        buckets.items(), key=lambda pair: (-len(pair[1]), pair[0])
    ):
        label = {
            "unknown": "Route unknown",
            "unspecified": "Route unspecified",
            "stock": "Stock product",
        }.get(route, route)
        if len(rows) < 12:
            result[label] = rows
            continue
        states = defaultdict(list)
        for c in rows:
            states[c.treatment].append(c)
        rest = []
        for state, items in sorted(states.items()):
            if len(items) < 4:
                rest.extend(items)
            else:
                name = state.replace("_", " ").replace("hip", "HIP")
                result[f"{label} · {name}"] = items
        if rest:
            result[label + (" · other conditions" if len(rest) < len(rows) else "")] = (
                rest
            )
    return result


def _record(c):
    m = osl.get(c.id)
    urls = defaultdict(list)
    for s in m.datasets:
        urls[s.source.identifier, s.source.url].append(s.key)
    for row in m.observations(include_held=True):
        if not any(row.source_id == k for k, url in urls):
            urls[row.source_id, row.source.url] = []
    for model in snapshots()[c.id].get("published_models", ()):
        if model["kind"] == "tensile_rate_fit":
            pub = model["publication"]
            urls[pub["source"], pub["url"]] = []
    links = []
    for (k, url), props in urls.items():
        label = (
            k
            if sum(source == k for source, _ in urls) == 1
            else f"{k} ({', '.join(props)})"
        )
        links.append(f"[{cell(label)}]({url})")
    src = " · ".join(links)
    details = " · ".join(
        dict.fromkeys(
            t
            for t in (
                c.route,
                c.state,
                c.orientation
                if c.orientation not in ("unknown", "unspecified")
                else "",
                f"surface {c.surface}"
                if c.surface and c.surface not in ("unknown", "unspecified")
                else "",
                c.form,
                c.manufacturer,
            )
            if t
        )
    )
    if c.kind in ("model", "fit", "calculated", "typical"):
        details = f"**{c.kind.capitalize()}** · " + details
    props = [
        f"`{d.key}` {span(d)}"
        + (
            " · simulation input"
            if d.origin.endswith("model") and c.kind != "model"
            else ""
        )
        + (" (0.2% offset)" if "sigma_y_02" in d.selection_keys else "")
        for d in m.datasets
    ]
    if c.limits:
        props.append(f"{len(c.limits)} supplier limits")
    if c.transitions:
        props.append(", ".join(t.event for t in c.transitions))
    extra = sorted(
        set(c.evidence_properties) - set(c.properties) - set(c.nominal_properties)
    )
    if extra and not c.id.startswith("study:ellis12-84-sheet-"):
        props.append("Observations · " + ", ".join(extra))
    data = snapshots()[c.id]
    for key, tests in data.get("tests", {}).items():
        name = {
            "stress_strain": "stress–strain",
            "creep": "creep / rupture",
            "fatigue": "fatigue",
        }[key]
        props.append(
            f"[{len(tests)} {name} test{'s' if len(tests) > 1 else ''}](../../docs/mechanics.md)"
        )
    for model in data.get("published_models", ()):
        if model["kind"] == "creep_rate_fit":
            t = model["publication"]["temperature_K"]
            props.append(
                f"[Rate fit · {t} K](../../docs/mechanics.md#published-cucrzr-rate-fits)"
            )
        elif model["kind"] == "tensile_rate_fit":
            pub = model["publication"]
            props.append(
                f"[Tensile rate fit · {pub['temperature_label']}](../../docs/mechanics.md#grcop-84-strain-rate-fits)"
            )
        elif model["kind"] == "tmf_fit":
            props.append(
                "[In-phase fit](../../docs/mechanics.md#in718-rupture-and-thermal-fatigue)"
            )
    if c.held:
        props.append(f"{c.held} held")
    anchor = slug(c.id)
    return f'| <a name="{anchor}"></a>`{c.id}`<br>{src} | {cell(details)} | {"<br>".join(props) or "Evidence only"} |'


def page(grade, records):
    groups = {k: [] for k in ("AM", "conventional", "other")}
    for c in records:
        groups[c.process if c.process in groups else "other"].append(c)
    labels = {"AM": "AM", "conventional": "Conventional", "other": "Other"}
    links = [
        f"[{labels[k]} · {len(rows)}](#{k.lower()})"
        for k, rows in groups.items()
        if rows
    ]
    parts = [
        nav(),
        "",
        "# " + grade,
        "",
        (
            f"{len(records)} {'distinct conditions' if len(records) != 1 else 'condition'}. Copy an ID into `osl.get(id)` or filter with `osl.conditions({grade!r})`. "
            "Nominal values have no temperature. Directions are listed when reported."
        ),
        "",
    ]
    featured = {
        "CuCrZr": "cucrzr-lpbf-cold",
        "IN718": "in718-lpbf-cold",
        "GRCop-42": "grcop-42-gap",
        "IN625": "in625-routes",
        "AlSi10Mg": "alsi10mg-yield",
        "SS316L": "316l-diffusivity",
        "GRCop-84": "grcop-expansion",
        "SRM 1155a": "srm1155a-fusion",
        "Al6061": "wrought-aluminum-hot",
        "Al5083": "wrought-aluminum-hot",
    }
    if len(records) > 4:
        parts += [" · ".join(links), ""]
    if grade in featured:
        name = featured[grade]
        parts += [
            f"![Selected {grade} conditions](../../docs/assets/plots/{name}.svg)",
            "",
            f"[Plot inputs](../../docs/assets/tables/{name}.csv) · [Plot gallery](../../examples/plots.md)",
            "",
        ]
    if grade == "AlSi10Mg":
        parts += [
            "[Sand-cast sections](../../examples/plots.md#sand-cast-alsi10mg) · [LPBF aging and thermal exposure](../../docs/studies.md#lpbf-aging-and-thermal-exposure)",
            "",
        ]
    if grade == "SS316L":
        parts += [
            "[As-built and stress-relieved 316L in the cold](../../examples/plots.md#316l-in-the-cold)",
            "",
        ]
    if grade in ("GRCop-42", "GRCop-84"):
        links = [
            "[Yield vs. temperature](../../examples/plots.md#grcop-yield-strength)"
        ]
        if grade == "GRCop-42":
            links.append("[Fatigue tests](../../examples/plots.md#grcop-fatigue-tests)")
            links.append(
                "[Build variation](../../examples/plots.md#grcop-build-variation)"
            )
        parts += [" · ".join(links), ""]
    for group, subset in groups.items():
        if not subset:
            continue
        parts += ["## " + labels[group], ""]
        sections = _sections(subset)

        def anchor(title, group=group):
            return group.lower() + "-section-" + slug(title)

        if len(sections) > 1:
            parts += [
                " · ".join(
                    f"[{title} ({len(rows)})](#{anchor(title)})"
                    for title, rows in sections.items()
                ),
                "",
            ]
        for title, rows in sections.items():
            if len(sections) > 1:
                parts += [f'<a name="{anchor(title)}"></a>', "", f"### {title}", ""]
            parts += [
                "| Condition ID and source | Process and history | Properties and support |",
                "| --- | --- | --- |",
            ]
            parts.extend(
                _record(c)
                for c in sorted(
                    rows,
                    key=lambda a: (
                        not bool(a.properties),
                        not bool(a.nominal_properties),
                        a.route,
                        a.treatment,
                        a.id,
                    ),
                )
            )
            parts.append("")
            if len(sections) > 1:
                parts += [
                    f"[↑ {labels[group]}](#{group.lower()}) · [All materials](README.md)",
                    "",
                ]
    parts += [
        "[Full process parameters, uncertainty and dataset hashes](../profiles.json) · [Source notices](../../NOTICE.md)",
        "",
    ]
    return "\n".join(parts)


def model_matrix():
    """Index published fits separately from temperature-only property support."""
    for c in osl.conditions():
        record = snapshots()[c.id]
        for fit in record.get("published_models", ()):
            pub = fit["publication"]
            if "url" in pub:
                src = pub
            else:
                (src,) = (
                    item
                    for item in record["observations"]["sources"].values()
                    if item["sha256"] == pub["source_sha256"]
                )
            yield {
                "condition_id": c.id,
                "alloy": c.alloy,
                "route": c.route,
                "treatment": c.treatment,
                "kind": fit["kind"],
                "temperature_K": pub.get("temperature_K"),
                "temperature_label": pub.get("temperature_label", ""),
                "cycle_temperatures_K": compact(pub.get("temperature_range_K", [])),
                "frequency_Hz": pub.get("frequency_Hz"),
                "cycle_range": compact(pub.get("cycle_range", [])),
                "plastic_strain_amplitude_range": compact(
                    pub.get("plastic_strain_range", [])
                ),
                "initial_stress_range_Pa": compact(pub.get("stress_range_Pa", [])),
                "strain_rate_range_per_s": compact(pub.get("rate_range_per_s", [])),
                "assumptions": compact(pub["assumptions"]),
                "url": src["url"],
                "locator": pub["locator"],
                "rights": src["rights"],
                "rights_url": src["rights_url"],
                "source_sha256": pub["source_sha256"],
                "condition_revision": fit["revision"],
                "code_version": fit["code_version"],
                "model_sha256": fit["sha256"],
                "design_allowable": fit["design_allowable"],
            }


def analysis_matrix():
    """One row per condition and analysis, no user-supplied calibrations."""
    for c in osl.conditions():
        report = reports()[c.id]
        for analysis, a in report["analyses"].items():
            yield {
                "condition_id": c.id,
                "alloy": c.alloy,
                "route": c.route,
                "treatment": c.treatment,
                "orientation": c.orientation,
                "kind": c.kind,
                "analysis": analysis,
                "min_K": WINDOW[0],
                "max_K": WINDOW[1],
                "status": a["status"],
                "required": "|".join(a["required"]),
                "missing_properties": "|".join(a["missing_properties"]),
                "model_inputs": "|".join(a["model_inputs"]),
                "common_intervals_K": compact(a["intervals_K"]),
                "common_points_K": compact(a["points_K"]),
                "missing_K": compact(a["missing_K"]),
                "internal_gaps_K": compact(a["internal_gaps_K"]),
                "discontinuities_K": compact(a["discontinuities_K"]),
                "phase_events": compact(report["phase_events"]),
                "condition_revision": report["revision"],
            }


def analysis_index():
    results = reports()
    lines = [
        nav(),
        "",
        "# Which analyses have the required inputs?",
        "",
        (
            "This page checks each condition separately over **80–900 K**. A single point can be partial. "
            "Full means all required inputs have continuous numerical support across this interval. "
            "Model inputs can satisfy that check, so review the source before using them. "
            "A fatigue or creep test alone cannot establish a life model."
        ),
        "",
        "[All analyses and gaps](../analysis_coverage.csv) · [Published fits and limits](../published_models.csv) · [Browse by property](properties.md) · [Check a different range](../../docs/profiles.md)",
        "",
        "| Analysis | Inputs | Full | Partial | Unavailable |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for label, required in ANALYSES.items():
        counts = [
            sum(r["analyses"][label]["status"] == status for r in results.values())
            for status in ("full", "partial", "unavailable")
        ]
        lines.append(
            f"| {label.replace('_', ' ').capitalize()} | {', '.join(required)} | {counts[0]} | {counts[1]} | {counts[2]} |"
        )
    lines.extend(
        [
            "",
            "[![Transient thermal inputs across 80–900 K by condition, with model inputs on separate rows.](../../docs/assets/plots/transient-coverage.svg)](../analysis_coverage.csv)",
            "",
            "## Shared temperature intervals",
            "",
            (
                "These selections have at least two required inputs or confirmed 0.2% yield. "
                "A dash means no common temperature in this window. Points are discrete. The CSV includes every temperature and discontinuity. "
                "Entries with a model label depend on simulation assumptions."
            ),
            "",
            "| Condition | Transient conduction | Linear elasticity | Thermoelastic stress | 0.2% yield |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for c in osl.conditions():
        row = []
        for k in ("transient_thermal", "linear_elastic", "thermoelastic", "yield_02"):
            a = results[c.id]["analyses"][k]
            text = ", ".join(f"{lo}–{hi} K" for lo, hi in a["intervals_K"])
            points = a["points_K"]
            if points:
                label = (
                    (", ".join(map(str, points)) + " K only")
                    if len(points) <= 4
                    else f"{len(points)} isolated points"
                )
                text = " + ".join(filter(None, (text, label)))
            if text and a["discontinuities_K"]:
                text += (
                    " · split at " + ", ".join(map(str, a["discontinuities_K"])) + " K"
                )
            if text and a["model_inputs"]:
                text += " · **model**"
            row.append(text or "—")
        if any(v != "—" for v in row):
            lines.append(
                f"| [{c.alloy}]({link(c.alloy)}#{slug(c.id)}) · `{c.id}` | "
                + " | ".join(row)
                + " |"
            )
    return "\n".join(lines) + "\n"


def property_index():
    lines = [
        nav(),
        "",
        "# Properties by condition",
        "",
        (
            "Counts refer to 80–900 K. Partial includes isolated points. An unavailable property may have data outside that window or an unlocated result. "
            "The [full matrix](../condition_coverage.csv) includes every condition, temperature gap, property and source."
        ),
        "",
        "| Property | SI unit | Full | Partial | Unavailable | Alloys with numerical data at any temperature |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for k in KEYS:
        props = [r["properties"][k] for r in reports().values()]
        counts = [
            sum(p["status"] == status for p in props)
            for status in ("full", "partial", "unavailable")
        ]
        alloys = sorted(
            {c.alloy for c in osl.conditions(property=k)} if k in SI else set(),
            key=order,
        )
        refs = " · ".join(f"[{a}]({link(a)})" for a in alloys) or "—"
        label = UNITS[k][0] if k in UNITS else k.replace("_", " ").capitalize()
        lines.append(
            f"| {label} (`{k}`) | `{SI.get(k, '—')}` | {counts[0]} | {counts[1]} | {counts[2]} | {refs} |"
        )
    return "\n".join(lines) + "\n"


def historical_pages():
    """Keep inbound 0.8 links alive without reproducing mixed curves."""
    current = {link(grade) for grade in grades()}
    for e in ENTRIES:
        dest = link(e.name)
        if dest in current:
            continue
        old = osl.migration(e.name)
        ids = sorted(
            {target for row in old["inputs"] for target in row["condition_ids"]}
        )
        owners = [osl.get(i).identity for i in ids]
        pages = sorted({c.alloy for c in owners}, key=order)
        routes = " · ".join(f"[Browse {g}]({link(g)})" for g in pages)
        lines = [
            nav(),
            "",
            f"# {e.name} in 0.8.0",
            "",
            routes,
            "",
            (
                "This historical name now leads to the individual conditions used by the earlier recipe. "
                "Choose one condition and check the temperatures it supports. "
                "The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md)."
            ),
            "",
            "| Input condition | Process | Reported state | Original role |",
            "| --- | --- | --- | --- |",
        ]
        for c in owners:
            assignments = list(
                dict.fromkeys(
                    "`"
                    + r["key"]
                    + "`"
                    + (
                        f" → `{r['current_key']}`"
                        if r["current_key"] != r["key"]
                        else ""
                    )
                    + (" (proxy)" if r["was_proxy"] else "")
                    for r in old["inputs"]
                    if c.id in r["condition_ids"]
                )
            )
            lines.append(
                f"| [`{c.id}`]({link(c.alloy)}#{slug(c.id)}) | {cell(c.route)} | {cell(c.state)} | {', '.join(assignments)} |"
            )
        lines += [
            "",
            "[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/"
            + dest
            + ") · "
            "[Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)",
            "",
        ]
        yield DEST / dest, "\n".join(lines)


def files():
    yield DEST.with_suffix(".json"), compact(export()) + "\n"
    yield DEST.parent / "condition_coverage.csv", sheet(matrix())
    yield BRAND / "stripes.svg", stripe_icon()
    yield BRAND.parent / "plots/718-conductivity.svg", conductivity_plate()
    yield BRAND.parent / "plots/cucrzr-treatments.svg", treatment_plate()
    yield DEST / "README.md", index()
    yield DEST / "properties.md", property_index()
    yield DEST / "analyses.md", analysis_index()
    yield (
        BRAND.parent / "plots/transient-coverage.svg",
        guide_plots.transient_support(reports(), WINDOW),
    )
    yield DEST.parent / "analysis_coverage.csv", sheet(analysis_matrix())
    yield DEST.parent / "published_models.csv", sheet(model_matrix())
    for grade, records in grades().items():
        yield DEST / link(grade), page(grade, records)
    yield from historical_pages()
    yield from guide_plots.files(ROOT)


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
