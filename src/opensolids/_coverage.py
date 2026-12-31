"""Discover family coverage without evaluating, combining or substituting conditions."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import pint

from . import observations
from ._version import __version__
from .canonical_catalog import (
    AM_ROUTES,
    AMBIGUOUS,
    FAMILY_FITS,
    normalize_lookup_key,
    route_matches,
)
from .registry import AmbiguousMaterialError, ProviderRegistry, default_registry
from .units import CANONICAL_UNITS, as_array_with_scalar_flag


def _scope(reg, query, route):
    key = normalize_lookup_key(query)
    if key in AMBIGUOUS:
        if (
            isinstance(route, str)
            and route.upper() in AM_ROUTES
            and key
            in {
                "6061",
                "al6061",
                "al 6061",
                "aa6061",
                "aluminum 6061",
                "aluminium 6061",
            }
        ):
            # The untempered AM study has no basis for either T6 or T6511.
            return "Al6061", True
        raise AmbiguousMaterialError(query, AMBIGUOUS[key])
    spec = reg.canonical_specs.get(reg.canonical_lookup.get(key))
    if spec is not None:
        if spec.provider_id is not None and spec.id not in FAMILY_FITS:
            raise ValueError(
                "Supply the family for coverage. Use describe() for one specific condition or fit."
            )
        return spec.family, spec.route == "AM"
    matches = {
        s.family
        for s in reg.canonical_specs.values()
        if normalize_lookup_key(s.family) == key
    }
    if len(matches) != 1:
        raise KeyError(f"Unknown family {query!r}. Use search() to discover families.")
    return matches.pop(), False


def _support(hit, curve, matched):
    return {
        "id": hit.id,
        "condition_id": hit.condition_id,
        "grade": hit.grade,
        "route": hit.route,
        "process_variant": hit.process_variant,
        "orientation": hit.orientation,
        "form": hit.form,
        "state": hit.state,
        "surface": hit.surface,
        "revision": hit.data_revision,
        "source_id": curve.source_ref.source_id if curve.source_ref else None,
        "model": curve.model_type,
        "unit": curve.units,
        "interval_K": [curve.valid_T_min, curve.valid_T_max]
        if curve.temperatures is None
        else None,
        "temperatures_K": list(curve.temperatures)
        if curve.temperatures is not None
        else None,
        "matches": matched,
    }


def _reference_grid(support):
    """Summarize coordinates, never bridge conditions or fill an interval."""
    points = sorted({t for r in support for t in r["temperatures_K"] or ()})
    fits = sum(r["interval_K"] is not None for r in support)
    if fits:
        kind = "mixed" if points else "continuous"
    elif len(points) > 1:
        kind = "discrete"
    else:
        kind = "single_temperature" if points else "none"
    return {"kind": kind, "temperatures_K": points, "continuous_fits": fits}


def coverage(
    family: str,
    *,
    property_key: str | None = None,
    route: str | None = None,
    temperature=None,
    registry: ProviderRegistry | None = None,
) -> dict:
    """Return model support and separate counts of packaged observations for a family.

    Supply at most one test temperature. RT and unknown are literal observation
    labels. reference_grid summarizes the full requested family and route, even
    with a temperature filter. Only matching support entries identify individual
    conditions at that temperature. No property is evaluated.
    """
    reg = registry if registry is not None else default_registry()
    name, am_only = _scope(reg, family, route)
    if route is not None:
        if not isinstance(route, str) or not route.strip():
            raise ValueError("Supply an explicit route")
        am_only = am_only or route.upper() == "AM"
        if am_only and route.upper() not in AM_ROUTES:
            raise ValueError("Route contradicts the requested AM identity")
    label = None
    target = None
    input_magnitude = None
    input_unit = None
    if isinstance(temperature, str):
        if temperature not in ("RT", "unknown"):
            raise ValueError("Supply a scalar absolute temperature, RT or unknown")
        label = temperature
    elif temperature is not None:
        kelvin, scalar = as_array_with_scalar_flag(temperature)
        if not scalar:
            raise ValueError("Coverage requires a single test temperature")
        target = float(kelvin[0])
        # A temperature in a source scale can match a different set of rows
        # from its rounded Kelvin representation. Keep the user's coordinate.
        if isinstance(temperature, pint.Quantity):
            input_magnitude = float(np.asarray(temperature.magnitude).item())
            input_unit = str(temperature.units)
        else:
            input_magnitude = target
            input_unit = "K"
    db = observations.bundled()
    recognized = CANONICAL_UNITS.keys() | {row.property for row in db.find()}
    if property_key is not None and (
        not isinstance(property_key, str) or property_key not in recognized
    ):
        raise ValueError(f"Unknown property {property_key!r}")

    def applicable(process, variant=None):
        if am_only and not route_matches(process, "AM"):
            return False
        return route_matches(process, route, variant)

    models = defaultdict(list)
    for hit in reg.search("", family=name):
        if not applicable(hit.route, hit.process_variant):
            continue
        mat = reg.material(hit.id)
        for prop in hit.property_coverage:
            if property_key is not None and prop != property_key:
                continue
            curve = mat.curve(prop)
            matched = label is None and (target is None or curve.supports(temperature))
            models[prop].append(_support(hit, curve, bool(matched)))

    rows = defaultdict(list)
    # Keep total, unknown and RT counts even if a numerical filter matches nothing.
    for item in db.find(material=name):
        if applicable(item.condition.route):
            rows[item.property].append(item)
    selected = None
    if temperature is not None:
        selected = {r.row_id for r in db.find(material=name, temperature=temperature)}
    report = {}
    keys = (
        [property_key]
        if property_key is not None
        else [*CANONICAL_UNITS, *sorted(set(rows) - CANONICAL_UNITS.keys())]
    )
    for prop in keys:
        refs = models[prop]
        matches = sorted(r["id"] for r in refs if r["matches"])
        total = rows[prop]
        matching = [r for r in total if selected is None or r.row_id in selected]
        held = [r for r in matching if r.held]
        if matches:
            state = "reference"
        elif len(matching) > len(held):
            state = "observations_only"
        elif held:
            state = "held_only"
        elif total or refs:
            state = "temperature_unavailable"
        else:
            state = "missing"
        unheld_K = {r.T_K for r in total if not r.held and r.T_K is not None}
        held_K = {r.T_K for r in total if r.held and r.T_K is not None}
        report[prop] = {
            "status": state,
            "reference_ids": matches,
            "support": refs,
            "reference_grid": _reference_grid(refs),
            "observations": {
                "total": len(total),
                "held_total": sum(r.held for r in total),
                "room_temperature": sum(r.temperature_kind == "RT" for r in total),
                "unknown_temperature": sum(
                    r.temperature_kind == "unknown" for r in total
                ),
                "unheld_room_temperature": sum(
                    r.temperature_kind == "RT" and not r.held for r in total
                ),
                "unheld_unknown_temperature": sum(
                    r.temperature_kind == "unknown" and not r.held for r in total
                ),
                "temperatures_K": sorted(unheld_K | held_K),
                "unheld_temperatures_K": sorted(unheld_K),
                "held_only_temperatures_K": sorted(held_K - unheld_K),
                "matching": len(matching),
                "matching_temperatures_K": sorted(
                    {r.T_K for r in matching if r.T_K is not None}
                ),
                "held_matching": len(held),
                "condition_ids": sorted({r.condition_id for r in matching}),
                "grades": sorted({r.condition.grade for r in matching}),
                "routes": sorted({r.condition.route for r in matching}),
                "states": sorted({r.condition.state for r in matching}),
                "orientations": sorted({r.condition.orientation for r in matching}),
                "basis": sorted({r.basis for r in matching}),
                "flags": sorted({flag for r in matching for flag in r.flags}),
                "methods": sorted({r.method for r in matching if r.method}),
                "source_ids": sorted({r.source_id for r in matching}),
                "hold_ids": sorted({key for r in held for key in r.holds}),
            },
        }
    return {
        "purpose": "discovery",
        "query": family,
        "family": name,
        "route": route,
        "am_only": am_only,
        "property_key": property_key,
        "temperature_K": target,
        "temperature_input_magnitude": input_magnitude,
        "temperature_input_unit": input_unit,
        "temperature_label": label,
        "properties": report,
        "code_version": __version__,
        "observation_revision": db.revision,
    }
