"""Read the CuCrZr subset of Oliveira's UFSCar thesis from a verified local file."""

from __future__ import annotations

import re
from hashlib import sha256
from pathlib import Path

from ._builder import ObservationRows
from ._load import _catalog
from ._query import Catalog
from ._storage import IntegrityError, canonical
from ._thesis import read_pages

_PDF = "9533064b6a98ea10991dd8c916b1e4aadd9285cf674a41ca2cf879ce32cedf40"
_TABLES = "28c14eb8949940cf16df1f6993f8809390a9fd18d900be3081fa6b6ad6f92195"
_TRACK = "local-oliveira"
_SID = "ufscar-oliveira-2021"
_LINK = "https://repositorio.ufscar.br/items/0dacd081-6011-48ac-b925-82ee23002596"
_RIGHTS = "https://creativecommons.org/licenses/by-nc-nd/3.0/br/"
_CONDITIONS = {
    "0X": ("solution", "solution treated"),
    "450/120": ("450-120", "aged at 450 °C for 120 min"),
    "500/90": ("500-90", "aged at 500 °C for 90 min"),
}
# Some pypdf versions introduce spaces inside words and before decimal commas.
_TERMS = {
    111: ("Tabela 3.2", "laminadas a quente"),
    115: ("1000 °C durante 1 h", "têmpera em água"),
    121: ("aproximadamente -150 ºC", "nitrogênio líquido"),
    122: ("Termopares do tipo K", "1 x 10-3", "direção de laminação"),
    126: ("6 mm de altura e 8 mm de diâmetro", "INSTRON-5500"),
    133: ("450 °C, durante 120 minutos", "500 °C durante 90 minutos"),
    137: ("estado 0X", "Figura 4.8", "1 x 10-3"),
    138: (
        "Tabela 4.1 -",
        "compressivas verdadeiras",
        "T (°C) σy - 0,002ε (MPa) σu - 0,65ε (MPa)",
    ),
    141: ("Figura 4.10", "verdadeira da liga CuCrZr", "uniforme (εu)"),
    142: ("Tabela 4.2 -", "tração verdadeira", "T (°C) Condição σy (MPa) σu (MPa) εu"),
}


def _extract(pages):
    for p, terms in _TERMS.items():
        text = "".join(pages[p].split())
        if any(term.replace(" ", "") not in text for term in terms):
            raise IntegrityError(
                f"Missing Oliveira test conditions or units on PDF page {p}"
            )

    def table(p, end):
        # Only remove whitespace around the decimal mark. The boundaries
        # between numbers still matter, even when the input is digest-pinned.
        text = re.sub(r"(?<=\d)\s*,\s*(?=\d)", ".", pages[p])
        body, sep, _ = text.partition(end)
        if not sep or "θ0 (MPa)" not in body:
            raise IntegrityError(f"Unrecognized Oliveira table extent on PDF page {p}")
        return body.rpartition("θ0 (MPa)")[2].strip()

    # Skip the separate pure Cu panel and both Kocks–Mecking parameters.
    compression = table(138, "A Figura 4.9").partition("CuCrZr ")[2]
    tension = table(142, "Os dados de tração")
    stress = r"(\d+) ± (\d+(?:\.\d+)?) (\d+) ± (\d+(?:\.\d+)?)"
    model = r"\d+\.\d+ \d+"
    c_rows = re.findall(r"(-?\d+) " + stress + " " + model, compression)
    t_rows = re.findall(
        r"(?:(-?\d+) )?(0X|450/120|500/90) " + stress + r" (0\.\d+) " + model,
        tension,
    )
    if [row[0] for row in c_rows] != ["25", "-80", "-150", "-196"] or [
        row[:2] for row in t_rows
    ] != [
        (t if state == "0X" else "", state)
        for t in ("25", "-150")
        for state in _CONDITIONS
    ]:
        raise IntegrityError("Unexpected Oliveira temperature or specimen groups")
    # Each tensile temperature spans three rows in the printed table.
    tensile = [(t_rows[i - i % 3][0], *row[1:]) for i, row in enumerate(t_rows)]
    if any(not 0 < int(row[1]) < int(row[3]) for row in c_rows) or any(
        not 0 < int(row[2]) < int(row[4]) or not 0 < float(row[6]) < 1
        for row in tensile
    ):
        raise IntegrityError("Unexpected Oliveira stress or strain")
    return c_rows, tensile


def _read(path):
    pages = read_pages(
        path,
        name="UFSCar 15656 (Oliveira)",
        digest=_PDF,
        max_size=20_000_000,
        page_count=235,
        pages=tuple(_TERMS),
    )
    data = _extract(pages)
    if sha256(canonical(data)).hexdigest() != _TABLES:
        raise IntegrityError("Oliveira Tables 4.1 and 4.2 failed verification")
    return data


def _builder():
    b = ObservationRows(_TRACK, {"MPa": ("Pa", 10**6), "1": ("1", 1)}, {})
    b.tables["sources"].append(
        {
            "source_id": _SID,
            "track": _TRACK,
            "sha256": _PDF,
            "title": "Estabilidade microestrutural da liga Cu-0,8Cr-0,07Zr após extrusão em canal angular em temperatura criogênica",
            "year": "2021",
            "publisher": "Universidade Federal de São Carlos",
            "url": _LINK,
            "accessed": "2027-01-01",
            "doi": "",
            "rights": "CC BY-NC-ND 3.0 BR",
            "rights_url": _RIGHTS,
            "notes": "Read from an original local copy. Check the repository terms. No PDF or extracted tables included in the release.",
        }
    )
    b.credits[_SID] = {
        "authors": "Pedro Henrique Fernandes Oliveira",
        "version": "UFSCar doctoral thesis, 2021, §§3.1, 3.3, 3.6, 4.1–4.2, Tables 4.1–4.2",
        "license": "CC BY-NC-ND 3.0 BR",
        "license_url": _RIGHTS,
    }
    details = (
        "Hot-rolled cylindrical bar, chemistry in Table 3.2. Solution treated at "
        "1000 °C for 1 h and water quenched before aging where applicable. "
        "Tested before equal-channel angular extrusion. No UNS grade assigned."
    )
    b.condition(
        "oliveira-compression",
        "CuCrZr",
        "wrought",
        "solution treated",
        "compression cylinder, 6 mm high and 8 mm in diameter",
        details,
    )
    for suffix, state in _CONDITIONS.values():
        b.condition(
            f"oliveira-tension-{suffix}",
            "CuCrZr",
            "wrought",
            state,
            "in situ tensile specimen, Fig. 3.9",
            details,
            orientation="rolling direction",
        )
    return b


def oliveira(thesis_pdf: str | Path) -> Catalog:
    """Read pre-extrusion CuCrZr results from the original UFSCar 15656 thesis.

    The local reader requires the pdf extra. It returns true stresses and
    uniform strain for research, separate from engineering strength profiles.
    """
    compression, tension = _read(thesis_pdf)
    b = _builder()
    shared = {
        "initial_strain_rate_per_s": 0.001,
        "solution_temperature_degC": 1000,
        "solution_time_min": 60,
        "quench": "water",
        "stress_basis": "true",
        "processing_stage": "before equal-channel angular extrusion",
    }
    common_flags = ("local source", "sample count unknown", "statistic unspecified")
    spread_kind = "reported ± term, statistical meaning unspecified"
    for row, (t, first, d_first, last, d_last) in enumerate(compression, 1):
        for key, value, error, label in (
            ("compressive_yield", first, d_first, "0.002"),
            ("stress_compressive_true_65", last, d_last, "0.65"),
        ):
            b.add(
                _SID,
                "oliveira-compression",
                key,
                value,
                "MPa",
                temp=t,
                locator=f"Table 4.1, printed p. 106, CuCrZr row {row}, strain label {label}",
                method="uniaxial_compression",
                spread=error,
                kind=spread_kind,
                statistic="reported summary",
                flags=(*common_flags, "positive compressive magnitude"),
                history={
                    **shared,
                    "source_condition": "0X",
                    "apparatus": "INSTRON-5500",
                    "diameter_mm": 8,
                    "height_mm": 6,
                    "source_strain_label": label.replace(".", ","),
                    "source_uncertainty": error.replace(".", ","),
                },
                notes="True compressive stress reported as a positive magnitude. "
                + (
                    "The 0.002 label does not specify an offset construction."
                    if key == "compressive_yield"
                    else "Stress at 0.65 compressive strain magnitude. No fracture strength inferred."
                ),
                steps=("Normalize Portuguese decimal commas to points.",),
            )
    for row, (t, group, proof, d_proof, uts, d_uts, strain) in enumerate(tension, 1):
        suffix, _ = _CONDITIONS[group]
        for key, value, error, unit in (
            ("sigma_y_true", proof, d_proof, "MPa"),
            ("sigma_uts_true", uts, d_uts, "MPa"),
            ("uniform_true_strain", strain, "", "1"),
        ):
            extra = {
                "source_condition": group,
                "apparatus": "Gleeble 3S50, XTMS",
                "source_value": value.replace(".", ","),
                "source_uncertainty": error.replace(".", ","),
            }
            if group != "0X":
                age, minutes = group.split("/")
                extra.update(
                    aging_temperature_degC=int(age), aging_time_min=int(minutes)
                )
            if t == "-150":
                extra.update(
                    cooling="liquid nitrogen spray", sensor="type K thermocouple"
                )
            flags = list(common_flags)
            if key == "sigma_y_true":
                flags.append("yield offset unspecified")
            if t == "-150":
                flags.append("approximate test temperature")
            b.add(
                _SID,
                f"oliveira-tension-{suffix}",
                key,
                value,
                unit,
                temp=t,
                locator=f"Table 4.2, printed p. 110, row {row}, {group}, {t} °C",
                method="uniaxial_tensile",
                spread=error,
                kind=spread_kind if error else "",
                statistic="reported summary",
                flags=flags,
                history={**shared, **extra},
                notes="In situ tension along the rolling direction. The strain column is uniform "
                "true strain as a fraction. The stress columns use true stress. No engineering stresses inferred.",
                steps=("Normalize Portuguese decimal commas to points.",),
            )
    payload = b.result()
    return _catalog(payload, sha256(canonical(payload)).hexdigest(), _TRACK)
