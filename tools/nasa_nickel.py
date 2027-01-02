"""Transcribe the two IN718 experiments in NASA CR-198426 §§5.6–5.7."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path

from opensolids.observations._builder import ObservationRows
from opensolids.observations._storage import IntegrityError, canonical

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "src/opensolids/observations/_nasa_nickel/nasa_nickel.json"
SID = "bast95"
URL = "https://ntrs.nasa.gov/citations/19960008692"
SHA = "7f39ae620ff92c4ad4b857428d5c6cd60f093d2416efd4cc4b68920afbf0eed6"
PSI = D("0.45359237") * D("9.80665") / D("0.0254") ** 2
# Table A.5, temperature °F → (life h, stress psi), in printed order.
_RUPTURE = {
    "1000": (
        "27.8 133.2 256.0 814.9 1731.0 8473.0 21523.6",
        "158000 150000 145000 140000 134000 124000 118000",
    ),
    "1100": (
        "28.2 62.0 151.9 367.5 2327.6 10606.2 33990.7",
        "135000 130000 123000 117000 105000 94000 86000",
    ),
    "1200": (
        "10.6 30.8 150.0 747.2 3131.5 7263.0 10232.0",
        "115000 108000 96000 87000 78000 68000 63000",
    ),
    "1300": (
        "18.0 70.5 182.7 476.8 808.0 2870.7 6048.0",
        "86000 76000 68000 60000 55000 44000 37000",
    ),
}
# Table 7. Stress amplitudes are computed in the publication, not measured.
_TMF = (
    ("45", "0.0100", "0.0050", "126500"),
    ("140", "0.0075", "0.0029", "116380"),
    ("750", "0.0050", "0.0011", "98670"),
    ("9750", "0.0040", "0.0003", "93610"),
)


def _source(b):
    b.tables["sources"].append(
        {
            "source_id": SID,
            "track": b.track,
            "title": "Probabilistic Material Strength Degradation Model for Inconel 718 Components Subjected to High Temperature, High-Cycle and Low-Cycle Mechanical Fatigue, Creep and Thermal Fatigue Effects",
            "year": "1995",
            "publisher": "NASA Lewis Research Center",
            "doi": "",
            "url": URL,
            "accessed": "2027-01-01",
            "rights": "NTRS lists Public Use Permitted. Original journal and conference rights remain separate. Numerical facts only.",
            "rights_url": URL,
            "sha256": SHA,
            "notes": "NASA CR-198426, Tables 7, 8 and A.4–A.6. Secondary source. Do not duplicate rupture data from CR-195284, Table A.3.",
        }
    )
    b.credits[SID] = {
        "authors": "Callie C. Bast and Lola Boyce",
        "doi": "",
        "version": "NASA CR-198426",
        "license": "Public Use Permitted (NTRS)",
        "license_url": URL,
        "changes": "Transcribed individual test results with heat treatments. Converted stress, temperature and time to SI. Checked reported regression coefficients.",
        "sha256_basis": "Original PDF, NASA NTRS archive copy.",
    }


def _case(b, cid, loc, unit, details):
    b.tables["loading"].append(
        {
            "source_id": SID,
            "condition_id": cid,
            "locator": loc,
            "life_unit": unit,
            "event_observed": 1,
            "details_json": json.dumps(details, sort_keys=True),
        }
    )


def _rupture(b):
    cid = SID + "-718-rupture"
    note = (
        "Stress rupture bars from a flat pancake. Orientation, control details, scatter and replicate count unreported. "
        "Treat each tabulated rupture life as one reported result. No creep rate or stress interpolation. "
        "Credited to Barker, Ross and Radavich (1970), ref. 2."
    )
    b.condition(
        cid,
        "IN718",
        "unspecified",
        "Anneal 1800 °F for 2 h, air cool. Age 1325 °F for 8 h, furnace cool at 100 °F/h to 1150 °F for 8 h, air cool.",
        "flat pancake, 21 in diameter × 1 in thick",
        note,
        reported="Inconel 718",
    )
    for temp, (hours, psi) in _RUPTURE.items():
        for life, stress in zip(hours.split(), psi.split(), strict=True):
            loc = f"Table A.5, p. 70, {temp} °F, {stress} psi. See §5.6 and Table A.6."
            load = {
                "case_id": f"{cid}-{temp}f-{stress}psi",
                "mode": "tensile_creep",
                "control": "unspecified",
                "stress_psi": stress,
                "stress_MPa": str(D(stress) * PSI / 10**6),
                "stress_measure": "reported rupture strength",
                "endpoint": "rupture",
            }
            _case(b, cid, loc, "h", load)
            b.add(
                SID,
                cid,
                "creep_rupture_time",
                life,
                "h",
                locator=loc,
                temp=temp,
                temp_unit="degF",
                method="tensile_creep",
                statistic="reported rupture life",
                notes=note,
                flags=["orientation unknown", "secondary source"],
                history={"anneal_degF": 1800, "age_degF": [1325, 1150]},
                steps=(
                    "Keep rupture strength paired with its reported life and setpoint. Convert h to s, psi to MPa and °F to K.",
                ),
            )


def _tmf(b):
    cid = SID + "-718-tmf"
    note = (
        "In-phase triangular temperature and strain cycling at 0.0056 Hz between 600 and 1200 °F. "
        "Total and plastic strain amplitudes in Table 7. Reported stress amplitudes calculated via Eq. 12 using E = 25 million psi. "
        "The printed strains imply 25.3 million psi in every row. This inverse check is not an elastic measurement. Mean stress, ratio and scatter unspecified. "
        "Credited to Kuwabara, Nitta and Kitamura (1983), ref. 17."
    )
    b.condition(
        cid,
        "IN718",
        "forged",
        "Anneal 1253 K for 1 h, water quench. Age 997 K for 8 h, cool at 55 K/h to 893 K for 8 h, air cool.",
        "round forging, 11 mm diameter, 15 mm gauge",
        note,
        reported="Inconel 718",
    )
    for n, total, plastic, stress in _TMF:
        loc = f"Table 7, p. 26, {n} cycles. See §5.7, Eq. 12 and Tables A.4 and A.6."
        load = {
            "case_id": f"{cid}-{int(n):04d}",
            "mode": "in_phase_thermomechanical_fatigue",
            "control": "strain",
            "waveform": "triangular",
            "phase_angle_deg": 0,
            "nominal_loading_frequency_Hz": "0.0056",
            "temperature_range_degF": [600, 1200],
            "temperature_range_K": [
                float((D(t) - 32) * 5 / 9 + D("273.15")) for t in (600, 1200)
            ],
            "total_strain_amplitude": total,
            "plastic_strain_amplitude": plastic,
            "calculated_stress_amplitude_psi": stress,
            "calculated_stress_amplitude_Pa": float(D(stress) * PSI),
            "stated_E_psi": "25000000",
            "implied_E_psi": "25300000",
            "endpoint": "failure",
        }
        _case(b, cid, loc, "cycle", load)
        b.add(
            SID,
            cid,
            "tmf_cycles",
            n,
            "1",
            locator=loc,
            method="in_phase_thermomechanical_fatigue",
            statistic="cycles to failure",
            notes=note,
            flags=["orientation unknown", "secondary source", "nonisothermal"],
            history={"anneal_K": 1253, "age_K": [997, 893]},
            steps=(
                "Retain complete cycles, not reversals. Keep the loading range separate from an isothermal test coordinate.",
            ),
        )


def build():
    b = ObservationRows("NASA nickel", {"1": ("1", 1), "h": ("s", 3600)}, {})
    _source(b)
    _rupture(b)
    _tmf(b)
    return canonical(b.result())


if __name__ == "__main__":
    from opensolids.observations._nasa_nickel import NASA_NICKEL_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = build()
    if sha256(raw).hexdigest() != NASA_NICKEL_SHA256:
        raise IntegrityError("Review the NASA nickel pack")
    if args.write:
        PACK.write_bytes(raw)
    if raw != PACK.read_bytes():
        raise IntegrityError("Rebuild nasa_nickel.json")
    print(
        "Verified 28 IN718 rupture times and four in-phase thermomechanical fatigue results."
    )
