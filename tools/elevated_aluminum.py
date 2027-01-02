"""Allen (Virginia Tech, 2012). Appendix A tests and Appendix B constant-load rates."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from opensolids.observations._builder import ObservationRows
from opensolids.observations._elevated_aluminum import ELEVATED_ALUMINUM_SHA256
from opensolids.observations._storage import IntegrityError, canonical

PACK = (
    Path(__file__).resolve().parents[1]
    / "src/opensolids/observations/_elevated_aluminum/elevated_aluminum.json"
)

_URL = "https://vtechworks.lib.vt.edu/server/api/core/bitstreams/b96b3a87-5286-449f-a4ab-2c2e9e57fefa/content"
_SOURCE = "allen12"
_ORIGINAL = "26e6078a43d0c54d352259d9fc2ceac5bcdd6a70b47398653420232537511d0b"
_SCALES = {
    "GPa": ("Pa", 10**9),
    "MPa": ("Pa", 10**6),
    "%": ("1", Decimal("0.01")),
    "1/s": ("1/s", 1),
}
_OFFSET = (
    "Thesis §3.3 pp. 27, 32 states 0.02% offset. The related Summers et al. "
    "review (DOI 10.1186/s40038-015-0007-5) states 0.2%. Offset unresolved."
)
_HEATING = {"heating_rate_degC_per_min": 50, "soak_s": 600, "soak_load": "zero"}
_PROTOCOL = (
    "Starting temper. Elevated tests used induction heating at 50 °C/min with no load and "
    "a 10 min soak. Heating may alter the starting temper. No cooling path or "
    "long-term retention is implied. Section 2.5 gives typical composition only. "
    "Table 3-1 assigns three mechanical and one laser extensometer test per setpoint, "
    "without identifying the instrument or specimen in each appendix row. " + _OFFSET
)

# Keep printed precision and row order, including identical results. In A-1 and
# A-2 the source explicitly equates room temp with 25 °C. Headings in source units.
# A: °C, E (GPa), yield (MPa), ultimate (MPa), area reduction (%).
# B: °C, initial stress (MPa), Excel and Matlab secondary rates (1/s).
_A1 = """
25 70 275 344 18.15
25 71 276 343 17.04
25 70 277 348 17.32
25 74 276 347 14.72
50 71 279 346 12.72
50 69 279 347 15.06
50 71 276 343 14.81
50 72 278 344 13.08
100 66 271 328 16.80
100 67 272 332 15.65
100 67 275 334 15.12
100 67 271 335 14.77
150 62 247 281 40.18
150 62 253 284 40.54
150 61 251 286 38.73
150 62 249 283 39.83
200 54 219 228 71.36
200 55 215 227 71.09
200 50 219 230 71.46
200 54 213 227 69.34
250 44 137 156 87.50
250 43 142 158 87.66
250 42 148 161 87.36
250 44 133 159 85.64
300 41 88 89 97.05
300 43 88 91 96.49
300 41 89 90 96.85
300 44 89 90 95.91
350 37 68 70 97.57
350 36 67 70 97.65
350 37 67 69 97.49
350 36 70 70 97.44
400 26 44 48 94.83
400 27 44 48 95.44
400 28 44 47 95.58
400 28 48 49 95.80
450 18 24 28 90.43
450 19 24 31 92.65
450 22 26 31 88.72
450 20 29 30 90.64
500 16 16 18 77.90
500 16 15 18 84.97
500 15 15 18 69.58
500 14 15 15 74.29
"""
_A2 = """
25 66 317 330 30.76
25 63 319 331 30.59
25 69 319 332 31.18
25 70 322 336 36.54
50 73 311 323 39.74
50 74 310 321 39.85
50 66 314 326 39.72
50 67 316 329 39.85
100 69 296 301 42.90
100 65 298 304 44.03
100 70 299 304 48.68
100 66 301 307 48.57
150 62 277 277 54.90
150 66 280 280 55.32
150 66 281 281 55.47
150 62 282 282 57.60
200 64 239 239 61.87
200 59 234 234 61.27
200 57 241 241 61.08
200 59 253 253 65.05
250 56 177 177 48.08
250 56 174 175 46.81
250 53 180 181 47.15
250 52 177 178 43.93
300 43 101 103 66.09
300 44 104 106 67.20
300 50 103 106 67.24
300 46 96 100 73.33
350 41 62 64 79.98
350 42 61 65 80.18
350 40 64 67 80.96
350 41 67 71 80.58
400 29 32 34 93.76
400 33 31 33 94.07
400 29 28 30 93.97
400 33 34 37 93.94
450 20 12 14 97.90
450 20 12 14 97.57
450 21 13 15 97.40
450 19 15 17 99.61
500 11 8 10 95.18
500 13 8 10 95.03
500 14 9 11 96.84
500 10 10 12 97.24
"""
_B1 = """
200 160 1.83E-04 1.83E-04
200 160 1.52E-04 1.52E-04
200 160 1.52E-04 1.52E-04
200 140 6.52E-05 6.52E-05
200 140 7.59E-05 7.59E-05
200 140 8.48E-05 8.48E-05
200 120 3.57E-05 3.57E-05
200 120 4.33E-05 4.33E-05
200 120 4.13E-05 4.13E-05
250 100 4.29E-04 4.29E-04
250 100 4.18E-04 4.18E-04
250 80 2.39E-04 2.38E-04
250 80 1.86E-04 1.86E-04
250 60 9.23E-05 9.23E-05
250 60 9.35E-05 9.37E-05
300 50 1.57E-04 1.59E-04
300 50 1.78E-04 1.85E-04
300 50 1.69E-04 1.69E-04
300 40 6.46E-05 6.46E-05
300 40 7.04E-05 7.13E-05
300 40 6.65E-05 6.65E-05
300 35 3.23E-05 3.26E-05
300 35 4.72E-05 4.72E-05
300 35 3.88E-05 3.88E-05
350 30 2.73E-04 2.72E-04
350 30 2.50E-04 2.52E-04
350 25 1.46E-04 1.50E-04
350 25 1.97E-04 1.98E-04
350 20 6.12E-05 6.12E-05
350 20 7.46E-05 7.47E-05
400 18 4.15E-04 4.20E-04
400 18 3.38E-04 3.38E-04
400 18 3.33E-04 3.35E-04
400 15 1.82E-04 1.82E-04
400 15 1.86E-04 1.86E-04
400 15 1.93E-04 1.93E-04
400 13 1.01E-04 1.00E-04
400 13 8.67E-05 8.70E-05
400 13 9.56E-05 9.56E-05
"""
_B3 = """
200 220 1.34E-05 1.34E-05
200 220 2.18E-05 2.16E-05
200 220 1.39E-05 1.39E-05
200 210 4.83E-06 4.82E-06
200 210 5.72E-06 5.71E-06
200 210 3.37E-06 3.35E-06
200 200 1.90E-06 1.90E-06
200 200 1.54E-06 1.53E-06
200 200 1.83E-06 1.84E-06
250 150 8.74E-06 8.75E-06
250 150 1.44E-05 1.46E-05
250 140 3.19E-06 3.21E-06
250 140 5.20E-06 5.19E-06
250 130 1.53E-06 1.54E-06
250 130 1.98E-06 1.97E-06
300 80 3.68E-06 8.39E-06
300 80 7.22E-06 7.29E-06
300 80 7.25E-06 7.36E-06
300 70 2.89E-06 2.92E-06
300 70 3.35E-06 3.33E-06
300 70 3.68E-06 3.68E-06
300 60 1.47E-06 1.46E-06
300 60 1.75E-06 1.76E-06
300 60 1.42E-06 1.42E-06
350 50 1.85E-05 1.84E-05
350 50 2.93E-05 2.90E-05
350 45 7.32E-06 7.24E-06
350 45 9.02E-06 8.94E-06
350 40 3.63E-06 3.61E-06
350 40 5.29E-06 5.29E-06
400 20 3.14E-05 3.10E-05
400 20 1.93E-05 1.94E-05
400 20 2.56E-05 2.57E-05
400 15 8.10E-06 8.04E-06
400 15 6.08E-06 6.00E-06
400 15 5.70E-06 5.72E-06
400 13 5.43E-06 5.48E-06
400 13 5.11E-06 4.90E-06
400 13 5.39E-06 5.40E-06
"""


def _tension(b, cid, table, heading):
    history = {
        **_HEATING,
        "strain_rate_per_s": 0.001,
        "instrument": "mechanical or laser extensometer, allocation unknown",
    }
    fields = (
        ("E", "GPa"),
        ("sigma_y", "MPa"),
        ("sigma_uts", "MPa"),
        ("reduction_of_area", "%"),
    )
    for index, line in enumerate(table.strip().splitlines(), 1):
        temp, *values = line.split()
        for (prop, unit), value in zip(fields, values, strict=True):
            is_yield = prop == "sigma_y"
            b.add(
                _SOURCE,
                cid,
                prop,
                value,
                unit,
                locator=f"{heading}, row {index}",
                temp=temp,
                method="uniaxial_tensile",
                history={**history, "yield_definition": _OFFSET}
                if is_yield
                else history,
                notes=_OFFSET
                if is_yield
                else "Table 3-1 test panel. Row number identifies the result, not a published specimen ID.",
                n="1",
                statistic="individual tensile test",
                steps=(
                    "Transcribed table cells. Temperature in °C. Keep each four-test panel separate.",
                ),
            )


def _creep(b, cid, table, heading):
    for index, line in enumerate(table.strip().splitlines(), 1):
        temp, stress, xl, mat = line.split()
        loc = f"{heading}, row {index}"
        loading = {
            "mode": "tensile_creep",
            "case_id": f"{cid}-rate-{index:02d}",
            "stress_MPa": stress,
            "control": "constant load",
            "ramp_lbf_per_s": "200",
        }
        b.tables["loading"].append(
            {
                "source_id": _SOURCE,
                "condition_id": cid,
                "locator": loc,
                "details_json": json.dumps(loading, sort_keys=True),
                "event_observed": None,
                "life_unit": None,
            }
        )
        note = (
            "Two slopes for the same test. The procedure allowed termination after about two hours. "
            "No case-level duration, rupture or runout status is reported."
        )
        if max(Decimal(xl), Decimal(mat)) > Decimal(2) * min(Decimal(xl), Decimal(mat)):
            note += " Published slopes differ by more than a factor of two. Check the original before use."
        for tool, value in (("Excel", xl), ("Matlab", mat)):
            b.add(
                _SOURCE,
                cid,
                "creep_rate_" + tool.lower(),
                value,
                "1/s",
                locator=loc,
                temp=temp,
                method="tensile_creep",
                basis="derived",
                history={**_HEATING, "reduction": tool},
                notes=note,
                n="1",
                statistic=f"secondary creep slope ({tool})",
                steps=("Author reduction of a selected secondary region, §4.",),
            )


def _build():
    b = ObservationRows("elevated-aluminum", _SCALES, {})
    b.tables["sources"].append(
        {
            "source_id": _SOURCE,
            "title": "Creep and Elevated Temperature Mechanical Properties of 5083 and 6061 Aluminum",
            "year": "2012",
            "publisher": "Virginia Tech, MS thesis",
            "doi": "",
            "url": _URL,
            "accessed": "2027-01-01",
            "rights": "No open redistribution grant identified. Numerical facts only. The thesis and figures are not bundled.",
            "rights_url": _URL,
            "sha256": _ORIGINAL,
            "track": b.track,
            "notes": "Tables A-1, A-2, B-1 and B-3. Excludes multi-step activation tests and fitted creep laws.",
        }
    )
    b.credits[_SOURCE] = {
        "authors": "Benjamin William Allen",
        "version": "Virginia Tech MS thesis, 2012",
        "license": "No open license identified for the thesis",
        "license_url": _URL,
        "changes": "Transcribed numerical test results in Tables A-1, A-2, B-1 and B-3. Preserved both creep reductions, computed setpoint means and converted units.",
    }
    for alloy, temper, form, tensile, th, creep, ch in (
        (
            "Al5083",
            "H116",
            "unspecified",
            _A1,
            "Table A-1, p. 71",
            _B1,
            "Table B-1, p. 73",
        ),
        ("Al6061", "T651", "plate", _A2, "Table A-2, p. 72", _B3, "Table B-3, p. 75"),
    ):
        cid = f"allen12-{alloy[2:]}-{temper.lower()}"
        b.condition(cid, alloy, "wrought", temper, form, _PROTOCOL)
        _tension(b, cid, tensile, th)
        _creep(b, cid, creep, ch)
    return b.result()


def build():
    from decimal import Context, localcontext

    with localcontext(Context(prec=40)):
        raw = canonical(_build())
    if sha256(raw).hexdigest() != ELEVATED_ALUMINUM_SHA256:
        raise IntegrityError("Changed elevated-aluminum observation pack")
    return raw


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = build()
    if args.write:
        PACK.write_bytes(raw)
    if raw != PACK.read_bytes():
        raise IntegrityError("Rebuild the elevated-aluminum observation pack")
    print(f"Verified {PACK.name} ({len(raw):,} bytes)")
