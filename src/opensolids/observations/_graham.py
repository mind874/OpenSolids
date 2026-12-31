"""Offline, two-document reader for Graham and King's pre-irradiation tests.

Only the exact source editions are accepted. Neither PDF, any measured
value, nor a cache of the extracted records is included in the library.
"""

from __future__ import annotations

import io
import re
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from ._load import _catalog
from ._query import Catalog
from ._storage import _ORDER, _ROW_KEY, IntegrityError, ObservationError, canonical

_THERMAL = "f5e28dff3984407900507cd7649e3448516f0e610881885c124316cfd53307a2"
_COMPANION = "bb6bc4d5801de9ad5dcbde84f8a1792c13d7355d94ac21bae672b2a8af56be42"
# Independent control over IDs, printed values, units, uncertainties, counts
# and review holds from the frozen research transcription.
_TRANSCRIPTION = "31c04b0eb5544b41db17fa9d2c9d322d98c2bd32fe8fa9052b7407e5a02222a1"
_TRACK = "local-graham-king"
_PROTOCOL = "ni-mines-mechanical"
_HOLDS = {
    "mines-pool": "The pooled diffusivity in Table III is inconsistent with the equal-sized directional groups in Table II.",
    "in-p2-cp": "The IN-P2 heat-capacity uncertainty in Table III differs from the text on page 2.",
}
_PAIR = r"(\d+\.\d+)\s*±\s*(\d+\.\d+)"
_UNITS = {
    "cp": ("J/(g*K)", "J/(kg*K)", Decimal(1000)),
    "diffusivity": ("mm^2/s", "m^2/s", Decimal("1e-6")),
}


def _read(path, digest, osti):
    pdf = Path(path)
    if not pdf.is_file() or pdf.stat().st_size > 300_000:
        raise IntegrityError(f"Expected the original OSTI {osti} PDF at {pdf}")
    blob = pdf.read_bytes()
    if sha256(blob).hexdigest() != digest:
        raise IntegrityError(
            f"Expected the original OSTI {osti} PDF. The file digest differs."
        )
    return blob


def _pages(blob):
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ObservationError(
            "Install opensolids[pdf] to read these local reports"
        ) from exc
    try:
        with PdfReader(io.BytesIO(blob), strict=True) as pdf:
            return [" ".join(page.extract_text().split()) for page in pdf.pages]
    except Exception as exc:
        raise IntegrityError("Could not read the reviewed source edition") from exc


def _extract(thermal, companion):
    """Ignore wrought interpolants, model inputs and all conductivity columns."""
    if (
        len(thermal) != 4
        or len(companion) != 3
        or any(
            text not in page
            for text, page in (
                ("IN-P3 (Inconel 625)", thermal[2]),
                ("625 sample (IN-P3)", thermal[1]),
                ("Table 1. Stainless steel samples", companion[0]),
                ("Table 2. Inconel samples", companion[0]),
                ("TABLE II.", thermal[2]),
                ("TABLE III.", thermal[3]),
                ("TABLE I.", thermal[0]),
            )
        )
    ):
        raise IntegrityError("Check page order, grade and table headers")
    # Parse the identity, route, machine and treatment in the companion paper.
    specimens = re.findall(
        r"((?:SS|IN)-P[1-4]) (Stainless Steel 316L|Inconel (?:625|718)) "
        r"(Laser Powder Bed|Laser Free Form|E-Beam Wire Feed) "
        r"(EOS M290|ProX320B|Optomec|(?:Modified )?Sciaky) (SR1|AN1|AMS 5664)",
        companion[0],
    )
    if len(specimens) != 8 or len({s[0] for s in specimens}) != 8:
        raise IntegrityError("Check companion specimen identities")
    checks = {
        name: (x, dx)
        for name, x, dx in re.findall(
            r"(SS-P[1-4]) " + _PAIR, thermal[0].split("TABLE I.")[-1]
        )
    }
    groups = re.findall(
        r"((?:SS|IN)-P[1-4]) " + _PAIR + " " + _PAIR + " " + _PAIR,
        thermal[3].split("TABLE III.")[-1],
    )
    by_id = {name: (cp, dc, d, dd) for name, cp, dc, d, dd, _, _ in groups}
    directions = re.findall(
        r"(\d{3})[o°]\s*C " + _PAIR + " " + _PAIR, thermal[2].split("TABLE II.")[-1]
    )
    if (
        len(groups) != 8
        or len(by_id) != 8
        or len(checks) != 4
        or any(by_id.get(name, ())[:2] != pair for name, pair in checks.items())
        or [int(r[0]) for r in directions] != list(range(100, 401, 50))
    ):
        raise IntegrityError(
            "Incomplete thermal tables or inconsistent heat capacities"
        )
    for item in specimens:
        sample, grade, *_ = item
        nickel = sample.startswith("IN")
        expected = (
            ("Inconel 625" if sample == "IN-P3" else "Inconel 718")
            if nickel
            else "Stainless Steel 316L"
        )
        if sample not in by_id or grade != expected:
            raise IntegrityError(
                "Check the IN-P3 grade against the companion sample table"
            )
        cp, dc, d, dd = by_id[sample]
        yield item, "cp", "100", cp, dc, None
        yield item, "diffusivity", "100", d, dd, None
        if sample == "SS-P2":
            for t, a, da, b, db in directions:
                yield item, "diffusivity", t, a, da, "parallel"
                yield item, "diffusivity", t, b, db, "perpendicular"


def _source(sid):
    companion = sid == _PROTOCOL
    file = "2396436" if companion else "2396429"
    title = "Mechanical" if companion else "Thermophysical"
    return {
        "source_id": sid,
        "title": "Neutron Irradiation Effects on Additively Manufactured Stainless Steels and Inconels: Pre-Irradiation "
        + title
        + " Property Testing",
        "year": "2019",
        "publisher": "American Nuclear Society",
        "doi": "10.13182/t31169" if companion else "10.13182/t31172",
        "url": "https://www.osti.gov/servlets/purl/" + file,
        "accessed": "2026-12-31",
        "rights": "Local reading only. No license to redistribute is assumed.",
        "rights_url": "",
        "sha256": _COMPANION if companion else _THERMAL,
        "track": _TRACK,
        "notes": "Specimen identification from Tables 1 and 2."
        if companion
        else "Table II directional and Table III pooled means. Table I cross-checks the steel heat capacities.",
    }


def _condition(item, direction):
    sample, grade, process, machine, treatment = item
    state = {
        "SR1": "900 °C stress relief for 3.25 h, air cooled",
        "AN1": "870 °C anneal for 1 h, rapid cool",
        "AMS 5664": "AMS 5664 per authors. 1065 °C for 1 h, age at 760 °C for 10 h and 650 °C for 8 h",
    }[treatment]
    family = {
        "Stainless Steel 316L": "SS316L",
        "Inconel 718": "IN718",
        "Inconel 625": "IN625",
    }[grade]
    prefix = "ss" if family == "SS316L" else "ni-" + family[2:]
    cid = (
        prefix
        + "-mines-"
        + sample[-2:].lower()
        + ("-" + direction if direction else "")
    )
    return {
        "condition_id": cid,
        "family": family,
        "material": grade,
        "grade": family,
        "track": _TRACK,
        "route": "LPBF" if process == "Laser Powder Bed" else "DED",
        "state": state,
        "orientation": direction or "pooled",
        "form": "thermal specimens",
        "details": f"{sample}, {machine}, {process}, {treatment}. Pre-irradiation. "
        "Processing history linked by specimen group in the companion report.",
    }


def graham_king(thermal_pdf: str | Path, companion_pdf: str | Path) -> Catalog:
    """Read unirradiated DSC and flash results from local OSTI 2396429 and 2396436 PDFs.

    Requires the optional PDF extra. The second file resolves process and
    alloy identity. No network access, cache, provider or profile activation.
    """
    thermal = _read(thermal_pdf, _THERMAL, "2396429")
    companion = _read(companion_pdf, _COMPANION, "2396436")
    tables = {name: [] for name in _ORDER}
    tables["holds"] = [{"rule": k, "reason": v} for k, v in _HOLDS.items()]
    tables["sources"] = [
        _source(k) for k in ("ss-mines-th", "ni-mines-thermal", _PROTOCOL)
    ]
    details, conditions, control = {}, {}, []
    for item, prop, t, value, spread, direction in _extract(
        _pages(thermal), _pages(companion)
    ):
        sample = item[0]
        steel = sample.startswith("SS")
        sid = "ss-mines-th" if steel else "ni-mines-thermal"
        condition = _condition(item, direction)
        cid = condition["condition_id"]
        conditions[cid] = condition
        hold = ""
        if prop == "cp" and sample == "IN-P2":
            hold = "in-p2-cp"
        if prop == "diffusivity" and sample == "SS-P2" and not direction:
            hold = "mines-pool"
        loc = (
            f"Table II, PDF p. 3, {direction}"
            if direction
            else f"Table III, PDF p. 4, {sample}"
            if steel
            else f"Table III, p. 4 | {sample} | {prop}"
        )
        unit, target, factor = _UNITS[prop]
        row = {
            "source_id": sid,
            "condition_id": cid,
            "track": _TRACK,
            "csv_row": None,
            "locator": loc,
            "property": prop,
            "statistic": "mean",
            "basis": "measured",
            "n": "3" if direction else "",
            "temperature": t,
            "temperature_unit": "degC",
            "T_K": float(Decimal(t) + Decimal("273.15")),
            "reference_K": None,
            "expansion_kind": "",
            "value": value,
            "unit": unit,
            "value_SI": float(Decimal(value) * factor),
            "unit_SI": target,
            "uncertainty": spread,
            "uncertainty_SI": float(Decimal(spread) * factor),
            "uncertainty_kind": "approximately 95% confidence interval half-width",
            "flags": "local source|pre-irradiation|companion specimen link",
            "hold_ids": hold,
            "notes": (
                "The directional labels describe the tested face relative to the build plate."
                if direction
                else "Directions pooled under the authors' isotropy assumption. Directional tests are limited to SS-P2."
                if prop == "diffusivity"
                else "A calorimetry result for the specimen group. No direction-specific heat capacity."
            )
            + (
                " The introduction mislabels IN-P3. The results and companion Table 2 identify IN625."
                if sample == "IN-P3"
                else ""
            ),
        }
        uid = sha256(canonical([row[k] for k in _ROW_KEY])).hexdigest()[:24]
        row["row_id"] = uid
        control.append([uid, value, unit, spread, row["n"], [hold] if hold else []])
        tables["observations"].append(row)
        tables["screening"].append({"row_id": uid, "split_block": _PROTOCOL})
        if hold:
            tables["row_holds"].append({"row_id": uid, "rule": hold})
        details[uid] = {
            "method": "differential_scanning_calorimetry"
            if prop == "cp"
            else "laser_flash",
            "dependencies": [_PROTOCOL],
            "history": {
                "sample_group": sample,
                "process": item[2],
                "machine": item[3],
                "treatment": item[4],
                "instrument": "LABSYS EVO STA"
                if prop == "cp"
                else "NETZSCH LFA 467 HYPERFLASH",
                "companion_table": 1 if steel else 2,
                "irradiated": False,
            },
            "support": [
                {
                    "source_id": _PROTOCOL,
                    "sha256": _COMPANION,
                    "locator": "Table 1" if steel else "Table 2",
                    "url": "https://www.osti.gov/servlets/purl/2396436",
                }
            ],
        }
    if sha256(canonical(sorted(control))).hexdigest() != _TRANSCRIPTION:
        raise IntegrityError("Thermal transcription, specimen or review mismatch")
    tables["conditions"] = list(conditions.values())
    pack = {
        "tables": tables,
        "row_details": details,
        "support": {},
        "credits": {
            src["source_id"]: {
                "authors": "Mark Graham, Charlie Becquet and Jeffrey King"
                if src["source_id"] == _PROTOCOL
                else "Mark Graham and Jeffrey King",
                "doi": src["doi"],
                "version": "2019 OSTI deposit",
            }
            for src in tables["sources"]
        },
    }
    return _catalog(pack, sha256(canonical(pack)).hexdigest(), _TRACK)
