"""Shared discovery and selection. Queries narrow an identity before any evaluation."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Mapping
from functools import lru_cache

from .._profiles import _IN625, _IN718, _LOW, _RAM, _ZR, ENTRIES, _6061, _key
from .._profiles._series import UNITS
from ..registry import AmbiguousMaterialError, MaterialUnavailableError
from ._catalog import catalog
from ._identity import Condition, Step
from ._profile import Profile, _bound, make

_ROUTES = {
    "AM": (
        "printed",
        "additive",
        "additively manufactured",
        "additive manufacturing",
        "3D printed",
    ),
    "conventional": ("stock",),
    "LPBF": ("SLM", "L-PBF", "PBF-LB/M", "laser powder bed fusion"),
    "DED": ("directed energy deposition",),
    "LP-DED": ("L-P DED",),
    "EB-DED": (),
    "EB-PBF": (),
    "casting": ("cast",),
    "extruded": (),
    "rolled": (),
    "forged": (),
    "welded": ("weld",),
    "wrought": (),
    "MEX": (),
    "WAAM": (),
}
_ALLOYS = {
    "AMZIRC": ("C15000", "UNS C15000", "Cu-0.15Zr"),
    "Cu-0.9Cr": ("C18200", "UNS C18200"),
    "GlidCop Al-15": ("C15715", "UNS C15715"),
    "CuCrZr (Zeng)": ("C-18150 Zeng", "Cu1.5Cr0.5Zr", "Zeng CuCrZr"),
    "Cu (ungraded)": ("pure copper", "ungraded copper"),
    "CuCrZr": (*_ZR, "CuCr1Zr", "UNS C18150"),
    "IN718": (*_IN718, "Inco 718", "N07718"),
    "IN625": (*_IN625, "Inco 625", "N06625"),
    "SRM 1155a": ("NIST 1155a", "NIST SRM 1155a", "1155a"),
    "SS316L": (*_LOW, "316L stainless", "S31603"),
    "Al6061": _6061,
    "Al5083": ("Aluminum 5083", "Aluminium 5083", "5083", "AA5083"),
    "A6061-RAM2": _RAM,
    "AlSi10Mg": ("Aluminum AlSi10Mg", "Aluminium AlSi10Mg"),
    "Brass 360": ("360 brass",),
    "SS304": (
        "304",
        "AISI 304",
        "Stainless Steel 304",
        "304 stainless",
        "UNS S30400",
        "S30400",
    ),
    "OFHC": ("Oxygen-free copper", "OFHC copper"),
    "C10100": ("C101", "OFE", "OFE copper", "Copper C101", "UNS C10100"),
    "C11000": ("C110", "Copper C110", "UNS C11000"),
    "15-5, H1150": ("15-5", "15-5 H1150"),
    "17-4, H1150": ("17-4", "17-4 H1150"),
    "SS316": (
        "316",
        "AISI 316",
        "UNS S31600",
        "S31600",
        "Stainless 316",
        "Stainless steel 316",
        "316 stainless",
    ),
}
_STATES = {
    "directaged": "direct_aged",
    "directaging": "direct_aged",
    "da": "direct_aged",
    "sa": "solution_annealed",
    "solutionannealedandaged": "solution_aged",
    "solution+aged": "solution_aged",
    "saa": "solution_aged",
    "solutionandaged": "solution_aged",
    "sr": "stress_relieved",
    "stressrelief": "stress_relieved",
    "ab": "as_built",
    "hip+t62": "hip_T62",
    "sa+a": "solution_aged",
    "aged": "aged",
    "aging": "aged",
}
_SPLIT = re.compile(
    r"(?:^|[\s_\-\u2010-\u2015])[-\u2010-\u2015]\s*\d|(?<=\d)[\s_\-\u2010-\u2015]+(?!3[dD])\d"
)


@lru_cache(maxsize=1)
def _index():
    exact = defaultdict(set)
    alloys = {}
    routes = {_key(word): r for r, words in _ROUTES.items() for word in (r, *words)}
    states = dict(_STATES)
    for e in catalog().values():
        c = e.identity
        for name in (c.name, *c.aliases):
            exact[_key(name)].add(c.id)
        for word in (c.alloy, *_ALLOYS.get(c.alloy, ())):
            alloys[_key(word)] = c.alloy
        routes.setdefault(_key(c.route), c.route)
        states[_key(c.treatment)] = c.treatment
        if c.id.startswith("ref:ofhc-rrr"):
            exact[_key("Oxygen-free copper " + c.id.split("-")[-1])].add(c.id)
    # The campaign name is specific. "Aged" on its own describes several cycles.
    for e in ENTRIES:
        if e.name == "Inconel 718 LPBF aged":
            for word in e.aliases:
                if "cryomak" in _key(word):
                    exact[_key(word)].add("obs:in718-lpbf-aged-weiss")
    return exact, alloys, routes, states


def _route(value):
    route = _index()[2].get(_key(value))
    if not route:
        raise ValueError(
            f"Unknown process {value!r}. Try 'AM', 'LPBF', 'DED', 'wrought' or 'conventional'."
        )
    return route


def _matches(route, c):
    if route is None:
        return True
    if route in ("AM", "conventional"):
        return c.process == route
    if route == "DED":
        return c.route in ("LP-DED", "DED", "EB-DED", "WAAM")
    if route == "casting":
        return c.route == "cast"
    return c.route == route or (
        route == "LP-DED" and c.route == "DED" and c.variant == "LP-DED"
    )


def aliases(alloy):
    """Grade aliases used by the explorer. Neither routes nor states are inferred."""
    return tuple(dict.fromkeys((alloy, *_ALLOYS.get(alloy, ()))))


def _parse(name):
    if name is None:
        return None, None, None, None
    if name in catalog():
        return (name,), None, None, None
    if isinstance(name, str) and name.lower().startswith(
        ("ref:", "obs:", "study:", "table:")
    ):
        # Namespaced IDs are opaque. A typo must not be parsed as a grade or alias.
        return (), None, None, None
    key = _key(name)
    exact, alloys, routes, states = _index()
    if key in (
        "copper",
        "steel",
        "nickel",
        "aluminum",
        "aluminium",
        "etp",
        "etpcopper",
    ):
        family = "aluminum" if key == "aluminium" else key
        matches = [
            i
            for i, e in catalog().items()
            if (
                e.identity.alloy in ("C11000", "Cu-ETP")
                if key.startswith("etp")
                else e.identity.family.lower() == family
            )
        ]
        return tuple(matches), None, None, None
    if key in exact:
        return exact[key], None, None, None
    if key in ("t6", "t6511", "t651", "t4"):
        raise AmbiguousMaterialError(name, "Specify both the alloy and its temper.")
    if key in ("grcop", "grcopam", "amgrcop"):
        raise AmbiguousMaterialError(name, "Specify GRCop-42 or GRCop-84.")
    if _SPLIT.search(re.sub(r"(?<![0-9])(?:15-5|17-4)(?![0-9])", "alloy", name)):
        raise ValueError("Do not sign or split a numeric material designation")
    # Require a whole grade and consume *all* remaining tokens. In particular
    # a suffix like L, RAM2 or T6511 can never be discarded.
    for word in sorted(alloys, key=len, reverse=True):
        alloy = alloys[word]
        if key == word:
            return None, alloy, None, None
        if key.startswith(word):
            tail = key[len(word) :]
            if tail in states:
                return None, alloy, None, states[tail]
        for tag, route in routes.items():
            for prefix in (tag + word, word + tag):
                if key == prefix:
                    return None, alloy, route, None
                if key.startswith(prefix) and key[len(prefix) :] in states:
                    return None, alloy, route, states[key[len(prefix) :]]
    return (), None, None, None


def _orientation(c, query):
    if query is None:
        return True
    tag = _key(query)
    if c.orientation and _key(c.orientation) == tag:
        return True
    # The polar angle of these bars is measured from the build axis.
    if c.id.startswith("ref:alsi10mg-lpbf-sr-"):
        angle = c.orientation.partition("°")[0]
        return tag in (angle, angle + "°", angle + "deg")
    return False


def _state(c, query):
    if query is None or query == c.id:
        return True
    tag = _key(query)
    requested = _index()[3].get(tag, query)
    if requested == "aged" and c.treatment.endswith("_aged"):
        return True
    if tag == "hip" and any(_key(step.operation) == "hip" for step in c.steps):
        return True
    return requested == c.treatment or tag == _key(c.state)


def _text_matches(value, query):
    return query is None or bool(value and _key(query) == _key(value))


def conditions(
    name: str | None = None,
    *,
    process=None,
    condition=None,
    family=None,
    source=None,
    orientation=None,
    build_direction=None,
    surface=None,
    form=None,
    temper=None,
    manufacturer=None,
    variant=None,
    steps=None,
    parameters=None,
    pressure_Pa=None,
    kind=None,
    property=None,
    properties=None,
    analysis=None,
    temperature_range=None,
    numerical_only=False,
    nominal=False,
) -> tuple[Condition, ...]:
    """List identities, including evidence-only records. Windows require full coverage.

    Use property='k' to restrict the search to usable conductivity. An exact
    condition ID or a complete tuple of Step objects can select a single cycle.
    For a group of properties or an analysis, all inputs must share at least
    one supported temperature, or the entire requested window. This is a
    discovery filter. Review model inputs, source and limitations separately.
    Add nominal=True to search reports without a temperature instead.
    """
    for filter_value in (
        name,
        condition,
        family,
        source,
        orientation,
        build_direction,
        surface,
        form,
        temper,
        manufacturer,
        variant,
        kind,
    ):
        if filter_value is not None:
            _key(filter_value)
    if not isinstance(nominal, bool):
        raise TypeError("nominal must be boolean")
    if nominal and (temperature_range is not None or numerical_only):
        raise ValueError(
            "Nominal reports have no temperature. Omit temperature_range and numerical_only."
        )
    if not isinstance(numerical_only, bool):
        raise TypeError("numerical_only must be boolean")
    from ._coverage import ANALYSES, bounds, supplies

    if property is not None and properties is not None:
        raise ValueError("Choose property or properties")
    keys = () if property is None else (property,)
    if properties is not None:
        if isinstance(properties, (str, bytes, Mapping)):
            raise TypeError("Supply a sequence of property keys")
        keys = tuple(properties)
        if not keys:
            raise ValueError("Select at least one property")
    for key in keys:
        if not isinstance(key, str) or key not in UNITS:
            raise ValueError(f"Unknown property {key!r}")
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate property request")
    if analysis is not None:
        if not isinstance(analysis, str) or analysis not in ANALYSES:
            raise ValueError(
                f"Unknown analysis {analysis!r}. Choose from {', '.join(ANALYSES)}."
            )
        if nominal:
            raise ValueError("An analysis requires temperature-indexed data")
        keys = tuple(dict.fromkeys((*ANALYSES[analysis], *keys)))
    if pressure_Pa is not None:
        from ._interface import _pressure

        pressure_Pa = _pressure(pressure_Pa)
    if steps is not None:
        steps = tuple(steps)
        if not all(isinstance(s, Step) for s in steps):
            raise TypeError("Use a sequence of Step objects")
    if parameters is not None and (
        not isinstance(parameters, Mapping)
        or any(
            not isinstance(x, str) or not x.strip()
            for pair in parameters.items()
            for x in pair
        )
    ):
        raise TypeError("Use a mapping of parameter names to source strings")
    if temperature_range is not None:
        bounds(temperature_range, ())
    route = None if process is None else _route(process)
    exact, alloy, implicit, state = _parse(name)
    results = []
    for data in catalog().values():
        c = data.identity
        if source is not None:
            if source not in c.sources:
                continue
            if len(c.sources) > 1:
                data = _bound(c.id, "native", source)
                c = data.identity
        if (
            (exact is not None and c.id not in exact)
            or (alloy and alloy != c.alloy)
            or not _matches(route, c)
            or not _matches(implicit, c)
            or not _state(c, state)
            or not _state(c, condition)
            or not _orientation(c, orientation)
            or (pressure_Pa is not None and c.pressure_Pa != pressure_Pa)
            or (steps is not None and steps != c.steps)
            or (parameters and not parameters.items() <= dict(c.parameters).items())
            or (numerical_only and not c.properties)
            or (nominal and not c.nominal_properties)
            or not all(
                k in (c.nominal_properties if nominal else c.properties) for k in keys
            )
            or not all(
                _text_matches(field, query)
                for field, query in (
                    (c.family, family),
                    (c.form, form),
                    (c.surface, surface),
                    (c.temper, temper),
                    (c.manufacturer, manufacturer),
                    (c.build_direction, build_direction),
                    (c.variant, variant),
                    (c.kind, kind),
                )
            )
        ):
            continue
        if (
            not nominal
            and (keys or temperature_range is not None)
            and not supplies(data.datasets, keys, temperature_range)
        ):
            continue
        results.append(c)
    return tuple(results)


def profiles(*, process=None) -> list[str]:
    """List reusable condition IDs with temperature-indexed numerical support."""
    return [c.id for c in conditions(process=process, numerical_only=True)]


def get(
    name: str,
    *,
    process=None,
    condition=None,
    source=None,
    orientation=None,
    build_direction=None,
    surface=None,
    form=None,
    temper=None,
    manufacturer=None,
    variant=None,
    steps=None,
    parameters=None,
    pressure_Pa=None,
    kind=None,
    mode="easy",
    interpolation="native",
) -> Profile:
    """Select once by condition ID or unambiguous alloy, process and treatment.

    The default uses each dataset's reviewed rule. 'point' disables interpolation
    between table rows and retains published equations on their native domains.
    """
    _key(name)
    if mode not in ("easy", "engineering"):
        raise ValueError("mode must be 'easy' or 'engineering'")
    if interpolation not in ("native", "point"):
        raise ValueError("Use interpolation='native' or 'point'")
    if name in catalog() and all(
        x is None
        for x in (
            process,
            condition,
            source,
            orientation,
            build_direction,
            surface,
            form,
            temper,
            manufacturer,
            variant,
            steps,
            parameters,
            pressure_Pa,
            kind,
        )
    ):
        return make(_bound(name, interpolation), mode, interpolation)
    found = conditions(
        name,
        process=process,
        condition=condition,
        source=source,
        orientation=orientation,
        build_direction=build_direction,
        surface=surface,
        form=form,
        temper=temper,
        manufacturer=manufacturer,
        variant=variant,
        steps=steps,
        parameters=parameters,
        pressure_Pa=pressure_Pa,
        kind=kind,
    )
    if not found:
        raise MaterialUnavailableError(
            name,
            "No matching condition. List conditions() to see available routes, treatments and IDs.",
        )
    if len(found) > 1:
        choices = tuple(c.id for c in found)
        preview = ", ".join(choices[:3]) + (", …" if len(choices) > 3 else "")
        raise AmbiguousMaterialError(
            name,
            f"{len(found)} conditions match. Select one ID with get() before evaluation. "
            f"Use conditions({name!r}) for details. Choices include {preview}.",
            candidates=choices,
        )
    return make(_bound(found[0].id, interpolation, source), mode, interpolation)
