"""Contact data belong to a particular ordered pair and interface state."""

from __future__ import annotations

import json

from .._numeric import number
from .._profiles._profile import NoEstimateError
from ._catalog import BOND_KEYS
from ._custom import (
    _INTERFACE,
    _LOCAL,
    _assumptions,
    _component,
    _items,
    _make,
    _parameters,
    _resolve,
    _step,
    _text,
)
from ._identity import Condition, Step


def _pressure(x):
    return None if x is None else number(x, "pressure_Pa", minimum=0)


def _roughness(values, measure):
    if values is None:
        if measure is not None:
            raise ValueError(
                "Specify roughness readings together with the roughness measure"
            )
        return None, None
    a, b = values
    if a is None and b is None:
        raise ValueError("Use roughness_m=None for unreported roughness")
    pair = tuple(
        None if x is None else number(x, "roughness_m", minimum=0) for x in (a, b)
    )
    return pair, _text(measure, "roughness measure such as Ra or Rq")


def interface(
    first,
    second,
    tables,
    *,
    process,
    condition,
    source,
    pressure_Pa,
    roughness_m,
    roughness_measure=None,
    parameters=None,
    steps=(),
    assumptions=(),
    url=None,
    rights=_LOCAL,
    name=None,
):
    """Define fixed contact data or whole-coupon properties of a bonded pair.

    Use a new pair for each pressure or surface state. Supply None for inapplicable or
    unknown pressure or roughness. A roughness pair follows the order of the materials.
    Choose one contact property, or joint_* measurements for a bonded coupon.
    """
    a, b = _component(first), _component(second)
    if name is None:
        name = f"{_resolve(**a).identity.name} / {_resolve(**b).identity.name}"
    rough, measure = _roughness(roughness_m, roughness_measure)
    return _make(
        {
            "kind": "interface",
            "name": name,
            "first": a,
            "second": b,
            "process": process,
            "condition": condition,
            "source": source,
            "url": url,
            "rights": rights,
            "tables": _items(tables),
            "steps": [_step(s) for s in steps],
            "pressure_Pa": _pressure(pressure_Pa),
            "roughness_m": rough,
            "roughness_measure": measure,
            "parameters": {} if parameters is None else parameters,
            "assumptions": _assumptions(assumptions),
        }
    )


def pair_identity(key, name, route, state, src, assumptions, spec):
    materials = [_resolve(**spec[face]) for face in ("first", "second")]
    properties = {record["key"] for record in spec["tables"]}
    joint = bool(properties) and properties <= BOND_KEYS
    if not joint and (not properties <= _INTERFACE or len(properties) != 1):
        raise ValueError(
            "Provide one contact property or only bonded coupon measurements"
        )
    pressure = _pressure(spec["pressure_Pa"])
    rough, measure = _roughness(spec["roughness_m"], spec["roughness_measure"])
    fixed = {side: m.id for side, m in zip(("first", "second"), materials, strict=True)}
    if pressure is not None:
        fixed["pressure"] = f"{pressure} Pa"
        fixed["pressure_Pa"] = str(pressure)
    if rough is not None:
        fixed["roughness_measure"] = measure
        for side, x in zip(("first", "second"), rough, strict=True):
            if x is not None:
                fixed[side + "_roughness"] = f"{x} m"
    params = dict(_parameters(spec["parameters"]))
    if params.keys() & {
        "first",
        "second",
        "first_roughness",
        "second_roughness",
        "pressure",
        "pressure_Pa",
        "roughness_measure",
    }:
        raise ValueError("Use the dedicated pair, pressure and roughness fields")
    fixed.update(params)
    steps = tuple(Step(**_step(Step(**s))) for s in spec["steps"])
    grade = " / ".join(m.identity.alloy for m in materials)
    return Condition(
        key,
        name,
        "Interface",
        grade,
        route,
        state,
        state,
        kind="bonded_pair" if joint else "interface",
        steps=steps,
        parameters=_parameters(fixed),
        assumptions=assumptions,
        sources=(src,),
        compatibility="Whole bonded coupon supplied by the user. Valid only for the declared pair and geometry."
        if joint
        else "User-supplied interface between two fixed conditions. Only the declared contact state is covered. Unknown inputs are not wildcards.",
    )


def contact(
    m, T, *, pressure_Pa=None, roughness_m=None, roughness_measure=None, units=None
):
    """Evaluate the primary measurement. Optional matching assertions never retarget a pair."""
    if m.identity.kind != "interface":
        raise TypeError("Select an interface with area-specific contact measurements")
    if m._definition:
        spec = json.loads(m._definition)
    else:
        spec = {
            "pressure_Pa": m.identity.pressure_Pa,
            "roughness_m": None,
            "roughness_measure": None,
        }
    if pressure_Pa is not None and _pressure(pressure_Pa) != spec["pressure_Pa"]:
        raise NoEstimateError("No contact data at the requested pressure")
    if (roughness_m is not None or roughness_measure is not None) and (
        _roughness(roughness_m, roughness_measure)
        != _roughness(spec["roughness_m"], spec["roughness_measure"])
    ):
        raise NoEstimateError("No contact data for the requested surface pair")
    return m.value(m.identity.properties[0], T, units=units)
