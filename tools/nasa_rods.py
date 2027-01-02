"""De Groh, Ellis & Loewenthal, NASA/TM–2007-214663. Condition-resolved columns only."""

from __future__ import annotations

import argparse
import json
from decimal import Context, Decimal, localcontext
from hashlib import sha256
from pathlib import Path

from opensolids.observations._builder import ObservationRows
from opensolids.observations._storage import IntegrityError, canonical

PACK = (
    Path(__file__).resolve().parents[1]
    / "src/opensolids/observations/_nasa_rods/nasa_rods.json"
)
SID = "degroh07"
URL = "https://ntrs.nasa.gov/citations/20070017311"
SHA = "4c44e918fc06d9fcc2e27b1772ad027694e0ce3df0d27203732b1b2b5f2e66bc"

# As received / after simulated braze. The headers in Table 7 differ from
# section II.A. The individual table temperatures govern, including 23.0 °C.
_TENSILE = "25 200 500 650 800"
_COMPRESSION = "23.0 350.0 500.0 650.0 800.0"
_ASSAYS = {
    3: ("sigma_uts", "MPa"),
    4: ("sigma_y", "MPa"),
    5: ("elongation", "%"),
    6: ("reduction_of_area", "%"),
    7: ("compressive_yield", "MPa"),
}
_RODS = {
    "cucrzr": (
        "CuCrZr",
        "Cu, 1.0 wt% Cr, 0.1 wt% Zr (C18150)",
        _TENSILE,
        {
            3: ("564.4 487.2 293.9 119.5 21.2", "266.3 205.9 89.4 46.3 21.5"),
            4: ("549.9 452.2 283.2 112.6 19.9", "105.9 93.8 66.4 35.9 19.2"),
            5: ("11.2 17.4 20.3 20.7 41.8", "34.6 34.1 45.9 41.5 46.7"),
            6: ("62.6 49.9 38.1 15.5 37.8", "79.2 76.8 78.2 47.9 46.0"),
            7: ("501.4 379.9 259.2 96.2 18.1", "94.0 67.0 47.5 30.1 15.9"),
        },
    ),
    "cucr": (
        "Cu-0.9Cr",
        "Cu, 0.9 wt% Cr (C18200)",
        _TENSILE,
        {
            3: ("495.2 408.1 206.5 104.0 25.3", "245.1 186.0 62.5 32.0 17.4"),
            4: ("441.8 396.1 206.4 100.5 21.7", "89.7 77.6 42.7 23.4 14.6"),
            5: ("18.3 9.6 1.6 2.8 9.6", "36.7 34.4 31.4 26.6 25.2"),
            6: ("60.1 21.6 7.0 6.4 11.5", "70.5 65.7 29.6 24.4 23.5"),
            7: ("450.0 307.4 221.1 83.4 15.6", "93.2 55.5 33.0 19.9 11.4"),
        },
    ),
    "amzirc": (
        "AMZIRC",
        "Cu, 0.15 wt% Zr (C15000)",
        "25 200 400 500 600 650 800",
        {
            3: (
                "510.9 444.4 345.2 265.3 45.3 33.5 15.1",
                "233.0 180.7 153.2 105.9 54.2 36.1 16.9",
            ),
            4: (
                "501.9 438.5 342.9 262.9 39.8 28.8 14.0",
                "32.8 26.9 24.5 25.2 22.7 17.2 10.1",
            ),
            5: (
                "19.5 19.3 20.1 21.2 79.3 82.4 64.6",
                "45.6 44.8 28.9 39.8 47.5 56.7 44.7",
            ),
            6: (
                "57.2 54.6 58.6 62.9 49.2 52.8 49.1",
                "76.0 72.1 46.4 49.8 38.8 41.9 38.6",
            ),
            7: ("464.0 365.7 273.6 27.7 9.6", "111.0 64.1 38.7 16.2 9.7"),
        },
    ),
    "glidcop": (
        "GlidCop Al-15",
        "Cu, 0.15 wt% Al, 0.17 wt% O (C15715)",
        _TENSILE,
        {
            3: ("464.5 338.3 184.2 126.3 70.4", "408.1 302.2 174.5 124.9 69.7"),
            # Table 4 repeats Table 3 in both columns at all five temperatures.
            # Withhold the unresolved tensile yield series. Retain the other tests.
            5: ("20.5 20.9 18.4 9.8 12.8", "25.2 25.8 18.3 13.2 16.6"),
            6: ("74.1 38.3 21.2 11.9 11.8", "80.9 65.8 24.5 15.0 11.8"),
            7: ("432.9 241.6 160.0 103.0 52.2", "348.3 204.8 152.3 102.3 52.0"),
        },
    ),
    "84hip": (
        "GRCop-84",
        "Cu, 6.65 wt% Cr, 5.85 wt% Nb",
        "25 200 400 600 800",
        {5: ("19.2 24.1 12.5 9.1 4.9", "19.6 25.4 12.5 10.2 4.7")},
    ),
}

# Table 10 p.23 ground truth in MPa, h, 1/s. Table 11 p.25 gives A, n for
# initial engineering stress in MPa. Keep step-loaded tests out of these groups.
_CREEP = {
    ("ar", 500): (
        "6.857E-20",
        "5.46637",
        "140 156 170 178 185 195 210",
        "150 33.2 19.5 14.1 14.5 22.3 8.2",
        "2.51E-08 7.90E-08 1.55E-07 2.22E-07 1.94E-07 9.00E-08 3.95E-07",
    ),
    ("935", 500): (
        "2.489E-14",
        "4.46268",
        "67 73 79 84",
        "21.7 7.41 8.7 4.8",
        "2.60E-06 8.51E-06 7.00E-06 8.22E-06",
    ),
    ("ar", 650): (
        "4.040E-10",
        "2.13871",
        "25 30 34",
        "27.9 11 8.1",
        "3.68E-07 6.92E-07 6.88E-07",
    ),
    ("935", 650): (
        "8.059E-17",
        "7.07106",
        "25 30 32 34",
        "54.8 13 16.8 7.53",
        "5.65E-07 3.41E-06 2.36E-06 5.88E-06",
    ),
}

_CYCLE = "Simulated braze heat cycle, no joint. Heat from 25 °C to 935 °C and hold 22.5 ± 2.5 min. Cool to 871 °C at 1.7 °C/min, then to 538 °C at 2.8 °C/min. Free cool to room temperature."
_RATE = "Strain control 0.005 mm/mm/min, flowing Ar 2.5 L/min for hot tests. "
_TENS = _RATE + "Extensometer on gauge. Table 4 gives tensile yield at 0.2% offset."
_COMP = (
    _RATE
    + "Compression measured from crosshead displacement on 5 × 10 mm cylinders. Table 7 gives 0.2% offset magnitudes. Its 23 and 350 °C coordinates take precedence over the generic temperature list in §II.A."
)
_TEST = "Constant-load tensile creep in vacuum. Initial stress based on original section. Rate reported from the slope between primary and tertiary creep. Table 11 fits rates only. The source gives no uncertainty or design factors."
_HIP = "Only the explicit HIP columns in Table 5. Other GRCop-84 columns are pooled across routes or ambiguous. Table 5 does not establish a separate HIP sample count."
_GC = "Table 4 repeats both columns of Table 3 exactly for this alloy. Tensile yield is excluded pending clarification."
_UNITS = {
    "MPa": ("Pa", 10**6),
    "%": ("1", Decimal(".01")),
    "h": ("s", 3600),
    "1/s": ("1/s", 1),
}


def _source(b):
    b.tables["sources"].append(
        {
            "source_id": SID,
            "title": "Comparison of GRCop-84 to Other High Thermal Conductive Cu Alloys",
            "year": "2007",
            "publisher": "NASA Glenn Research Center",
            "doi": "",
            "url": URL,
            "accessed": "2027-01-01",
            "rights": "NTRS reports public distribution and Public Use Permitted. Numerical test facts only.",
            "rights_url": URL,
            "sha256": SHA,
            "notes": "NASA/TM–2007-214663, Tables 1–7 and 10–11. See §II.A for tests and §III.B for counts. No pooled GRCop-84 strengths.",
            "track": b.track,
        }
    )
    b.credits[SID] = {
        "authors": "Henry C. de Groh III, David L. Ellis and William S. Loewenthal",
        "doi": "",
        "license": "Public Use Permitted (NTRS)",
        "version": "NASA/TM–2007-214663",
        "license_url": URL,
        "changes": "Indexed individual property and test data by processing history. No report, image or endorsement included.",
    }


def _strength(b):
    for code, (grade, composition, temps, groups) in _RODS.items():
        for j, label in enumerate(("ar", "935")):
            cid = f"degroh07-{code}-{label}"
            hip = code == "84hip"
            extra = _HIP if hip else _GC if code == "glidcop" else ""
            basis = "HIP powder metallurgy" if hip else "hard-drawn rod"
            state = basis + (" + simulated braze 935 °C" if j else ", as received")
            history = {
                "composition_table_1": composition,
                "starting_material": basis,
                "cycle": label,
                "strain_rate_per_min": "0.005",
            }
            b.condition(
                cid,
                grade,
                "conventional" if hip else "wrought",
                state,
                "HIP compact" if hip else "rod, 3/8 to 3/4 in starting diameter range",
                " ".join(
                    s
                    for s in (composition + ".", _CYCLE if j else "As received.", extra)
                    if s
                ),
            )
            for number, columns in groups.items():
                key, unit = _ASSAYS[number]
                comp = number == 7
                for t, y in zip(
                    (_COMPRESSION if comp else temps).split(),
                    columns[j].split(),
                    strict=True,
                ):
                    n = (
                        ""
                        if hip
                        else "1"
                        if code == "amzirc" and t in ("400", "500", "600", "650")
                        else "2"
                    )
                    attrs = {"offset_pct": 0.2} if number in (4, 7) else {}
                    notes = [_COMP if comp else _TENS, extra]
                    if comp:
                        notes.append(
                            "Sample count follows the Table 7 caption for non-GRCop alloys."
                        )
                    loc = f"Table {number}, p. {12 + (number - 1) // 2}, {grade} {'Braze 935' if j else 'as received'}{' HIP' if hip else ''}, {t} °C"
                    b.add(
                        SID,
                        cid,
                        key,
                        y,
                        unit,
                        locator=loc,
                        temp=t,
                        method="compression_offset" if comp else "uniaxial_tensile",
                        history={**history, **attrs},
                        statistic="single test" if n == "1" else "reported mean",
                        notes=" ".join(v for v in notes if v),
                        n=n,
                        steps=(
                            "Direct tabular reading at the specified temperature. No strength interpolation.",
                        ),
                    )


def _creep(b):
    for (state, temp), (a, n, stress, life, rate) in _CREEP.items():
        cid = "degroh07-cucrzr-" + state
        for s, L, r in zip(stress.split(), life.split(), rate.split(), strict=True):
            loc = f"Table 10, p. 23, CuCrZr {'as received' if state == 'ar' else 'Braze 935'}, {temp} °C, {s} MPa"
            loading = {
                "case_id": f"{cid}-{temp}c-{s}mpa",
                "control": "constant load",
                "stress_MPa": s,
                "stress_measure": "initial engineering",
                "environment": "vacuum",
                "endpoint": "failure",
                "fit_locator": "Table 11, p. 25",
                "A_per_s_MPa_to_minus_n": a,
                "exponent": n,
                "fit_range_MPa": [stress.split()[0], stress.split()[-1]],
                "fit_range_basis": "Observed initial stress extrema in Table 10",
            }
            b.tables["loading"].append(
                {
                    "source_id": SID,
                    "condition_id": cid,
                    "locator": loc,
                    "life_unit": "h",
                    "event_observed": 1,
                    "details_json": json.dumps(loading, sort_keys=True),
                }
            )
            for key, value, unit in (
                ("creep_rupture_time", L, "h"),
                ("steady_creep_rate", r, "1/s"),
            ):
                b.add(
                    SID,
                    cid,
                    key,
                    value,
                    unit,
                    temp=str(temp),
                    locator=loc,
                    method="tensile_creep",
                    statistic="single test",
                    n="1",
                    history={"cycle": state, "stress_MPa": s},
                    notes=_TEST,
                    steps=(
                        "Direct test value. Rate and life retain the same test case.",
                    ),
                )


def build():
    with localcontext(Context(prec=40)):
        b = ObservationRows("NASA copper tests", _UNITS, {})
        _source(b)
        _strength(b)
        _creep(b)
        return canonical(b.result())


if __name__ == "__main__":
    from opensolids.observations._nasa_rods import NASA_RODS_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = build()
    if sha256(raw).hexdigest() != NASA_RODS_SHA256:
        raise IntegrityError("Review the NASA rod tests")
    if args.write:
        PACK.write_bytes(raw)
    if raw != PACK.read_bytes():
        raise IntegrityError("Rebuild nasa_rods.json")
    print(f"Verified {PACK.name} ({len(raw):,} bytes)")
