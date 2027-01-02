"""Standalone sources from the original recipes, under their own material identities."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

from ..validation import DataIntegrityError
from . import _physical, _process_tables, _simulation, _suppliers
from ._copies import ALTERNATES, source_copy
from ._dataset import Evidence, bind
from ._identity import Condition, Step, Transition, alloy_name, cycle, family

# Method qualification is part of the key. Keep these explicit for migration.
RECLASSIFIED = {
    ("inco-2978-316", "nu"): "nu_unspecified",
    ("inco-2980-316", "E"): "E_unspecified",
    ("outokumpu-ss316", "E"): "E_unspecified",
    ("outokumpu-ss316l", "E"): "E_unspecified",
    ("dao-t6511", "E"): "E_compression",
    ("aurubis-c18150", "E"): "E_unspecified",
    ("snp-718", "E"): "E_unspecified",
    ("snp-718", "nu"): "nu_unspecified",
    ("hayward-316l", "nu"): "nu_dynamic",
    ("special-metals-625", "nu"): "nu_dynamic",
}

# A source ID is not a condition. Split each known within-document mismatch.
_SPLIT = {
    ("aurubis-c18150", "k"): ("soft", "Rolled PNA 372, soft condition"),
    ("eos-alsi10mg", "k"): ("vertical", "Vertical, as-manufactured"),
    ("rosito-ram2", "rho"): (
        "cubes",
        "As-built polished density cubes, 90 W, 90 J/mm³",
    ),
    ("dao-t6511", "nu"): ("model", "Forward model parameter"),
    ("cda-c10100", "nu"): ("calculated", "Assumed isotropic ratio of supplier moduli"),
    ("e3d-ram2-t6", "alpha_model"): ("expansion", "T6, unspecified expansion interval"),
}
_OPEN = frozenset(
    (
        "su-etp",
        "hu-6061-t6",
        "rong-6061",
        "yilmaz-6061",
        "ferraiuolo-c18150",
        "rosito-ram2",
        "wu-alsi10mg",
        "failla-718",
        "malmelov-625",
        "nain-316l",
        "hayward-316l",
        "chen-42",
        "chen-84",
        "bam-316l-sheet",
        "bam-316l-geometry",
        "bam-718-geometry",
    )
)
# These aggregates have no traceable single group identity. Inspect the
# individual bars or the documented historical distribution instead.
_QUARANTINE = {"bam-316l-geometry", "bam-316l-sheet", "bam-718-geometry"}
_PROCESSES = {
    "vonka-h": "solution_aged",
    "vonka-a": "solution_annealed",
    "vonka-x": "as_received",
    "wsu-ram2-t62": "hip_T62",
    "e3d-ram2-t6": "T6",
    "yilmaz-6061": "T6",
    "rosito-ram2": "as_built",
    "dao-t6511": "T6511",
    "assda-ss316": "annealed",
    "assda-ss316l": "annealed",
    "nist-srm736": "annealed",
    "hu-6061-t6": "T6",
    "ferraiuolo-c18150": "precipitation_hardened",
}
_MANUFACTURERS = {
    "aurubis-c18150": "Aurubis",
    "e3d-ram2-t6": "Elementum 3D",
    "kaiser-6061": "Kaiser Aluminum",
    "eos-alsi10mg": "EOS",
    "outokumpu-ss316": "Outokumpu",
    "outokumpu-ss316l": "Outokumpu",
    "velo3d-42": "Velo3D",
}


def _rights(src):
    if src == "moose-316":
        return (
            "Numerical correlations from MOOSE ThermalSS316Properties.C, 2024-03-08. The MOOSE source file is licensed under LGPL 2.1.",
            "https://github.com/idaholab/moose/blob/2024-03-08/COPYRIGHT",
        )
    if src in _OPEN:
        return (
            "CC BY 4.0. Attribution and scope in NOTICE.md.",
            "https://creativecommons.org/licenses/by/4.0/",
        )
    if src.startswith("snp-"):
        return (
            "NASA public use permitted. See NOTICE.md for third-party terms.",
            "https://sti.nasa.gov/disclaimers/",
        )
    if src == "nist-srm736":
        return (
            "NIST notice and attribution in NOTICE.md.",
            "https://www.nist.gov/open/license",
        )
    return (
        "Selected numerical facts only. No license to redistribute the original document is asserted. See NOTICE.md.",
        "",
    )


def _condition(src, part, series):
    base = series[0].source
    alloy = alloy_name(base.material)
    route = base.route
    state = base.condition
    kind = "literature"
    treatment = _PROCESSES.get(src, "unspecified")
    temper = ""
    steps = ()
    surface = orientation = form = ""
    aliases = ()
    if part:
        state = _SPLIT[src, series[0].key][1]
        if part == "soft":
            treatment = "soft"
        elif part == "vertical":
            treatment, orientation = "as_manufactured", "vertical"
        elif part == "cubes":
            surface, form = "polished", "cube"
    if src == "rosito-ram2" and not part:
        orientation = "horizontal"
    if any(s.origin.endswith("model") for s in series):
        route, kind = "simulation", "model"
    elif any(s.origin == "calculated" for s in series):
        kind = "calculated"
    elif src.startswith("snp-") or src == "nist-srm736":
        kind = "fit"
    elif any(s.origin == "typical" for s in series):
        kind = "typical"
    if src in ("vonka-a", "vonka-h"):
        steps = (cycle("solution anneal", 980, 1.5, "water quench"),)
        if src == "vonka-h":
            steps += (cycle("harden", 480, 5, "slow air"),)
    if src.startswith("vonka-"):
        form = "sheet"
    if treatment.startswith("T"):
        temper = treatment
    if src == "wsu-ram2-t62":
        temper = "T62"
        steps = (Step("HIP"), Step("T62"))
        aliases = ("A6061-RAM2 HIP T62", "A6061-RAM2 HIP + T62", "RAM2 HIP T62")
    if src == "yilmaz-6061":
        steps = (cycle("solution", 530, 1, "water quench"), cycle("age", 170, 6, "air"))
    if src == "nist-srm736":
        steps = (Step("anneal", 811),)
    if src == "dao-t6511" and not part:
        aliases = ("6061-T6511 Dao",)
    code = src + ("-" + part if part else "")
    return Condition(
        "table:" + code,
        f"{alloy} · {route} · {code}",
        family(alloy),
        alloy,
        route,
        treatment,
        state,
        temper=temper,
        steps=steps,
        surface=surface,
        orientation=orientation,
        form=form,
        manufacturer=_MANUFACTURERS.get(src, ""),
        sources=(src,),
        kind=kind,
        aliases=(*aliases, code),
        details=base.notes,
        compatibility="One published table scope. No assumption that a grade-level or model input applies to a particular manufactured product.",
    )


def entries(standalone):
    groups = defaultdict(list)
    for (src, key), s in sorted(standalone.items()):
        # Both 625 rows are now transcribed from the complete bulletin
        # in _nickel, preserving the legacy condition identifiers.
        if src in _QUARANTINE or src == "special-metals-625":
            continue
        part, _ = _SPLIT.get((src, key), ("", ""))
        groups[src, part].append(s)
    for (src, part), items in groups.items():
        if (
            len(
                {(s.source.route, s.source.material, s.source.condition) for s in items}
            )
            != 1
        ):
            raise DataIntegrityError(f"Split standalone conditions in {src}")
        info = _condition(src, part, items)
        if src in ("velo3d-42", "e3d-ram2-t6"):
            yield _suppliers.legacy(info)
            continue
        if src in ("yilmaz-6061", "hayward-316l"):
            yield _process_tables.legacy(info)
            continue
        if src == "eos-alsi10mg":
            from ._eos import expansion, vertical

            if part == "vertical":
                yield vertical(info)
                continue
            info = expansion(info)
        datasets = []
        if src in ("snp-718", "snp-84"):
            from .._profiles._handbook import current

            items = tuple(current(info.alloy, items))
            info = replace(
                info,
                details="100% theoretical density. Each correlation has its own validity domain. Product, lot, treatment and orientation unresolved.",
                compatibility="One NASA handbook grade model, incorporating multiple references. Values represent a theoretical-density assumption, not a measured specimen or a particular manufacturing route.",
                assumptions=(
                    "100% theoretical density, no correction for build porosity or processing history",
                ),
            )
            if src == "snp-718":
                info = replace(
                    info,
                    transitions=(
                        Transition(
                            "reported melting point",
                            1533,
                            1533,
                            src,
                            "PDF p. 77",
                            "Handbook summary value only. No two-phase or liquid model.",
                        ),
                    ),
                )
            else:
                info = replace(
                    info,
                    composition="Table 4.1.1-1, typical wt% Cr 6.53–6.72, Nb 5.64–5.82, Cu balance. Limits O 600 ppm, Fe 20 ppm and other 50 ppm.",
                )
        for s in items:
            # Dynamic tests are never aliases for quasistatic elasticity.
            if (src, s.key) in RECLASSIFIED:
                s = replace(s, key=RECLASSIFIED[src, s.key])
            rights, url = _rights(src)
            if src == "dao-t6511":
                s = replace(s, source=replace(s.source, url=ALTERNATES[src]))
            if s.source.condition != info.state or s.source.route != info.route:
                s = replace(
                    s, source=replace(s.source, condition=info.state, route=info.route)
                )
            doi = (
                s.source.url.removeprefix("https://doi.org/")
                if s.source.url.startswith("https://doi.org/")
                else ""
            )
            datasets.append(
                bind(
                    s,
                    info.id,
                    rights,
                    rights_url=url,
                    doi=doi,
                    citation=s.source.locator,
                    evidence=(
                        (
                            Evidence(
                                basis="published_handbook_point",
                                locator=s.source.locator,
                                original_value="28.59",
                                original_temperature="1367",
                                original_unit=s.unit,
                                temperature_unit="K",
                                notes="Printed table value. The published fit excludes the endpoint.",
                            ),
                        ),
                    )
                    if "published_handbook_point" in s.input_basis
                    else (),
                    **source_copy(src),
                )
            )
        if src == "inco-2980-316":
            yield _physical.shear(info, datasets[0])
        if info.kind == "model" and src != "dao-t6511":
            yield _simulation.complete(info, datasets)
        else:
            yield _physical.complete(info, datasets)
