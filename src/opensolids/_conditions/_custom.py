"""Local tables and explicit whole-property research assumptions.

All selections can be reconstructed from JSON data with the same validation
as the public constructors. Definitions never register or shadow a bundled ID.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace

from .._numeric import number, vector
from .._profiles._series import UNITS, Series, Source
from ..units import as_array_with_scalar_flag, conversion_factor
from ..validation import DataIntegrityError
from ._catalog import BOND_KEYS, CONTACT_KEYS, entry
from ._dataset import Evidence, bind
from ._identity import Condition, Step, alloy_name, digest, family
from ._profile import Profile, make
from ._select import get

_INTERFACE = CONTACT_KEYS
_LOCAL = "User-supplied. Redistribution rights unspecified."
_POINTS = frozenset(
    (
        "sigma_y",
        "sigma_uts",
        "joint_uts",
        "joint_yield_02",
        "joint_elongation",
        "joint_reduction_of_area",
        "joint_compressive_yield",
        "joint_shear",
        "compressive_yield",
        "shear_strength",
        "elongation",
        "reduction_of_area",
        "J_Ic",
        "fracture_toughness",
        "vickers_hardness",
        "rockwell_b",
        "rockwell_c",
        "roughness_Ra",
        "sigma_y_model",
        "brinell_hardness",
        "fatigue_cycles",
        "tmf_cycles",
        "stress_at_005",
        "sigma_y_02",
        "uniform_elongation",
    )
)
_METADATA = frozenset(
    (
        "temper",
        "variant",
        "orientation",
        "reported_designation",
        "composition",
        "form",
        "surface",
        "manufacturer",
        "build_direction",
        "grain_orientation",
        "work_history",
        "prior_exposure",
        "relative_density",
        "porosity",
        "details",
    )
)


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Supply nonempty {label}")
    return value.strip()


def _assumptions(items):
    if isinstance(items, str):
        items = (items,)
    return tuple(_text(t, "assumption") for t in items)


def _parameters(parameters):
    if not isinstance(parameters, Mapping):
        raise TypeError("Process parameters must map names to strings including units")
    rows = tuple(
        sorted(
            (_text(k, "parameter"), _text(v, "parameter value"))
            for k, v in parameters.items()
        )
    )
    if len(dict(rows)) != len(rows):
        raise ValueError("Duplicate process parameter")
    return rows


def _step(s):
    if not isinstance(s, Step):
        raise TypeError("Use a sequence of Step objects")
    _text(s.operation, "operation")
    for x in (s.temperature_K, s.duration_s):
        if x is not None and number(x, "cycle", minimum=0) == 0:
            raise ValueError("Use positive temperatures and dwell times")
    if not all(isinstance(v, str) for v in (s.details, s.cooling)):
        raise ValueError("Use text for cycle details and cooling")
    return asdict(s)


@dataclass(frozen=True, slots=True)
class Table:
    key: str
    temperatures: tuple[float, ...]
    values: tuple[float, ...]
    unit: str
    method: str
    reference_K: float | None
    locator: str
    uncertainty: tuple[float, ...]
    uncertainty_kind: str
    n: int | None


def table(
    key,
    T,
    values,
    units=None,
    *,
    method="point",
    reference_K=None,
    locator="local table",
    uncertainty=None,
    uncertainty_kind="",
    n=None,
):
    """Define one segment. T is an increasing vector of Kelvin or an absolute Pint quantity.

    Points are isolated unless linear interpolation is explicitly chosen.
    Strength and failure measurements always remain discrete.
    """
    if not isinstance(key, str) or key not in UNITS:
        raise ValueError(f"Unknown property {key!r}")
    t, scalar = as_array_with_scalar_flag(T)
    if scalar or t.ndim != 1 or not t.size or t[0] <= 0 or (t[1:] <= t[:-1]).any():
        raise ValueError("Supply a strictly increasing vector of positive temperatures")
    unit = UNITS[key] if units is None else units
    factor = conversion_factor(unit, UNITS[key])
    v = vector(values, "property values", length=t.size)
    if method not in ("point", "linear") or (
        method == "linear" and (len(t) < 2 or key in _POINTS)
    ):
        raise ValueError(
            "Use point, or linear on a non-strength table with at least two rows"
        )
    if key == "eps_th" and (v * factor <= -1).any():
        raise ValueError("Thermal strain implies nonpositive length")
    if reference_K is not None:
        reference_K = number(reference_K, "reference_K", minimum=0)
    if key in ("eps_th", "alpha_mean") and reference_K is None:
        raise ValueError("A strain or mean expansion table requires reference_K")
    if key == "alpha_mean" and t[0] <= reference_K <= t[-1]:
        raise ValueError(
            "Invalid mean expansion interval. Keep endpoints on one side of the reference"
        )
    if key not in ("eps_th", "alpha_mean", "alpha") and reference_K is not None:
        raise ValueError("A length reference applies only to expansion or strain")
    if n is not None and (type(n) is not int or n < 1):
        raise ValueError("Use an integer specimen count of at least one")
    u = ()
    if uncertainty is not None:
        uncertainty_kind = _text(uncertainty_kind, "uncertainty definition")
        u = tuple(vector(uncertainty, "uncertainty", length=t.size).tolist())
        if min(u) < 0:
            raise ValueError("Negative uncertainty")
    elif uncertainty_kind != "":
        raise ValueError("Specify uncertainty in the table units")
    return Table(
        key,
        tuple(t.tolist()),
        tuple(v.tolist()),
        unit,
        method,
        reference_K,
        _text(locator, "locator"),
        u,
        uncertainty_kind,
        n,
    )


def _rebuild_table(
    key,
    temperatures,
    values,
    unit,
    method,
    reference_K,
    locator,
    uncertainty,
    uncertainty_kind,
    n,
):
    return table(
        key,
        temperatures,
        values,
        unit,
        method=method,
        reference_K=reference_K,
        locator=locator,
        uncertainty=uncertainty or None,
        uncertainty_kind=uncertainty_kind,
        n=n,
    )


def _fields(data):
    if not isinstance(data, dict) or set(data) - _METADATA:
        raise ValueError(f"Expected condition fields from {sorted(_METADATA)}")
    fields = {}
    for key, value in data.items():
        if key in ("relative_density", "porosity"):
            value = number(value, key, minimum=0)
            if value > 1:
                raise ValueError(f"{key} must be a fraction")
            fields[key] = value
        else:
            fields[key] = _text(value, key)
    return fields


def _datasets(c, records, src, url, rights, revision):
    if not records:
        raise ValueError("Supply at least one property table")
    if url is None:
        url = "urn:opensolids:user:" + revision
    else:
        url = _text(url, "HTTPS source")
    rights = _text(rights, "data terms")
    for record in records:
        r = _rebuild_table(**record)
        if (r.key in BOND_KEYS) != (c.kind == "bonded_pair"):
            raise ValueError("Joint measurements belong only to a bonded material pair")
        if (r.key in _INTERFACE) != (c.kind == "interface"):
            raise ValueError("Contact properties belong only to a material pair")
        source = Source(
            src,
            c.alloy,
            c.route,
            c.state,
            url,
            r.locator,
            "User input. " + c.compatibility,
            "user_supplied",
        )
        series = Series(
            source,
            "sigma_y" if r.key == "sigma_y_02" else r.key,
            r.unit,
            r.temperatures,
            r.values,
            "user_points" if r.method == "point" else "user_linear",
            reference_K=r.reference_K,
            revision=revision,
        )
        factor = conversion_factor(r.unit, UNITS[r.key])
        ev = tuple(
            (
                Evidence(
                    basis="user_supplied",
                    yield_definition="0.2% offset"
                    if r.key in ("sigma_y_02", "joint_yield_02")
                    else "",
                    locator=r.locator,
                    n=r.n,
                    original_unit=r.unit,
                    original_temperature=str(t),
                    temperature_unit="K",
                    original_value=str(value),
                    uncertainty_SI=r.uncertainty[i] * factor if r.uncertainty else None,
                    uncertainty_kind=r.uncertainty_kind,
                ),
            )
            for i, (t, value) in enumerate(zip(r.temperatures, r.values, strict=True))
        )
        yield bind(
            series,
            c.id,
            rights,
            citation=src,
            evidence=ev,
            source_sha256=revision,
            source_hash_basis="Canonical user-supplied definition, including the declared source and data terms.",
        )


def _items(tables):
    if isinstance(tables, Table):
        tables = (tables,)
    items = []
    for t in tables:
        if not isinstance(t, Table):
            raise TypeError("Use table() for each segment")
        items.append(asdict(t))
    return items


def custom(
    name,
    tables,
    *,
    process,
    condition,
    source,
    alloy=None,
    steps=(),
    parameters=None,
    assumptions=(),
    url=None,
    rights=_LOCAL,
    **metadata,
):
    """Create a local engineering condition with one documented material history."""
    return _make(
        {
            "kind": "user",
            "name": name,
            "alloy": name if alloy is None else alloy,
            "process": process,
            "condition": condition,
            "source": source,
            "url": url,
            "rights": rights,
            "tables": _items(tables),
            "steps": [_step(s) for s in steps],
            "parameters": {} if parameters is None else parameters,
            "assumptions": _assumptions(assumptions),
            "metadata": _fields(metadata),
        }
    )


def _component(m):
    if isinstance(m, str):
        m = get(m)
    if not isinstance(m, Profile) or m.identity.kind in (
        "interface",
        "bonded_pair",
        "composite",
    ):
        raise TypeError("Choose a single bundled or user material condition")
    return {
        "condition_id": m.id,
        "revision": m.revision,
        "interpolation": m.interpolation,
        **({"source_filter": m.source_filter} if m.source_filter else {}),
        "definition": json.loads(m._definition) if m._definition else None,
    }


def _resolve(condition_id, revision, interpolation, definition, source_filter=None):
    if definition is None:
        m = get(condition_id, interpolation=interpolation, source=source_filter)
    elif isinstance(definition, dict) and definition.get("kind") == "user":
        m = _make(definition)
    else:
        raise DataIntegrityError("Nested composites and interfaces are not supported")
    if m.identity.kind in ("interface", "bonded_pair", "composite"):
        raise DataIntegrityError("Nested composites and interfaces are not supported")
    if (m.id, m.revision, m.interpolation, m.source_filter) != (
        condition_id,
        revision,
        interpolation,
        source_filter,
    ):
        raise DataIntegrityError("Changed component or unsupported definition")
    return m


def composite(name, properties, *, assumptions):
    """Select one whole property per source condition, preserving every gap and source ID."""
    if not isinstance(properties, Mapping):
        raise TypeError("Map property names to fixed conditions")
    return _make(
        {
            "kind": "composite",
            "name": name,
            "assumptions": _assumptions(assumptions),
            "components": {key: _component(m) for key, m in properties.items()},
        }
    )


def _combine(key, name, components, assumptions):
    if not assumptions or not components:
        raise ValueError(
            "An experimental composite requires properties and explicit assumptions"
        )
    data = []
    for prop, ref in sorted(components.items()):
        m = _resolve(**ref)
        if not any(d.temperatures and prop in d.selection_keys for d in m.datasets):
            raise ValueError(f"No temperature-indexed {prop} from {m.id}")
        for d in m.datasets:
            if prop in d.selection_keys and d.temperatures:
                data.append(
                    replace(
                        d, owner=key, component_id=m.id, component_hash=d.dataset_hash
                    )
                )
    c = Condition(
        key,
        name,
        "Experimental",
        "Composite",
        "experimental",
        "composite",
        "Experimental composite",
        "whole property",
        kind="composite",
        assumptions=assumptions,
        sources=tuple(dict.fromkeys(d.source.identifier for d in data)),
        compatibility="The user selected each entire property independently. No common physical material is asserted.",
    )
    return entry(c, tuple(data))


def compile_definition(spec):
    kind = spec["kind"]
    revision = digest(spec)
    key = kind + ":" + revision
    name = _text(spec["name"], "material name")
    assumptions = _assumptions(spec["assumptions"])
    if kind == "composite":
        return _combine(key, name, spec["components"], assumptions)
    src = _text(spec["source"], "source identifier")
    route = _text(spec["process"], "manufacturing process")
    state = _text(spec["condition"], "post-processing or contact condition")
    if kind == "user":
        grade = alloy_name(_text(spec["alloy"], "grade"))
        steps = tuple(Step(**_step(Step(**s))) for s in spec["steps"])
        c = Condition(
            key,
            name,
            family(grade),
            grade,
            route,
            state,
            state,
            kind=kind,
            sources=(src,),
            compatibility="All tables are declared by the user to describe this one condition.",
            steps=steps,
            parameters=_parameters(spec["parameters"]),
            assumptions=assumptions,
            **_fields(spec["metadata"]),
        )
    elif kind == "interface":
        from ._interface import pair_identity

        c = pair_identity(key, name, route, state, src, assumptions, spec)
    else:
        raise ValueError("Unknown custom definition type")
    return entry(
        c,
        tuple(_datasets(c, spec["tables"], src, spec["url"], spec["rights"], revision)),
    )


def _make(spec):
    definition = json.dumps(
        spec, sort_keys=True, allow_nan=False, separators=(",", ":")
    )
    return make(
        compile_definition(json.loads(definition)),
        mode="engineering",
        definition=definition,
    )


def restore_experimental(body):
    return _make(body["definition"])
