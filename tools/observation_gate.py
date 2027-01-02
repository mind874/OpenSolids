"""Recompute every bundled observation with exact rational unit factors.

Independent of Pint and the extraction scripts. The controls check transcription
to SI and exact lookup semantics, without claiming laboratory reproducibility.
"""

from __future__ import annotations

import json
from collections import Counter
from fractions import Fraction as Q

from opensolids import observations

# Pound mass, standard gravity, inch and the assumed International Table Btu.
# NIST SP 811 Appendix B.8 gives the corresponding rounded factors.
_PSI = Q("0.45359237") * Q("9.80665") / Q("0.0254") ** 2
_BTU = Q("1055.05585262") / (3600 * Q("0.3048") * Q(5, 9))

# Review additions explicitly. Several quantities have identical dimensions
# but different methods, test endpoints or units of count.
_SCALES = {
    "Pa": {"GPa": 10**9, "MPa": 10**6, "psi": _PSI},
    "1": {"%": Q(1, 100), "mm/mm": 1, "1": 1, "um/m": Q(1, 10**6)},
    "1/K": {"ppm/K": Q(1, 10**6)},
    "W/(m*K)": {"W/(m*K)": 1, "Btu/(hr*ft*delta_degF)": _BTU},
    "kg/m^3": {"g/cm^3": 1000},
    "s": {"h": 3600},
    "1/s": {"1/h": Q(1, 3600), "1/s": 1},
    "J/(kg*K)": {"J/(g*K)": 1000, "J/(kg*K)": 1},
    "m^2/s": {"mm^2/s": Q(1, 10**6)},
    "J/m^3": {"MPa": 10**6},
    "Pa*m^0.5": {"MPa*m^0.5": 10**6},
    "ohm*m": {"microohm*m": Q(1, 10**6)},
    "S/m": {"% IACS": 58 * 10**6 // 100, "S/m": 1},
    "V^2/K^2": {"1e-8 V^2/K^2": Q(1, 10**8)},
    "V/K": {"microvolt/K": Q(1, 10**6)},
}
_GROUPS = {
    "Pa": (
        "E",
        "apparent_tensile_modulus",
        "shear_modulus",
        "bulk_modulus",
        "longitudinal_modulus",
        "vickers_hardness",
        "compressive_flow_stress",
        "compressive_yield",
        "sigma_y",
        "sigma_uts",
        "sigma_y_true",
        "sigma_uts_true",
        "stress_true",
        "stress_true_005",
        "stress_true_010",
        "stress_true_020",
        *(f"stress_compressive_true_{i:02}" for i in (1, 2, 5, 10, 15, 20, 25, 30, 35)),
    ),
    "1": (
        "emissivity_ir",
        "tmf_cycles",
        "creep_elongation",
        "creep_reduction_area",
        "creep_strain",
        "elongation",
        "eps_th",
        "fatigue_life_cycles",
        "fatigue_reversals",
        "nu",
        "initial_loading_strain",
        "reduction_area",
        "reduction_of_area",
        "strain_at_uts_true",
        "strain_hardening_exponent",
    ),
    "1/K": ("alpha", "alpha_mean"),
    "W/(m*K)": ("k",),
    "kg/m^3": ("rho",),
    "s": ("creep_rupture_time", "primary_creep_time"),
    "1/s": (
        "minimum_creep_rate",
        "steady_creep_rate",
        "creep_rate_excel",
        "creep_rate_matlab",
    ),
    "J/(kg*K)": ("cp",),
    "m^2/s": ("diffusivity",),
    "J/m^3": ("modulus_of_toughness",),
    "Pa*m^0.5": ("fracture_toughness",),
    "ohm*m": ("electrical_resistivity",),
    "S/m": ("electrical_conductivity",),
    "V^2/K^2": ("lorenz_number",),
    "V/K": ("thermopower",),
}
_EXPECTED = {key: unit for unit, keys in _GROUPS.items() for key in keys}
_EXPANSION = {
    "alpha_mean": ("secant", 293.15),
    "alpha": ("instantaneous from strain slope", None),
    "eps_th": ("axial strain", 293.0),
}
_LIFE = {
    "tmf_cycles": "cycle",
    "fatigue_life_cycles": "cycle",
    "fatigue_reversals": "reversal",
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def temperature(original):
    """Repeat the ledger's 12-place grouping once, before conversion to float."""
    value, unit = original["temperature"], original["temperature_unit"]
    if not unit:
        require(value in ("", "RT"), "Unexpected temperature label")
        return ("RT" if value else "unknown"), None
    require(unit in ("K", "degC", "degF"), "Unexpected temperature scale")
    t = Q(value)
    if unit == "degF":
        t = (t - 32) * Q(5, 9)
    if unit != "K":
        t += Q("273.15")
    require(t >= 0, "Negative absolute temperature")
    return "numeric", float(round(t, 12))


def check_one(row):
    uid, original, key = row.row_id, row.original, row.property
    target = _EXPECTED.get(key)
    require(row.unit_SI == target and row.unit == original["unit"], f"{uid} unit")
    scale = _SCALES[target].get(row.unit)
    require(scale is not None, f"{uid} conversion")
    if scale == _BTU:
        require("IT Btu assumed" in row.flags, f"{uid} Btu convention")
    # A literal number can be present while the physical scale is unresolved.
    # Scope the exception to one reviewed source cell and retain both guards.
    withheld = (row.source_id, row.condition_id, key) == (
        "tm-tosto",
        "tm-fff-dsc",
        "cp",
    )
    if withheld:
        require(
            row.held and "tm-tosto-cp" in row.holds and "unit disputed" in row.flags,
            f"{uid} disputed heat capacity",
        )
    for column in ("value", "uncertainty"):
        raw = Q(original[column]) if original[column] else None
        if column == "value":
            require(raw is not None, f"{uid} missing reading")
        elif raw is not None:
            require(raw >= 0, f"{uid} negative uncertainty")
        require(
            getattr(row, column) == (None if raw is None else float(raw))
            and getattr(row, column + "_SI")
            == (None if raw is None or withheld else float(raw * scale)),
            f"{uid} {column}",
        )
    require(
        row.uncertainty_kind == original["uncertainty_kind"]
        and row.n == (int(original["n"]) if original["n"] else None),
        f"{uid} statistic",
    )
    require(
        (row.temperature_kind, row.T_K) == temperature(original),
        f"{uid} temperature",
    )
    definition = _EXPANSION.get(key, ("", None))
    if key == "eps_th":
        definition = (
            "axial strain",
            {"sx-chen": 293.15, "lt-weiss": 290.0}.get(row.source_id, 293.0),
        )
    require(
        (row.expansion_kind, row.reference_K) == definition,
        f"{uid} expansion definition",
    )
    if row.source_id in ("ss-bam", "el-bam-in718"):
        method = {
            "E": "dynamic_flexural",
            "shear_modulus": "dynamic_torsional",
            "rho": "mass_and_dimensions",
        }
        require(row.method == method.get(key), f"{uid} resonance method")
    # Allen reports rates with no event status or terminal time.
    unit = (
        "h"
        if row.method == "tensile_creep" and row.source_id != "allen12"
        else _LIFE.get(key)
    )
    require(
        row.life_unit == unit and (row.event_observed is None) == (unit is None),
        f"{uid} endpoint units",
    )
    require(
        bool(row.right_censored) == ("right censored" in row.flags), f"{uid} censoring"
    )
    if key in _LIFE:
        require(
            row.unit == "1" and row.value > 0 and row.value.is_integer(),
            f"{uid} fatigue count",
        )
    require(
        row.review_status == ("hold" if row.held else "observation_only"),
        f"{uid} review status",
    )


def check():
    db = observations.bundled()
    kinds, censored = Counter(), Counter()
    keys, pairs = set(), set()
    uncertainties = withheld = 0
    for row in db.find():
        check_one(row)
        filters = {
            "temperature": row.T_K if row.T_K is not None else row.temperature_kind,
            "held": row.held,
            "condition_id": row.condition_id,
            "property": row.property,
            "source_id": row.source_id,
        }
        if row.reference_K is not None:
            filters["reference_temperature"] = row.reference_K
        retrieved = db.get(row.row_id, **filters)
        require(
            retrieved.row_id == row.row_id
            and retrieved.value_SI == row.value_SI
            and retrieved.holds == row.holds
            and retrieved.revision == row.revision,
            f"{row.row_id} lookup",
        )
        kinds[row.temperature_kind] += 1
        keys.add(row.property)
        pairs.add((row.unit, row.unit_SI))
        uncertainties += int(row.uncertainty_SI is not None)
        withheld += int(row.value_SI is None)
        if row.right_censored:
            censored[row.life_unit] += 1
    require(keys == set(_EXPECTED), "Review observation property inventory")
    require(
        kinds == {"numeric": 3461, "RT": 950, "unknown": 155},
        "Review temperature inventory",
    )
    require(censored == {"cycle": 18, "reversal": 19}, "Review right-censored counts")
    require(uncertainties == 596 and withheld == 1, "Review SI inventory")
    return {
        "status": "passed",
        "observations": len(db),
        "property_keys": len(keys),
        "unit_pairs": len(pairs),
        "uncertainties": uncertainties,
        "withheld_SI": withheld,
        "temperature_labels": dict(kinds),
        "right_censored": dict(censored),
    }


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, indent=2, allow_nan=False))
