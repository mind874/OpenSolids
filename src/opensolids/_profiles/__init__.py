"""Approximate material profiles. This layer never registers reference records."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass
from functools import lru_cache, partial

from ..canonical_catalog import AM_ROUTES
from ..registry import AmbiguousMaterialError, MaterialUnavailableError
from ..validation import DataIntegrityError
from . import _aluminum as al
from . import _copper as cu
from . import _nickel as ni
from ._profile import Estimate, EstimateWarning, NoEstimateError, Profile
from ._series import _VERIFY_REGISTRY, DEFAULT_K, ROOM, Series

__all__ = [
    "Estimate",
    "EstimateWarning",
    "NoEstimateError",
    "Profile",
    "get",
    "profiles",
]


@dataclass(frozen=True, slots=True)
class Entry:
    name: str
    family: str
    process: str
    surface: int
    description: str
    recipe: Callable[[], tuple[Series, ...]]
    aliases: tuple[str, ...]
    variant_of: str = ""


_6061 = ("6061", "Al6061", "AA6061", "Aluminum 6061", "Aluminium 6061", "Al 6061 alloy")
_RAM = (
    "A6061-RAM2",
    "Al6061 RAM2",
    "Aluminum 6061 RAM2",
    "Aluminium 6061 RAM2",
    "6061 RAM 2",
    "Elementum 3D A6061-RAM2",
    "Elementum RAM2",
    "RAM2",
)
_ZR = ("CuCrZr", "Copper Chromium Zirconium", "C18150")
_IN718 = ("Inconel 718", "IN718", "Alloy 718", "718", "UNS N07718")
_IN625 = ("Inconel 625", "IN625", "Alloy 625", "625", "UNS N06625")
_LOW = (
    "SS316L",
    "316L",
    "Stainless 316L",
    "Stainless Steel 316L",
    "AISI 316L",
    "UNS S31603",
)


def _printed_copper(code, label, aliases, treatment):
    return Entry(
        f"CuCrZr {label}",
        "CuCrZr",
        "AM",
        0,
        f"LPBF CuCr1Zr, {treatment}. Conductivity at "
        + ("8–293 K" if code == "da" else "20–90 K")
        + " and tensile strengths at 77 K. Separate specimens, no proxies.",
        partial(cu.lpbf_cucrzr, code),
        tuple(
            f"{alloy}{process} {state}"
            for alloy in ("CuCrZr", "CuCr1Zr")
            for process in ("", " AM", " LPBF")
            for state in (label, *aliases)
        ),
        "CuCrZr AM",
    )


ENTRIES = (
    Entry(
        "CuCrZr AM",
        "CuCrZr",
        "AM",
        0,
        "LPBF CuCr1Zr direct aged for 2 h at 500 °C supplies cold conductivity and 77 K strengths. "
        "Separate studies cover room and hot inputs. Rolled sheet and plate are proxies.",
        cu.cucrzr,
        (*_ZR, "CuCrZr LPBF", "CuCr1Zr AM", "CuCr1Zr LPBF"),
    ),
    Entry(
        "Inconel 718 AM",
        "IN718",
        "AM",
        1,
        "Cold conductivity, specific heat and free strain from aged LPBF 718. Separate builds supply "
        "hot thermal data, stiffness and LP-DED strengths. Conventional tests and fits fill selected gaps.",
        ni.printed_718,
        _IN718,
    ),
    Entry(
        "6061 AM",
        "Al6061",
        "AM",
        2,
        "Unmodified 6061. A porous LPBF T6 study supplies nominal density. Other properties use "
        "conventional or unspecified-route 6061 estimates.",
        al.printed_6061,
        _6061,
    ),
    Entry(
        "A6061-RAM2",
        "Al6061-modified",
        "AM",
        3,
        "Elementum 3D modified aluminum. HIP + T62 thermal data, T6 supplier values, as-built "
        "stiffness and a density proxy. Treatment is unresolved for the cryogenic tests.",
        al.ram2,
        _RAM,
    ),
    Entry(
        "GRCop-42 AM",
        "GRCop-42",
        "AM",
        4,
        "LPBF copper-chromium-niobium. The profile combines conductivity, xenon-flash diffusivity and free strain from different specimen groups. Conductivity has a gap between 200 and 298.15 K.",
        partial(cu.grcop, 42),
        ("GRCop-42", "GRCop 42"),
    ),
    Entry(
        "AlSi10Mg AM",
        "AlSi10Mg",
        "AM",
        5,
        "LPBF thermal measurements, supplier typicals and stress-relieved vertical specimens. "
        "Model inputs cover selected gaps.",
        al.alsi,
        ("AlSi10Mg", "Al Si 10 Mg", "Aluminum AlSi10Mg"),
    ),
    Entry(
        "SS316L AM",
        "SS316L",
        "AM",
        6,
        "Low-carbon stainless. LPBF strengths at 77 K, conductivity, LENS diffusivity and dynamic stiffness come from separate tests. "
        "The static modulus estimate comes from a model.",
        ni.printed_316l,
        _LOW,
    ),
    Entry(
        "Inconel 625 AM",
        "IN625",
        "AM",
        7,
        "LPBF conductivity, miniature tensile tests at room temperature and a separate solution-treated strength series.",
        ni.printed_625,
        _IN625,
    ),
    Entry(
        "GRCop-84 AM",
        "GRCop-84",
        "AM",
        12,
        "LPBF conductivity and diffusivity, calculated heat capacity and free strain from cycled samples. "
        "Density and additional thermal ranges use handbook estimates.",
        partial(cu.grcop, 84),
        ("GRCop-84",),
    ),
    _printed_copper("ab", "as-built", ("AB",), "as built"),
    _printed_copper(
        "da", "direct aged", ("DA", "direct aging"), "direct aged at 500 °C for 2 h"
    ),
    _printed_copper(
        "sa",
        "solution annealed",
        ("SA",),
        "solution annealed at 950 °C for 30 min, furnace cooled",
    ),
    _printed_copper(
        "saa",
        "solution + aged",
        ("SA+A", "SAA", "solution annealed and aged"),
        "solution annealed at 950 °C for 30 min, furnace cooled and aged at 500 °C for 2 h",
    ),
    Entry(
        "A6061-RAM2 as-built",
        "Al6061-modified",
        "AM",
        3,
        "Horizontal LPBF tensile bars and polished cubes. The paper reports incomplete reaction "
        "of the additives. Cube pycnometry supplies an approximate density.",
        al.ram2_as_built,
        tuple(a + " as-built" for a in _RAM),
        "A6061-RAM2",
    ),
    Entry(
        "A6061-RAM2 T6",
        "Al6061-modified",
        "AM",
        3,
        "Supplier T6 typicals. Ultrasonic modulus, conductivity and the expansion input lack a numerical test temperature.",
        al.ram2_t6,
        tuple(a + " T6" for a in _RAM),
        "A6061-RAM2",
    ),
    Entry(
        "A6061-RAM2 HIP T62",
        "Al6061-modified",
        "AM",
        3,
        "One M290 specimen. Thermal estimates from 25 to 180 °C, with the original nine temperatures preserved.",
        al.ram2_hip,
        tuple(a + suffix for a in _RAM for suffix in (" HIP T62", " HIP + T62")),
        "A6061-RAM2",
    ),
    Entry(
        "Inconel 718 as-deposited",
        "IN718",
        "AM",
        1,
        "A single LPBF study. Heat capacity, density, diffusivity and conductivity from 50 to 900 °C.",
        ni.as_deposited_718,
        tuple(a + " as-deposited" for a in _IN718),
        "Inconel 718 AM",
    ),
    Entry(
        "Inconel 718 LPBF aged",
        "IN718",
        "AM",
        1,
        "One CryoMaK study. Solution treated at 980 °C and aged at 720 and 620 °C. "
        "Digitized conductivity, specific heat and free strain relative to 290 K. No proxies.",
        ni.aged_718,
        tuple(
            a + suffix
            for a in _IN718
            for suffix in (" LPBF aged", " SLM aged", " CryoMaK")
        ),
        "Inconel 718 AM",
    ),
    Entry(
        "6061-T6",
        "Al6061-T6",
        "stock",
        8,
        "Typical 6061 starting point. NIST fits cover lower temperatures. Hot estimates use separate simulation inputs.",
        al.t6,
        (*_6061, *(a + " T6" for a in _6061)),
    ),
    Entry(
        "6061-T6511",
        "Al6061-T6511",
        "stock",
        11,
        "A specific T6511 compression study supports room estimates. Thermal properties use generic 6061 data.",
        al.t6511,
        tuple(a + " T6511" for a in _6061),
    ),
    Entry(
        "C11000",
        "C110",
        "stock",
        9,
        "Electrolytic tough pitch copper. The default for plain copper. "
        "A Cu-ETP simulation supplies hot estimates through 600 °C.",
        partial(cu.copper, "C11000"),
        ("C110", "C11000", "ETP", "ETP copper", "Copper C110", "UNS C11000", "Copper"),
    ),
    Entry(
        "C10100",
        "C101",
        "stock",
        13,
        "Oxygen-free electronic copper. Annealed discs supply two conductivity points. "
        "Cold heat capacity uses an OFHC family fit. Expansion uses a reference rod.",
        partial(cu.copper, "C10100"),
        ("C101", "C10100", "OFE", "OFE copper", "Copper C101", "UNS C10100"),
    ),
    Entry(
        "SS316",
        "SS316",
        "stock",
        10,
        "Type 316. NIST cryogenic fits, conductivity from an annealed bar, conventional elastic properties, annealed expansion and separate thermal models.",
        ni.stock_316,
        (
            "SS316",
            "316",
            "AISI 316",
            "UNS S31600",
            "Stainless 316",
            "Stainless steel 316",
        ),
    ),
    Entry(
        "SS316L",
        "SS316L",
        "stock",
        14,
        "Low-carbon Type 316L. Rolled sheet data, 1.4404 product typicals and separate model inputs. Dynamic and static stiffness have different sources.",
        ni.stock_316l,
        _LOW,
    ),
    Entry(
        "CuCrZr",
        "CuCrZr",
        "stock",
        15,
        "Cold sheet conductivity, conductor tests, soft PNA 372 typicals and a separate hot C18150 model.",
        cu.stock_cucrzr,
        _ZR,
    ),
    Entry(
        "Inconel 718",
        "IN718",
        "stock",
        16,
        "NIST transport fits, ultrasonic rod data, tensile results from two forgings, NASA handbook and modeling inputs.",
        ni.stock_718,
        _IN718,
    ),
    Entry(
        "Inconel 625",
        "IN625",
        "stock",
        17,
        "Wrought conductivity, solution-treated elasticity data and alloy-level simulation inputs.",
        ni.stock_625,
        _IN625,
    ),
)

_NAMES = {entry.name: entry for entry in ENTRIES}
_ROUTES = {
    "AM": (
        "AM",
        "additive",
        "additive manufacturing",
        "additively manufactured",
        "3D printed",
        "printed",
    ),
    "stock": ("stock", "machined", "wrought", "conventional"),
}


def _key(name: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise TypeError("Supply a nonempty material or process name")
    return re.sub(r"[-_‐‑–\s]+", "", name.casefold())


def _process(request):
    if request is None:
        return None
    key = _key(request)
    for label, words in _ROUTES.items():
        if key in {_key(w) for w in words}:
            return label
    raise ValueError(
        f"Unknown profile process {request!r}. Use 'AM' or 'conventional' ('stock'). "
        "Use search(route=...) to inspect specific processes."
    )


def _index():
    lookup = {}
    if len(_NAMES) != len(ENTRIES):
        raise DataIntegrityError("Duplicate profile name")
    for entry in ENTRIES:
        for alias in (entry.name, *entry.aliases):
            for prefix in ("", *_ROUTES[entry.process]):
                for term in (prefix + alias, alias + prefix):
                    name = lookup.setdefault((_key(term), entry.process), entry.name)
                    if name != entry.name:
                        raise DataIntegrityError(f"Ambiguous profile alias {term}")
    return lookup


_LOOKUP = _index()


def profiles(*, process: str | None = None) -> list[str]:
    """List the supported estimate profiles, optionally restricted to AM or conventional (stock)."""
    branch = _process(process)
    return [e.name for e in ENTRIES if branch is None or e.process == branch]


def _build(entry: Entry) -> Profile:
    series = entry.recipe()
    if not series:
        raise DataIntegrityError(f"Empty profile {entry.name}")
    for s in series:
        if (
            entry.process == "AM"
            and (s.source.route not in AM_ROUTES or s.source.route == "AM")
            and not s.proxy
        ):
            raise DataIntegrityError(f"Unmarked non-AM source for {entry.name}")
        if entry.process == "stock" and s.source.route in AM_ROUTES:
            raise DataIntegrityError(f"Printed input in {entry.name}")
        grade = s.source.material
        same_grade = {
            "C101": {"C10100"},
            "C110": {"C11000"},
            "Al6061-modified": {"A6061-RAM2", "Al6061-modified"},
            "Al6061": {"6061", "6061-T6", "Al6061-T6", "6061-T6511"},
            "Al6061-T6": {"6061-T6", "Al6061-T6"},
            "Al6061-T6511": {"6061-T6511", "Al6061-T6511"},
        }.get(entry.family, {entry.family})
        if grade not in same_grade:
            generic = entry.family in ("Al6061-T6", "Al6061-T6511") and grade == "6061"
            mapped = (
                entry.family == "C101"
                and grade == "SRM 736"
                and s.source.identifier == "nist-srm736"
            )
            ofhc_cp = (
                entry.family == "C101"
                and grade == "OFHC"
                and s.key == "cp"
                and s.equation
                and s.material_ids == ("ofhc",)
                and s.source.identifier == "nist-cryo-src:oxygen-free-copper"
            )
            etp_model = (
                entry.family == "C110"
                and grade == "Cu-ETP"
                and s.source.identifier == "su-etp"
                and s.origin in ("model", "constant_model")
            )
            if not (s.proxy and (generic or mapped or ofhc_cp or etp_model)):
                raise DataIntegrityError(
                    f"Cross-grade profile entry {entry.name} / {grade}"
                )
    payload = [
        entry.name,
        entry.process,
        entry.description,
        entry.family,
        entry.aliases,
        entry.variant_of,
        _ROUTES,
        DEFAULT_K,
        ROOM,
        [asdict(s) for s in series],
    ]
    digest = hashlib.sha256(
        json.dumps(
            payload, allow_nan=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()
    return Profile(
        entry.name,
        entry.process,
        entry.family,
        entry.aliases,
        entry.variant_of,
        entry.description,
        series,
        digest,
    )


@lru_cache(maxsize=len(ENTRIES))
def _load(name: str) -> Profile:
    return _checked(_NAMES[name])


def _checked(entry):
    from ._revisions import REVISIONS

    profile = _build(entry)
    if profile.revision != REVISIONS.get(entry.name):
        raise DataIntegrityError(f"Profile changed since review {entry.name}")
    return profile


def verify_profiles(registry):
    from ._revisions import REVISIONS

    if set(REVISIONS) != set(_NAMES):
        raise DataIntegrityError("Profile inventory changed since review")
    token = _VERIFY_REGISTRY.set(registry)
    try:
        return {entry.name: _checked(entry).revision for entry in ENTRIES}
    finally:
        _VERIFY_REGISTRY.reset(token)


def get(name: str, *, process: str | None = None) -> Profile:
    """Select a preliminary profile, e.g. get('6061 AM'). Exact lookups use material()."""
    key = _key(name)
    # Word separators may join "SS 316 L" or "IN-718", never "3-16".
    # Check only recognized keys. Hyphens can be part of other grades such as 17-4.
    # A following "3D printed" is a process label, not part of the grade.
    if any((key, p) in _LOOKUP for p in _ROUTES) and re.search(
        r"(?:^|[\s_\-\u2010-\u2015])[-\u2010-\u2015]\s*\d|(?<=\d)[\s_\-\u2010-\u2015]+(?!3[dD])\d",
        name,
    ):
        raise ValueError("Do not sign or split a numeric material designation")
    if key in ("t6", "t6511"):
        raise AmbiguousMaterialError(
            name, f"Specify the alloy, for example 6061-{key.upper()}."
        )
    if key in ("grcop", "grcopam", "amgrcop"):
        raise AmbiguousMaterialError(name, "Specify GRCop-42 or GRCop-84.")
    branch = _process(process)
    for category in (branch,) if branch else ("stock", "AM"):
        matched = _LOOKUP.get((key, category))
        if matched:
            return _load(matched)
    raise MaterialUnavailableError(
        name,
        "No matching estimate. Use profiles() or search() for specific conditions.",
        candidates=tuple(profiles(process=branch)),
    )
