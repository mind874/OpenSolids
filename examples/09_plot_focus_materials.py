"""Map specific reference conditions separately from specimen observations."""

import json
from collections import Counter, defaultdict

from _plot_style import BLUE, INK, MUTED, PALE, RUST, TEAL, figure, save, table
from matplotlib.patches import Rectangle

import opensolids as osl

COLUMNS = {
    "k": "k",
    "cp": "cₚ",
    "diffusivity": "Diff.",
    "rho": "ρ",
    "eps_th": "εₜₕ",
    "alpha": "α",
    "alpha_mean": "α avg",
    "E": "E",
    "nu": "ν",
    "apparent_tensile_modulus": "Slope",
    "sigma_y": "Yield",
    "sigma_uts": "UTS",
    "creep_rupture_time": "Life",
    "minimum_creep_rate": "Rate",
    "fatigue_life_cycles": "Cycles",
    "fatigue_reversals": "Rev.",
    "compressive_yield": "Comp.",
    "compressive_flow_stress": "Flow",
    "vickers_hardness": "Indent.",
    "emissivity_ir": "IR ε",
    "tmf_cycles": "TMF",
    "stress_true": "True σ",
}

# Selecting by exact ID keeps product forms, methods and routes separate.
REFERENCES = {
    "al-6061-t6": "6061-T6   ·   NIST",
    "al-6061-t6511": "6061-T6511   ·   extrusion",
    "alsi10mg-lpbf-sr-45deg": "AlSi10Mg   ·   LPBF, relieved, 45°",
    "c101-annealed-krishna": "C10100   ·   annealed disc",
    "c110": "C110   ·   unspecified temper",
    "c110-am": "C110   ·   generic AM",
    "cucrzr-lpbf-bhandari": "CuCrZr   ·   LPBF, solution treated",
    "grcop-42-lpbf-ab-k": "GRCop-42   ·   LPBF, as-built strip",
    "in625-lpbf-powder-1-as-built": "IN625   ·   LPBF, powder 1, as-built",
    "in718-lpbf-as-deposited": "IN718   ·   LPBF, as-deposited",
    "ss316": "SS316   ·   NIST",
    "ss316l-rolled-eichler": "SS316L   ·   cold rolled",
    "ss316l-lpbf-horizontal-eichler": "SS316L   ·   LPBF, horizontal",
    "ss316l-ded-bhandari": "SS316L   ·   DED, HIP + solution",
}
OBSERVATIONS = {
    "dlr19-cucrzr-800k-20h": "CuCrZr   ·   800 K, 20 h tension",
    "singh05-cucrzr-pa": "CuCrZr   ·   prime aged, fatigue",
    "degroh07-cucrzr-ar": "CuCrZr   ·   hard-drawn rod",
    "degroh07-cucrzr-935": "CuCrZr   ·   braze simulation",
    "song26-cucrzr-beam1": "CuCrZr   ·   polished, IR camera",
    "kringe23-cucrzr": "CuCrZr   ·   coated panel",
    "allen12-5083-h116": "5083-H116   ·   wrought",
    "allen12-6061-t651": "6061-T651   ·   plate",
    "aa-hosseini-1": "6061   ·   LPBF, specimen 1",
    "sup-6061-unnotched": "6061-T6511   ·   bare flat bar",
    "lc-akwaboa-7": "AlSi10Mg   ·   LPBF, 100 W, 0.2 m/s",
    "lc-akwaboa-3": "AlSi10Mg   ·   LPBF, 50 W, 0.6 m/s",
    "aa-adams-si-xy": "AlSi10Mg   ·   XY, process unknown",
    "aa-shenton-si-z": "AlSi10Mg   ·   Z, process unknown",
    "dur-al-w3": "AlSi10Mg   ·   LPBF, 3 mm wall bar",
    "as-di-t6r": "AlSi10Mg   ·   LPBF, rapid T6",
    "sup-c110-centre": "C110 wire   ·   EB-DED, 18–20 mm",
    "sup-c110-top": "C110 wire   ·   EB-DED, top",
    "cp-pacheco-rd": "C11000-H2   ·   sheet, rolling axis",
    "lt-cucrzr-cr20": "CuCrZr   ·   aged, 20% cold rolled",
    "lt-cucrzr-21017": "CuCrZr   ·   formed conductor",
    "lc-zheng-ab": "CuCrZr   ·   LPBF, as-built, XY",
    "lc-candela-1h": "CuCrZr   ·   550 °C, horizontal, 1 h",
    "lc-xie-thermal": "CuCrZr   ·   aged 500 °C, thermal",
    "lc-xie-hot": "CuCrZr   ·   aged 500 °C, tension",
    "lc-biffi-ht": "CuCrZr   ·   LPBF, aged, XY",
    "tm-lpbf-42-6": "GRCop-42   ·   HIP, block 6",
    "tm-lpbf-84-1": "GRCop-84   ·   HIP, block 1",
    "sx-42-1": "GRCop-42   ·   cycled, sample 1",
    "gc-mahtabi-s9": "GRCop-84   ·   LPBF, group S9",
    "sx-84-1": "GRCop-84   ·   cycled, sample 1",
    "tm-lens-in625": "IN625   ·   LENS, flash",
    "tm-dld-625": "IN625   ·   laser deposition",
    "ni-625-b3-bd": "IN625   ·   LPBF, build Z, compression",
    "ni-625-b2-xy-90": "IN625   ·   LPBF, XY scan, 90°",
    "bast95-718-rupture": "IN718   ·   rupture bars",
    "bast95-718-tmf": "IN718   ·   in-phase TMF",
    "ono04-hcf-718": "IN718   ·   forged fatigue, 4–293 K",
    "ono06-hcf-718": "IN718   ·   AMS 5663 fatigue, 20 K",
    "lt-in718-hot-forged": "IN718   ·   hot forged, double aged",
    "lt-in718-ams5663-20k": "IN718   ·   AMS 5663 forging, 20 K",
    "lt-in718-forged-transverse": "IN718   ·   transverse forging",
    "lt-in718-age-hardened": "IN718   ·   age hardened, transport",
    "lt-in718-hot-rolled": "IN718   ·   hot rolled, ultrasonic",
    "lt-in718-lp-ded": "IN718   ·   LP-DED, heat treated",
    "ns-718-sonntag-z": "IN718   ·   LPBF, vertical tension",
    "el-bam-in-a-v-1": "IN718   ·   LPBF, bar IN_A_V_1",
    "dur-718-lpbf-x": "IN718   ·   LPBF, X creep",
    "dur-718-eb-da": "IN718   ·   EB-PBF, aged creep",
    "nl-718-polished": "IN718   ·   polished, bending",
    "ss-nasa-3a": "SS316   ·   wrought, heat 38514",
    "dur-316l-bam-z": "SS316L   ·   LPBF, Z fatigue",
    "ss-bam-st-t-30-v-1": "SS316L   ·   LPBF, bar St_T_30_v_1",
    "tm-lens-316l": "SS316L   ·   LENS, flash",
    "tm-316l-horizontal": "SS316L   ·   LPBF, horizontal",
    "tm-316l-gauge-hv": "SS316L   ·   LPBF, gauge HV",
    "tm-fff-strong": "SS316L   ·   MEX, Strong",
    "ht-lpbf-tension": "SS316L   ·   LPBF, Z tension",
    "ht-hr-tension": "SS316L   ·   rolled, axial tension",
    "ht-lpbf-creep": "SS316L   ·   LPBF, Z creep",
    "ht-hr-creep": "SS316L   ·   rolled, axial creep",
}
REPORTS = {
    "cv-plate": "6061-T6   ·   Aerojet plate",
    "cv-ring": "6061-T6   ·   Aerojet ring",
    "t6-casem-frame": "6061-T6511   ·   plate, load frame",
    "t6-casem-hv": "6061-T6511   ·   plate face",
    "arl-c110-hv": "ETP Cu   ·   C110 link held",
}


def provider_cell(hit, key):
    if key not in hit.property_coverage:
        return {
            "status": "missing",
            "reason": hit.unavailable_reason or "Property unavailable",
        }
    curve = osl.material(hit.id).curve(key)
    details = {
        "source_id": curve.source_ref.source_id,
        "citation": curve.source_ref.url_or_citation_id,
    }
    if curve.temperatures is None:
        return dict(
            details,
            status="fit",
            fit_min_K=curve.valid_T_min,
            fit_max_K=curve.valid_T_max,
        )
    evidence = curve.metadata["evidence"]
    (basis,) = {row["basis"] for row in evidence}
    return dict(
        details,
        status=basis,
        count=len(evidence),
        exact_K="|".join(map(str, curve.temperatures)),
        row_ids="|".join(row["row_id"] for row in evidence),
    )


def hold_reasons(records):
    reasons = {key: reason for row in records for key, reason in row.holds.items()}
    return json.dumps(reasons, ensure_ascii=False, sort_keys=True) if reasons else ""


def observation_cell(records, key):
    matches = [r for r in records if r.property == key]
    if not matches:
        return {"status": "missing", "reason": "No matching observation"}
    rows = [r for r in matches if not r.held]
    held = [r for r in matches if r.held]
    kinds = sorted({r.temperature_kind for r in rows})
    return {
        "source_id": matches[0].source_id,
        "citation": matches[0].source.url,
        "status": "|".join(kinds) if rows else "held",
        "count": len(rows),
        "held_count": len(held),
        "held_row_ids": "|".join(r.row_id for r in held),
        "hold_ids": "|".join(sorted({k for r in held for k in r.holds})),
        "flags": "|".join(sorted({flag for r in matches for flag in r.flags})),
        "reason": " | ".join(
            sorted({message for r in held for message in r.holds.values()})
        ),
        "exact_K": "|".join(
            map(str, sorted({r.T_K for r in rows if r.T_K is not None}))
        ),
        "RT_count": sum(r.temperature_kind == "RT" for r in rows),
        "unknown_count": sum(r.temperature_kind == "unknown" for r in rows),
        "row_ids": "|".join(r.row_id for r in rows),
        "method": "|".join(sorted({r.method or "" for r in matches})),
        "basis": "|".join(sorted({r.basis for r in matches})),
    }


def inventory(db):
    summary, details = [], []
    for hit in osl.search(include_unavailable=True):
        cells = {key: provider_cell(hit, key) for key in COLUMNS}
        summary.append(
            {
                "catalog": "reference",
                "id": hit.id,
                "family": hit.family,
                "grade": hit.grade,
                "route": hit.route,
                "condition": hit.condition,
                "orientation": hit.orientation,
                "form": hit.form,
                "surface": hit.surface,
                "condition_id": hit.condition_id,
                "all_properties": "|".join(hit.property_coverage),
                "source_id": ""
                if hit.unavailable_reason
                else "|".join(
                    source.source_id for source in osl.material(hit.id).sources
                ),
                "observation_count": None,
                "held_count": None,
                "hold_reasons": None,
                "revision": hit.data_revision,
                "unavailable_reason": hit.unavailable_reason,
                **{key: cell["status"] for key, cell in cells.items()},
            }
        )
        if hit.id in REFERENCES:
            details.extend(
                {
                    "catalog": "reference",
                    "id": hit.id,
                    "property": key,
                    "revision": hit.data_revision,
                    **cell,
                }
                for key, cell in cells.items()
            )

    for candidate in db.discover():
        condition = candidate.condition
        records = db.find(
            pack_id=candidate.pack_id,
            condition_id=condition.condition_id,
            source_id=candidate.source_id,
        )
        cells = {key: observation_cell(records, key) for key in COLUMNS}
        summary.append(
            {
                "catalog": candidate.pack_id,
                "id": condition.condition_id,
                "family": condition.material,
                "grade": condition.grade,
                "route": condition.route,
                "condition": condition.state,
                "orientation": condition.orientation,
                "form": condition.form,
                "surface": None,
                "condition_id": condition.condition_id,
                "all_properties": "|".join(candidate.properties),
                "source_id": candidate.source_id,
                "observation_count": len(records),
                "held_count": candidate.held_count,
                "hold_reasons": hold_reasons(records),
                "revision": candidate.revision,
                "unavailable_reason": None,
                **{key: cell["status"] for key, cell in cells.items()},
            }
        )
        if condition.condition_id in OBSERVATIONS or condition.condition_id in REPORTS:
            details.extend(
                {
                    "catalog": candidate.pack_id,
                    "id": condition.condition_id,
                    "property": key,
                    "revision": candidate.revision,
                    **cell,
                }
                for key, cell in cells.items()
            )

    columns = [
        "catalog",
        "id",
        "property",
        "status",
        "reason",
        "source_id",
        "citation",
        "method",
        "basis",
        "count",
        "held_count",
        "held_row_ids",
        "hold_ids",
        "flags",
        "revision",
        "RT_count",
        "unknown_count",
        "fit_min_K",
        "fit_max_K",
        "exact_K",
        "row_ids",
    ]
    # A condition can span packs (Chen mean expansion and its derived strain).
    # Keep each populated cell with its original pack. Refuse two competing
    # datasets for the same cell instead of silently picking a winner.
    by_cell = {}
    for row in details:
        index = row["id"], row["property"]
        prior = by_cell.get(index)
        if prior is not None:
            if row["status"] == "missing":
                continue
            if prior["status"] != "missing":
                raise ValueError(f"Overlapping evidence for {index}")
        by_cell[index] = row
    selected = [{k: row.get(k) for k in columns} for row in by_cell.values()]
    table("focus_materials_coverage", summary)
    table("focus_material_plot_status", selected)
    table(
        "focus_materials_missing_data",
        [row for row in selected if row["status"] == "missing"],
    )
    return {(row["id"], row["property"]): row for row in selected}


GRID_START = 7.5


def draw_group(ax, top, title, labels, cells):
    ax.text(0, top, title, va="center", color=INK, weight="bold", fontsize=12)
    for col, heading in enumerate(COLUMNS.values()):
        x = GRID_START + col
        ax.text(
            x,
            top,
            heading,
            color=INK,
            va="center",
            ha="center",
            weight="bold",
            fontsize=10.2,
        )
    for i, (name, label) in enumerate(labels.items(), start=1):
        y = top + i
        ax.text(0, y, label, va="center", fontsize=11.5)
        for col, key in enumerate(COLUMNS):
            x = GRID_START + col
            cell = cells[name, key]
            text, fill = {
                "fit": ("Fit", BLUE),
                "measured": (f"M {cell['count']}", TEAL),
                "derived": (f"D {cell['count']}", RUST),
                "numeric": (str(cell["count"]), "#614791"),
                "RT|numeric": (f"{cell['count']}*", "#614791"),
                "held": ("Held", "#7a3455"),
                "unknown": ("?", "#614791"),
                "RT": ("RT", "#614791"),
                "missing": ("–", PALE),
            }[cell["status"]]
            if cell["held_count"] and cell["count"]:
                text += "†"
            ax.add_patch(Rectangle((x - 0.47, y - 0.44), 0.94, 0.88, color=fill, lw=0))
            ax.text(
                x,
                y,
                text,
                ha="center",
                va="center",
                weight="bold",
                color=MUTED if fill == PALE else "white",
            )


def coverage(cells):
    fig = figure(
        5,
        "Which properties are available?",
        "Selected conditions only. Fit = continuous model. M = measured points. D = derived points. A dash marks missing data.",
        height=24.4,
    )
    fig.set_figwidth(18.4)
    ax = fig.add_axes((0.047, 0.099, 0.906, 0.813))
    ax.set(
        xlim=(0, GRID_START + len(COLUMNS) - 0.5),
        ylim=(len(REFERENCES) + len(OBSERVATIONS) + len(REPORTS) + 5, -0.6),
    )
    ax.set_axis_off()
    draw_group(ax, 0, "Reference models", REFERENCES, cells)
    draw_group(ax, len(REFERENCES) + 2.2, "Selected observations", OBSERVATIONS, cells)
    draw_group(
        ax,
        len(REFERENCES) + len(OBSERVATIONS) + 4.4,
        "Aerojet and ARL reports",
        REPORTS,
        cells,
    )
    fig.text(
        0.047,
        0.96 / fig.get_figheight(),
        "Purple cells show unheld rows at numeric temperatures, room temperature (RT) or unknown (?).   * Includes RT.   † Some rows held.",
        color=INK,
        fontsize=10.7,
    )
    save(
        fig,
        "focus_materials_properties",
        "E includes tensile slopes and dynamic tests. Slope = apparent modulus. Life and rate refer to creep. Cycles and reversals include runouts. Indent. = Vickers pressure.",
        "α avg = mean expansion from 20 °C. EB-DED grade identifies the wire only. See focus_material_plot_status.csv for sources, holds and row IDs.",
    )


SOURCES = {
    "degroh07": "de Groh 2007",
    "dlr19-dic": "Thiede 2019",
    "song26": "Song",
    "kringe23": "Kringe",
    "allen12": "Allen",
    "lt-kim": "Kim",
    "lt-weiss": "Weiss",
    "lt-ono": "Ono 2004",
    "bast95": "Bast & Boyce",
    "ono04-hcf": "Ono 2004 · HCF",
    "ono06-hcf": "Ono 2006 · HCF",
    "lt-ono-2006": "Ono 2006",
    "lt-niu": "Niu",
    "lt-umezawa": "Umezawa",
    "lt-han": "Han",
    "lt-tobler": "Tobler",
    "lt-ahmad": "Ahmad",
    "lt-weston": "Weston",
    "lt-hust": "Hust",
    "ni-nist-2588": "NIST AM Bench",
    "ni-nist-2681": "NIST AM Bench",
    "dur-al-life": "Rahmdel",
    "aa-adams": "Adams",
    "aa-shenton": "Shenton",
    "nl-kafka-log": "NIST · Kafka",
    "dur-bam": "BAM · Ávila",
    "el-bam-in718": "BAM · Rehmer",
    "ss-bam": "BAM · Rehmer",
    "aa-hosseini": "Hosseini",
    "lc-lehmhus": "Lehmhus",
    "lc-zheng": "Zheng",
    "ni-718-surface": "Sarafan",
    "cp-pacheco": "Pacheco",
    "cv-aerojet": "Aerojet",
    "t6-casem": "ARL · Casem",
    "ss-nasa65": "Battelle",
    "lc-akwaboa": "Akwaboa",
    "ht-avila": "Ávila Calderón",
    "sup-osipovich": "Osipovich",
    "sup-wright": "Wright",
    "dur-borges": "Borges",
    "dur-palleda": "Palleda",
    "sx-chen": "Chen",
    "tm-chen": "Chen",
    "tm-adamczyk": "Adamczyk",
    "tm-promakhov": "Promakhov",
    "tm-chierici": "Chierici",
    "tm-tosto": "Tosto",
    "lc-candela": "Candela",
    "lc-xie": "Xie",
    "lc-biffi": "Biffi",
    "as-di": "Di Egidio",
    "ns-718-sonntag": "Sonntag",
    "singh05": "Singh 2005",
    "gc-mahtabi": "Mahtabi",
}
METHODS = {
    "compression_offset": "Compression · 0.2% offset",
    "in_phase_thermomechanical_fatigue": "Fatigue · in-phase TMF",
    "uniaxial_cyclic": "Fatigue · axial stress",
    "load_controlled_cyclic": "Fatigue · load control",
    "strain_controlled_cyclic": "Fatigue · strain control",
    "infrared_thermocouple": "IR camera · effective ε",
    "panel_thermomechanical_fatigue": "Coated panel · thermal fatigue",
    "four_probe_electrical": "Four-probe electrical",
    "four_probe_thermal": "Four-probe thermal",
    "heat_pulse": "Heat-pulse calorimetry",
    "dilatometry": "Dilatometry · strain",
    "compact_tension": "Compact tension · toughness",
    "dynamic_ultrasonic": "Ultrasonic elastic fit",
    "tensile_unload_reload": "Tension · reloading",
    "electrical_transport": "Electrical resistivity",
    "absolute_thermopower": "Thermopower fit",
    "transport_ratio": "Lorenz number",
    "steady_state": "Steady-state heat flow",
    "four_point": "Four-point conductivity",
    "axial_fatigue": "Fatigue · reversals",
    "axial_dilatometry": "Axial dilatometry",
    "axial_heat_flow_regression": "Heat flow · fitted slope",
    "rotating_beam_fatigue": "Fatigue · rotating beam",
    "total_strain_fatigue": "Fatigue · stress criterion",
    "dynamic_flexural": "Flexural resonance",
    "dynamic_torsional": "Torsional resonance",
    "tensile_dic": "Tension · optical strain",
    "uniaxial_tensile": "Uniaxial tension",
    "uniaxial_compression": "Compression · flow stress",
    "tensile_curve_integral": "Tensile curve integral",
    "hollomon_fit": "Hollomon exponent · fit",
    "tensile_elastic_slope": "Tension · elastic slope",
    "mass_and_dimensions": "Mass and dimensions",
    "vickers_indentation": "Vickers pressure",
    "longitudinal_steady_state_comparison": "Steady-state conductivity",
    "density_method_unspecified": "Density · method unknown",
    "comparative_heat_capacity": "Comparative heat capacity",
    "conductivity_from_diffusivity_cp_density": "Derived conductivity",
    "helium_pycnometry": "Helium pycnometry",
    "laser_flash": "Flash diffusivity",
    "xenon_flash": "Xenon flash",
    "archimedes": "Immersion density",
    "hydrostatic_weighing": "Hydrostatic weighing",
    "secant_to_strain": "Strain from mean CTE",
    "transverse_longitudinal_elastic_strain": "Poisson’s ratio",
    "diffusivity_density_heat_capacity": "Derived conductivity",
    "apparent_tensile_slope": "Apparent tensile slope",
    "tensile_creep": "Tensile creep / rupture",
    "push_rod_dilatometry": "Push-rod dilatometry",
    "differential_scanning_calorimetry": "DSC · specific heat",
    "guarded_comparative_longitudinal_heat_flow": "Comparative heat flow",
}
STATUS = {
    "numeric": ("Numeric", TEAL),
    "RT": ("RT", BLUE),
    "unknown": ("Unknown", RUST),
    "held": ("Held", "#7a3455"),
}


def method_rows(db):
    """Partition all results once. Holds take priority over the temperature category."""
    groups = defaultdict(list)
    for r in db.find():
        label = METHODS[r.method]
        if r.pack_id == "compression":
            label = (
                "Compression · 0.2% offset"
                if r.property == "compressive_yield"
                else "Compression · true stress"
            )
        if r.pack_id == "ambench":
            # Each miniature bar has eight related results on different bases.
            label = {
                "E": "Tension · elastic modulus",
                "sigma_uts": "Tension · engineering UTS",
            }.get(r.property, "Tension · true stress / strain")
        groups[
            r.pack_id,
            r.source_id,
            r.condition.material,
            r.condition.route,
            r.method,
            label,
        ].append(r)
    records = []
    for (pack, source, family, route, method, label), rows in sorted(groups.items()):
        counts = Counter("held" if r.held else r.temperature_kind for r in rows)
        if not counts.keys() <= STATUS.keys():
            raise ValueError(f"Unclassified temperature in {source}")
        records.append(
            {
                "catalog": pack,
                "source_id": source,
                "family": family,
                "route": route,
                "method": method,
                "method_label": label,
                "source_label": SOURCES[source],
                "properties": "|".join(sorted({r.property for r in rows})),
                "conditions": len({r.condition_id for r in rows}),
                **{key: counts[key] for key in STATUS},
                "total": len(rows),
                "hold_ids": "|".join(sorted({rule for r in rows for rule in r.holds})),
                "hold_reasons": hold_reasons(rows),
                "citation": rows[0].source.url,
                "revision": rows[0].revision,
            }
        )
    if sum(r["total"] for r in records) != len(db):
        raise ValueError("Observation totals do not reconcile")
    table("observation_methods", records)
    return records


def methods(db):
    records = method_rows(db)
    fig = figure(
        7,
        f"{len(db):,} observations across {len(db.sources)} sources",
        "Each strip shows the share of observed rows by temperature label and review status. Held rows count once, under Held.",
        height=max(15.5, 3.3 + 0.38 * len(records)),
    )
    ax = fig.add_axes((0.047, 0.055, 0.906, 0.882))
    ax.set_axis_off()
    ax.set(xlim=(0, 100), ylim=(len(records) + 1.9, -0.7))
    for x, title in (
        (0, "Source"),
        (14, "Family"),
        (27, "Route"),
        (36, "Method or result"),
        (60, "Share"),
    ):
        ax.text(x, 0, title, weight="bold", va="center")
    for j, (label, color) in enumerate(STATUS.values()):
        ax.text(
            74 + j * 6.65,
            0,
            label,
            color=color,
            weight="bold",
            ha="center",
            va="center",
        )
    ax.text(99.9, 0, "All", color=INK, weight="bold", ha="right", va="center")
    previous = None
    for i, row in enumerate(records, start=1):
        if row["catalog"] != previous:
            ax.axhline(i - 0.5, lw=1, color="#cbd7df")
        previous = row["catalog"]
        ax.text(0, i, row["source_label"], fontsize=10.2, va="center")
        family = row["family"]
        if row["source_id"] == "sup-osipovich":
            family = "C110 wire"
        elif row["source_id"] == "t6-casem" and family == "C110":
            family = "ETP Cu†"
        ax.text(14, i, family, fontsize=10.3, va="center")
        ax.text(27, i, row["route"], fontsize=10.3, va="center")
        ax.text(36, i, row["method_label"], fontsize=10.3, va="center")
        offset = 60
        for j, (key, (_, color)) in enumerate(STATUS.items()):
            count = row[key]
            if count:
                width = 10 * count / row["total"]
                ax.add_patch(
                    Rectangle((offset, i - 0.22), width, 0.44, color=color, lw=0)
                )
                offset += width
            ax.text(
                74 + j * 6.65,
                i,
                count or "–",
                color=color if count else "#91a1ab",
                ha="center",
                va="center",
                weight="bold" if count else "normal",
            )
        ax.text(99.9, i, row["total"], ha="right", va="center", weight="bold")
    y = len(records) + 1
    ax.axhspan(y - 0.48, y + 0.48, color=PALE)
    ax.text(0, y, "All bundled rows", weight="bold", va="center")
    for j, (key, (_, color)) in enumerate(STATUS.items()):
        ax.text(
            74 + j * 6.65,
            y,
            sum(r[key] for r in records),
            weight="bold",
            ha="center",
            va="center",
            color=color,
        )
    ax.text(99.9, y, len(db), weight="bold", ha="right", va="center")
    save(
        fig,
        "observation_methods",
        "Numeric = temperature coordinate, including fits and chart readings. RT = room temperature without a number. Several properties may come from one specimen.",
        "† ETP grade link held. EB-DED grade applies to the wire only. See observation_methods.csv for sources, methods and holds. Credits in examples/README.md.",
    )


def main() -> None:
    db = osl.observations.bundled()
    coverage(inventory(db))
    methods(db)


if __name__ == "__main__":
    main()
