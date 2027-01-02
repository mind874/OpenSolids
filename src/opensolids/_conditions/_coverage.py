"""Interval algebra for a fixed selection. Temperature support is distinct from qualification."""

from __future__ import annotations

from dataclasses import asdict
from types import MappingProxyType

from .._profiles._series import UNITS
from .._version import __version__
from ._profile import coordinates

DEFAULT_PROPERTIES = ("k", "cp", "rho", "E", "nu", "eps_th", "sigma_y")
ANALYSES = MappingProxyType(
    {
        "steady_thermal": ("k",),
        "transient_thermal": ("k", "cp", "rho"),
        "linear_elastic": ("E", "nu"),
        "thermoelastic": ("E", "nu", "eps_th"),
        "yield": ("sigma_y",),
        "yield_02": ("sigma_y_02",),
        "elastoplastic": ("E", "nu", "sigma_y", "stress_strain", "hardening"),
        "fatigue": ("fatigue",),
        "creep": ("creep",),
        "rupture": ("rupture",),
        "creep_fatigue": ("creep_fatigue",),
    }
)
_EXTERNAL = frozenset(
    (
        "stress_strain",
        "hardening",
        "fatigue",
        "creep",
        "rupture",
        "creep_fatigue",
        "creep_rate",
    )
)
_ANALYSIS_KEYS = tuple(dict.fromkeys(k for row in ANALYSES.values() for k in row))


def bounds(span, series):
    """Allow Kelvin numbers, a vector quantity or two scalar absolute quantities."""
    if (
        isinstance(span, (list, tuple))
        and len(span) == 2
        and any(hasattr(t, "magnitude") for t in span)
    ):
        pair = [coordinates(v, series) for v in span]
        if not all(s for _, s in pair):
            raise ValueError("Expected scalar temperature endpoints")
        lo, hi = (k.item() for k, _ in pair)
    else:
        values, _ = coordinates(span, series)
        if values.shape != (2,):
            raise ValueError("temperature_range must contain two temperatures")
        lo, hi = map(float, values)
    if hi < lo:
        raise ValueError("temperature_range is reversed")
    return lo, hi


def domain(series):
    """Closed supported sets, including singletons. No tolerance at the edges."""
    rows = []
    for d in series:
        if d.method == "point":
            rows.extend((t, t) for t in d.temperatures)
        elif d.temperatures:
            rows.append((d.temperatures[0], d.temperatures[-1]))
    return sorted(rows)


def _split_coverage(rows):
    return {
        "intervals_K": [[a, b] for a, b in rows if a != b],
        "points_K": [a for a, b in rows if a == b],
    }


def intersect(a, b):
    both = []
    i = j = 0
    while i < len(a) and j < len(b):
        x, y = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if x <= y:
            both.append((x, y))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return both


def gaps(window, clipped):
    """Return exact open/closed holes. Never invent an epsilon on either side."""
    left, hi = window
    include = True
    missing = []
    for a, b in clipped:
        if a > left:
            missing.append(
                {
                    "min_K": left,
                    "max_K": a,
                    "include_min": include,
                    "include_max": False,
                }
            )
        left, include = b, False
    if left < hi or include:
        missing.append(
            {"min_K": left, "max_K": hi, "include_min": include, "include_max": True}
        )
    return missing


def branches(series, window):
    # NIST piecewise fits use the high branch at the join. NASA's density
    # fit uses the low one. Both are defined, but their one-sided limits differ.
    lo, hi = window
    return sorted(
        {
            t
            for s in series
            for t in s.breakpoints_K
            if (lo <= t < hi if s.method == "handbook" else lo < t <= hi)
        }
    )


def supplies(datasets, keys, span):
    """Find at least one shared coordinate, or require the whole given window.

    Use the same support, interval algebra and temperature conversion as report().
    Never infer a common grid from the presence of several property names.
    """
    if span is None and not keys:
        return True
    if span is not None:
        lo, hi = window = bounds(span, datasets)
        if not keys:
            return any(
                any(a <= lo and hi <= b for a, b in domain((d,)))
                and not branches((d,), window)
                for d in datasets
            )
    shared = None
    for k in keys:
        group = tuple(d for d in datasets if k in d.selection_keys)
        supported = domain(group)
        if span is not None:
            if not any(a <= lo and hi <= b for a, b in supported) or branches(
                group, window
            ):
                return False
        else:
            shared = supported if shared is None else intersect(shared, supported)
            if not shared:
                return False
    return True


def _coverage(rows, window, breaks, require_continuous):
    clipped = intersect(rows, [window])
    holes = gaps(window, clipped)
    ends = bool(clipped and clipped[0][0] == window[0] and clipped[-1][1] == window[1])
    continuous = not holes and not breaks
    return dict(
        **_split_coverage(clipped),
        missing_K=holes,
        internal_gaps_K=[
            gap for gap in holes if not gap["include_min"] and not gap["include_max"]
        ],
        discontinuities_K=breaks,
        continuous=continuous,
        endpoints_supported=ends,
        supported=continuous if require_continuous else ends,
        status="full" if continuous else "partial" if clipped else "unavailable",
    )


def _uncertainty(d):
    for index, group in enumerate(d.evidence):
        for e in group:
            if (
                e.uncertainty_SI is not None
                or e.reading_allowance
                or e.statistic
                or e.n
            ):
                yield dict(
                    temperature_K=d.temperatures[index] if d.temperatures else None,
                    **{
                        k: getattr(e, k)
                        for k in (
                            "row_id",
                            "statistic",
                            "n",
                            "uncertainty_SI",
                            "uncertainty_kind",
                            "reading_allowance",
                            "sampling_restriction",
                            "specimen_id",
                        )
                    },
                )


def _details(d):
    return dict(
        dataset_hash=d.dataset_hash,
        numerical_hash=d.numerical_hash,
        source=d.source.identifier,
        condition_id=d.owner,
        **({"lower_95_model": d.lower_95_model} if d.lower_95_model else {}),
        relative_uncertainty=d.relative_uncertainty,
        relative_uncertainty_kind=d.relative_uncertainty_kind,
        component_id=d.component_id or None,
        component_hash=d.component_hash or None,
        method=d.method,
        origin=d.origin,
        basis=list(d.basis),
        reference_K=d.reference_K,
        locator=d.source.locator,
        url=d.source.url,
        limitations=d.source.notes,
        test_method=d.source.test_method,
        rights=d.rights,
        rights_url=d.rights_url,
        doi=d.doi,
        citation=d.citation,
        source_sha256=d.source_sha256,
        source_hash_basis=d.source_hash_basis,
        breakpoints_K=list(d.breakpoints_K),
        **_split_coverage(domain((d,))),
        yield_definition=["0.2% offset"]
        if d.origin == "ellis_fit" and d.key == "sigma_y"
        else sorted(
            {e.yield_definition for g in d.evidence for e in g if e.yield_definition}
        ),
    )


def _key_report(profile, key, data, window, continuous, allow):
    blocked = profile.identity.kind == "composite" and not allow
    rows = [] if blocked else domain(data)
    result = _coverage(
        rows, window, [] if blocked else branches(data, window), continuous
    )
    reasons = []
    if blocked:
        reasons.append("composite_excluded")
    elif not data:
        reasons.append(
            "offset_not_confirmed"
            if key == "sigma_y_02" and any(s.key == "sigma_y" for s in profile.datasets)
            else "constitutive_model_required"
            if key in _EXTERNAL
            else "strain_rate_required"
            if profile.id.startswith("study:ellis12-84-sheet-")
            and key in profile.identity.evidence_properties
            else "evidence_only"
            if key in profile.identity.evidence_properties
            else "missing_property"
        )
    elif not rows:
        reasons.append("nominal_only")
    elif result["status"] == "unavailable":
        reasons.append("outside_support")
    else:
        if result["missing_K"]:
            reasons.append(
                "point_only" if all(a == b for a, b in rows) else "incomplete_range"
            )
        if result["internal_gaps_K"]:
            reasons.append("internal_gap")
        if result["discontinuities_K"]:
            reasons.append("branch_discontinuity")
    stats = [u for d in data for u in _uncertainty(d)]
    result.update(
        units=UNITS.get(key),
        basis=list(dict.fromkeys(tag for d in data for tag in d.basis)),
        simulation_input=any(
            d.origin.endswith("model")
            or d.key == "sigma_y_model"
            or d.method == "handbook"
            or "published_handbook_point" in d.input_basis
            for d in data
        ),
        reasons=reasons,
        full_domain=_split_coverage(rows),
        interpolation=sorted(
            {d.method for d in data if d.method in ("linear", "secant")}
        ),
        sources=list(dict.fromkeys(d.source.identifier for d in data)),
        datasets=[_details(d) for d in data],
        source_transitions=[],
        uncertainty=stats,
        has_reported_uncertainty=any(u["uncertainty_SI"] is not None for u in stats)
        or any(
            d.relative_uncertainty is not None or d.lower_95_model is not None
            for d in data
        ),
        compatible=bool(rows) and profile.identity.kind != "composite",
    )
    return rows, result


def _user_models(profile, models):
    if not models:
        return {}
    from .._constitutive import _Bound, restore_model

    bound = {}
    for m in models:
        if not isinstance(m, _Bound):
            raise TypeError(
                "Use a calibrated opensolids.mechanics model with isothermal temperature support"
            )
        validated = restore_model(profile, m.snapshot())
        for prop in validated.properties:
            if prop in bound:
                raise ValueError(f"Select only one {prop} law")
            bound[prop] = validated
    return bound


def report(
    profile, temperature_range, properties, require_continuous, allow_proxies, models=()
):
    if not isinstance(require_continuous, bool) or not isinstance(allow_proxies, bool):
        raise TypeError("require_continuous and allow_proxies require booleans")
    if isinstance(properties, (str, bytes, dict)):
        raise TypeError("Supply a sequence of property keys")
    keys = DEFAULT_PROPERTIES if properties is None else tuple(properties)
    if not keys:
        raise ValueError("Select at least one property")
    for k in keys:
        if not isinstance(k, str) or (k not in UNITS and k not in _EXTERNAL):
            raise ValueError(f"Unknown property {k!r}")
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate property request")
    data = profile.datasets
    window = bounds(temperature_range, data)
    calibrated = _user_models(profile, models)
    domains = {}
    results = {}
    for key in dict.fromkeys((*keys, *_ANALYSIS_KEYS)):
        rows = tuple(s for s in data if key in s.selection_keys)
        domains[key], results[key] = _key_report(
            profile, key, rows, window, require_continuous, allow_proxies
        )
        if key in calibrated:
            m = calibrated[key]
            domains[key] = m.domain()
            result = _coverage(domains[key], window, [], require_continuous)
            reasons = (
                []
                if result["continuous"]
                else (
                    ["outside_support"]
                    if result["status"] == "unavailable"
                    else ["incomplete_range"]
                )
            )
            if result["internal_gaps_K"]:
                reasons.append("internal_gap")
            results[key].update(
                **result,
                model=m.snapshot(),
                basis=["constitutive_model"],
                simulation_input=True,
                compatible=True,
                reasons=reasons,
                sources=[m.source],
                full_domain=_split_coverage(domains[key]),
                interpolation=[m.interpolation] if m.interpolation == "linear" else [],
            )

    def common(selected):
        shared = [window]
        breaks = set()
        for k in selected:
            shared = intersect(shared, domains[k])
            breaks.update(results[k]["discontinuities_K"])
        result = _coverage(shared, window, sorted(breaks), require_continuous)
        result.update(
            required=list(selected),
            model_inputs=[k for k in selected if results[k]["simulation_input"]],
            missing_properties=[k for k in selected if not results[k]["supported"]],
        )
        return result

    joint = common(keys)
    experimental = profile.identity.kind == "composite"
    response = {
        "schema": "opensolids.coverage/1",
        "code_version": __version__,
        "condition_id": profile.id,
        "identity": profile.identity.as_dict(),
        "revision": profile.revision,
        "temperature_range_K": list(window),
        "require_continuous": require_continuous,
        "allow_proxies": allow_proxies,
        "scope": "closed_interval"
        if require_continuous
        else "requested_endpoints_only",
        "supported": joint["supported"],
        "continuous": joint["continuous"],
        "status": joint["status"],
        "condition_compatible": not experimental,
        "compatibility": profile.identity.compatibility,
        "experimental_composite": experimental,
        "phase_events": [
            {
                **asdict(t),
                "range_relation": "above" if window[0] > t.maximum_K else "intersects",
            }
            for t in profile.identity.transitions
            if window[1] >= t.minimum_K
        ],
        "property_compatible": all(results[k]["compatible"] for k in keys),
        "source_transitions": [],
        "interpolation": profile.interpolation,
        "properties": {k: results[k] for k in keys},
        "common": joint,
        "analyses": {a: common(deps) for a, deps in ANALYSES.items()},
        "design_allowable": False,
        "limitations": [
            "Numerical coverage checks only the listed inputs. Check direction, loading, exposure history, reference temperature and uncertainty before use.",
            "Linear elasticity here requires static E and nu. Yield uses the source definition. Fatigue, plasticity and creep require independent models.",
            "A source interval does not establish phase stability, allowable lifetime or statistical qualification.",
            "Review model_inputs for assumptions supplied by numerical models. Published regressions and measurements retain their own basis labels.",
        ],
    }

    if available := profile.published_models():
        response["published_models"] = [model.snapshot() for model in available]
    if calibrated:
        response["user_models"] = {k: m.snapshot() for k, m in calibrated.items()}
        response["limitations"].append(
            "User models are isothermal and uniaxial. Only their temperature domains were checked. Verify all loading bounds and coefficient consistency separately."
        )
    return response


def check_coverage(
    material,
    temperature_range,
    properties=None,
    *,
    require_continuous=True,
    allow_proxies=False,
    models=(),
    **selection,
):
    """Check a condition ID, a selected material or a fully specified query."""
    if isinstance(material, str):
        from ._select import get

        material = get(material, **selection)
    elif selection:
        raise ValueError(
            "Selection filters require a name, not an already bound material"
        )
    return material.check_coverage(
        temperature_range,
        properties,
        require_continuous=require_continuous,
        allow_proxies=allow_proxies,
        models=models,
    )
