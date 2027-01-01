"""Optional, local-only Table 6 reader for an original UEPG thesis."""

from __future__ import annotations

import re
from hashlib import sha256
from pathlib import Path

from ._builder import ObservationRows
from ._load import _catalog
from ._query import Catalog
from ._storage import IntegrityError, canonical
from ._thesis import read_pages

_PDF = "e2e3abfa797fc258dfd66bd050d3bdbe153a011b55c2592c2c749d3cdb30020d"
_TABLE = "74bf12bb8c3c5c797893487adb16b7fa652988fcd9ca637bd505b3c035f7bb44"
_TRACK = "local-pereira"
_SID = "uepg-pereira-2025"
_LINK = "https://ri.uepg.br/handle/123456789/5943"
_RIGHTS = "https://creativecommons.org/licenses/by-nc-nd/3.0/br/"
_CONDITIONS = {
    "Forjada envelhecida": (
        "forged-aged",
        "forged",
        "solution treated and double aged",
    ),
    "MA as built": ("lpbf-as-built", "LPBF", "as built"),
    "MA envelhecida": ("lpbf-aged", "LPBF", "solution treated and double aged"),
}
_HOLDS = {
    "pereira-peak": (
        "The Table 6 ultimate strengths do not consistently match the peaks in Figs. 80–82. "
        "The author reports three specimens per condition. Clarify which curves and statistics "
        "underlie these rounded summaries before using them."
    )
}


def _rows(page):
    table = page.partition("Tabela 6 -")[2]
    if not all(
        h in table
        for h in ("Limite de escoamento (MPa)", "Limite de resistência (MPa)")
    ):
        raise IntegrityError("Missing Pereira Table 6 columns")
    matches = re.findall(
        r"(Forjada envelhecida|MA as built|MA envelhecida)\s*"
        r"\(\s*(ambiente|[-−–]\s*(?:180|75)\s*°C)\s*\)\s+(\d+)\s+(\d+)",
        table,
    )
    results = [
        (
            label,
            "RT" if t == "ambiente" else "-180" if "180" in t else "-75",
            proof,
            ultimate,
        )
        for label, t, proof, ultimate in matches
    ]
    if (
        len(results) != 9
        or len({(s, t) for s, t, *_ in results}) != 9
        or any(not 0 < int(lo) < int(hi) for _, _, lo, hi in results)
        or sha256(canonical(results)).hexdigest() != _TABLE
    ):
        raise IntegrityError(
            "Unexpected Pereira Table 6 groups, temperatures or results"
        )
    return results


def _read(path):
    pages = read_pages(
        path,
        name="UEPG 5943 (Pereira)",
        digest=_PDF,
        max_size=4_000_000,
        page_count=115,
        pages=(53, 57, 59, 101),
    )
    if any(
        t not in pages[p]
        for p, t in (
            (53, "EOS M280"),
            (57, "980°C"),
            (57, "720°C"),
            (57, "620°C"),
            (59, "3 corpos"),
            (59, "ASTM E8"),
            (59, "0,5 mm/min"),
            (59, "-180°C"),
            (59, "-75°C"),
        )
    ):
        raise IntegrityError("Pereira treatment or procedure not recovered")
    return _rows(pages[101])


def pereira(thesis_pdf: str | Path) -> Catalog:
    """Inspect the original 2025 UEPG 5943 PDF locally, using the optional pdf extra.

    The reader neither downloads the source nor writes a copy of the table.
    Review each row's status, restrictions and specimen condition before use.
    """
    results = _read(thesis_pdf)
    b = ObservationRows(_TRACK, {"MPa": ("Pa", 10**6)}, _HOLDS)
    b.tables["sources"].append(
        {
            "source_id": _SID,
            "track": _TRACK,
            "sha256": _PDF,
            "title": "Caracterização da microestrutura e das propriedades criogênicas da superliga inconel 718 processada por fusão em leito de pó a laser",
            "year": "2025",
            "publisher": "Universidade Estadual de Ponta Grossa",
            "url": _LINK,
            "accessed": "2027-01-01",
            "doi": "",
            "rights": "CC BY-NC-ND 3.0 BR",
            "rights_url": _RIGHTS,
            "notes": "Local research only. Check the repository terms. Source and table omitted from the release.",
        }
    )
    b.credits[_SID] = {
        "authors": "Fernanda Mariano Pereira",
        "version": "UEPG doctoral thesis, 2025, §4.2 and Table 6",
        "license": "CC BY-NC-ND 3.0 BR",
        "license_url": _RIGHTS,
    }
    for suffix, route, state in _CONDITIONS.values():
        process = (
            "EOS M280, 40 µm layers. " if route == "LPBF" else "Conventional forging. "
        )
        if suffix.endswith("-aged"):
            process += "980 °C for 1 h, air cool. 720 °C for 8 h, cool in furnace at 55 °C/h to 620 °C, hold 8 h and air cool."
        b.condition(
            f"pereira-{suffix}",
            "IN718",
            route,
            state,
            "tensile specimen",
            process.strip(),
            reported="Inconel 718",
        )
    for row, (group, temp, proof, ultimate) in enumerate(results, 1):
        suffix = _CONDITIONS[group][0]
        for key, value in (("sigma_y", proof), ("sigma_uts", ultimate)):
            b.add(
                _SID,
                f"pereira-{suffix}",
                key,
                value,
                "MPa",
                temp=temp,
                locator=f"Table 6, printed p. 99, row {row}",
                method="uniaxial_tensile",
                basis="measured",
                statistic="table summary, statistic unspecified",
                notes="Three specimens per condition reported in §4.2.7. Pooling and yield offset unresolved. Temperatures are reported labels.",
                flags=("local source", "rounded summary", "statistic unspecified"),
                hold="pereira-peak" if key == "sigma_uts" else "",
                history={
                    "crosshead_mm_per_min": 0.5,
                    "protocol": "ASTM E8/E8M-22 as reported",
                    "specimens_per_condition": 3,
                    "specimen_temperature_verification": "unresolved",
                    "source_condition": group,
                },
            )
    payload = b.result()
    return _catalog(payload, sha256(canonical(payload)).hexdigest(), _TRACK)
