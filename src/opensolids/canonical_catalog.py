"""Exact identities, with no per-property or missing-provider fallback.

A catalog entry points to one complete provider condition. Family names are
discovery hints, never a way to select the first available experiment.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from .validation import DataIntegrityError

_ROUTE_ALIASES = MappingProxyType(
    {
        "L-PBF": "LPBF",
        "PBF-LB": "LPBF",
        "PBF-LB/M": "LPBF",
        "PBF-EB": "EB-PBF",
        "PBF-EB/M": "EB-PBF",
        "AFS-D": "AFSD",
    }
)
AM_ROUTES = frozenset(
    (
        "LPBF",
        "DED",
        "EB-DED",
        "LP-DED",
        "WAAM",
        "AM",
        "EB-PBF",
        "AFSD",
        "MEX",
        *_ROUTE_ALIASES,
    )
)
FAMILY_FITS = frozenset(("ss316", "ss304", "al-6061-t6", "ofhc"))


def route_matches(
    actual: str | None, wanted: str | None, variant: str | None = None
) -> bool:
    if wanted is None:
        return True
    if actual is None:
        return False
    subject, requested = actual.upper(), wanted.upper()
    if requested == "AM":
        return subject in AM_ROUTES
    subject = _ROUTE_ALIASES.get(subject, subject)
    requested = _ROUTE_ALIASES.get(requested, requested)
    if requested == "DED":
        return subject in ("DED", "LP-DED", "WAAM", "EB-DED")
    if subject == "DED" and requested in ("WAAM", "LP-DED", "EB-DED"):
        return variant is not None and variant.upper() == requested
    return subject == requested


@dataclass(frozen=True, slots=True)
class CanonicalMaterialSpec:
    id: str
    name: str
    aliases: tuple[str, ...]
    family: str
    provider_id: str | None = None
    route: str | None = None
    reason: str | None = None


def normalize_lookup_key(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Supply an explicit material identifier")
    if re.search(r"(?:^|[\s(_\-\u2010-\u2014])[\-\u2010-\u2014]\s*\d", value):
        raise ValueError("Signed qualifiers cannot be used as material identifiers")
    # Restrict punctuation that may be erased. In particular, do not silently
    # ignore arbitrary Unicode qualifiers, wildcards, or a provider prefix.
    key = re.sub(r"[\s_\-\u2010-\u2014()]+", " ", value.strip()).strip()
    if not key:
        raise ValueError("Supply a nonempty material identifier")
    return key.lower()


def _nist(key, name, family, slug, *aliases):
    return CanonicalMaterialSpec(key, name, aliases, family, f"nist-cryo:{slug}")


def _limited(key, name, family, reason, *aliases, route=None):
    return CanonicalMaterialSpec(key, name, aliases, family, None, route, reason)


def _am(key, name, family, *aliases):
    return _limited(
        f"{key}-am",
        f"{name} (AM)",
        family,
        "Specify a reported manufacturing condition. No generic AM curve is assigned.",
        *aliases,
        f"am {key}",
        f"{key} 3d printed",
        route="AM",
    )


CANONICAL_MATERIAL_SPECS = (
    _nist(
        "al-6061-t6",
        "Aluminum 6061-T6",
        "Al6061-T6",
        "aluminum-6061-t6",
        "6061-T6",
        "AA6061-T6",
        "Al6061-T6",
        "Aluminium 6061 T6",
        "6061T6",
    ),
    _nist(
        "ss304",
        "Stainless Steel 304",
        "SS304",
        "stainless-steel-304",
        "SS 304",
        "304",
        "304 stainless",
        "UNS S30400",
        "S30400",
    ),
    _nist(
        "ss316",
        "Stainless Steel 316",
        "SS316",
        "stainless-steel-316",
        "SS 316",
        "316",
        "316 stainless",
        "UNS S31600",
        "S31600",
    ),
    _nist(
        "in718-nist",
        "Inconel 718 (NIST)",
        "IN718",
        "inconel-718",
        "nist in718",
        "nist inconel 718",
    ),
    _nist("ofhc", "Oxygen-Free Copper", "OFHC", "oxygen-free-copper", "ofhc copper"),
    *(
        _nist(
            f"ofhc-rrr{r}",
            f"Oxygen-Free Copper RRR {r}",
            "OFHC",
            f"oxygen-free-copper-rrr{r}",
            f"ofhc rrr {r}",
            f"ofhc copper rrr{r}",
            f"ofhc copper rrr {r}",
        )
        for r in (50, 100, 150, 300, 500)
    ),
    _limited(
        "a6061-ram2",
        "Elementum 3D A6061-RAM2",
        "Al6061-modified",
        "The cryogenic observations have unresolved process and treatment. No RAM2 reference curve is released.",
        "RAM2",
        "RAM 2",
        "Elementum RAM2",
        "6061 RAM2",
        "Al6061 RAM2",
        "Al6061 RAM 2",
        "Al 6061 RAM2",
        "Al 6061 RAM 2",
        "Aluminum 6061 RAM2",
        "Aluminium 6061 RAM2",
        "Al6061-modified",
    ),
    _limited(
        "al-6061-t6511",
        "Aluminum 6061-T6511",
        "Al6061-T6511",
        "Extrusion certificates lack test temperatures. No verified T6511 curve.",
        "6061-T6511",
        "AA6061-T6511",
        "Al6061-T6511",
        "Aluminium 6061 T6511",
        "6061T6511",
    ),
    _limited(
        "ss316l",
        "Stainless Steel 316L",
        "SS316L",
        "Specify the process and specimen. SS316 data cannot establish SS316L properties.",
        "SS 316L",
        "316L",
        "316L stainless",
        "UNS S31603",
        "S31603",
    ),
    _limited(
        "ss316-316l",
        "Stainless Steel 316/316L",
        "SS316/316L",
        "A dual-certified product requires its own review.",
        "SS316/316L",
        "316/316L",
        "316 316L dual",
        "316/316L dual",
    ),
    _limited(
        "c101",
        "Copper C10100",
        "C101",
        "Specify temper and form. No verified C10100 lot RRR is assigned.",
        "C10100",
        "UNS C10100",
        "C101 copper",
        "Copper C101",
        "OFE copper",
    ),
    _limited(
        "c110",
        "Copper C11000",
        "C110",
        "Specify temper and form. OFHC fits are inapplicable to C11000.",
        "C11000",
        "UNS C11000",
        "C110 copper",
        "Copper C110",
        "ETP copper",
        "electrolytic tough pitch copper",
    ),
    _limited(
        "in718",
        "Inconel 718",
        "IN718",
        "Specify a process or the NIST reference.",
        "IN 718",
        "Alloy 718",
        "Inconel718",
        "UNS N07718",
        "N07718",
    ),
    _limited(
        "in625",
        "Inconel 625",
        "IN625",
        "Specify a process and treatment.",
        "IN 625",
        "Alloy 625",
        "Inconel625",
        "UNS N06625",
        "N06625",
    ),
    _limited(
        "cucrzr",
        "Copper chromium zirconium",
        "CuCrZr",
        "Specify the process and treatment.",
        "Cu Cr Zr",
    ),
    _limited(
        "alsi10mg",
        "AlSi10Mg",
        "AlSi10Mg",
        "Specify the process, treatment and orientation.",
        "Al Si 10 Mg",
    ),
    _limited(
        "grcop-42",
        "GRCop-42",
        "GRCop-42",
        "Specify the process and specimen.",
        "GRCop42",
        "Gr Cop 42",
    ),
    _limited(
        "grcop-84",
        "GRCop-84",
        "GRCop-84",
        "Specify the process and specimen.",
        "GRCop84",
        "Gr Cop 84",
    ),
    _am(
        "al-6061", "Aluminum 6061", "Al6061", "Al6061 AM", "6061 AM", "6061 3D printed"
    ),
    _am("c110", "Copper C11000", "C110", "C11000 AM", "AM C11000", "UNS C11000 AM"),
    _am("ss316", "Stainless Steel 316", "SS316", "316 AM", "SS 316 AM"),
    _am(
        "ss316l",
        "Stainless Steel 316L",
        "SS316L",
        "316L AM",
        "SS 316L AM",
        "AM 316L",
        "AM SS 316L",
        "UNS S31603 AM",
    ),
    _am("in718", "Inconel 718", "IN718", "AM Inconel 718", "IN 718 AM"),
    _am("in625", "Inconel 625", "IN625", "AM Inconel 625", "IN 625 AM"),
    _am("cucrzr", "CuCrZr", "CuCrZr"),
    _am("alsi10mg", "AlSi10Mg", "AlSi10Mg"),
    _am("grcop-42", "GRCop-42", "GRCop-42", "GRCop42 AM"),
    _am("grcop-84", "GRCop-84", "GRCop-84", "GRCop84 AM"),
)

CANONICAL_MATERIALS_BY_ID = MappingProxyType(
    {s.id: s for s in CANONICAL_MATERIAL_SPECS}
)
AMBIGUOUS = MappingProxyType(
    {
        **dict.fromkeys(
            ("6061", "al6061", "al 6061", "aa6061", "aluminum 6061", "aluminium 6061"),
            "Specify the 6061 temper and manufacturing route.",
        ),
        "t6511": "T6511 is a temper. Supply an alloy, e.g. 6061-T6511.",
        "t6": "T6 is a temper. Supply an alloy, e.g. 6061-T6.",
        "grcop": "Specify GRCop-42 or GRCop-84.",
        "gr cop": "Specify GRCop-42 or GRCop-84.",
        "grcop am": "Specify GRCop-42 or GRCop-84 and a condition.",
    }
)


def build_canonical_lookup(
    specs: Iterable[CanonicalMaterialSpec] = CANONICAL_MATERIAL_SPECS,
) -> dict[str, str]:
    lookup: dict[str, str] = {}
    seen = set()
    for spec in specs:
        if spec.id in seen:
            raise DataIntegrityError(f"Duplicate catalog ID {spec.id}")
        seen.add(spec.id)
        for key in (spec.id, spec.name, *spec.aliases):
            normalized = normalize_lookup_key(key)
            if (
                ":" in normalized
                or normalized in AMBIGUOUS
                or lookup.setdefault(normalized, spec.id) != spec.id
            ):
                raise DataIntegrityError(
                    f"Contradictory material alias {key!r} for {spec.id}"
                )
    return lookup


def condition_spec(record: Any) -> CanonicalMaterialSpec:
    """Only content-locked packs can add condition names to the public namespace."""
    meta = record["metadata"]
    return CanonicalMaterialSpec(
        meta["catalog_id"],
        record["name"],
        tuple(record["aliases"]),
        meta["family"],
        record["id"],
        meta["route"],
    )
