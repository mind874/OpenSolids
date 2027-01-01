"""Rebuild the CuCrZr, IN718 and 316L low-temperature observations.

The default check is offline. Use --raw DIR to repeat the independent
source and digitization checks in docs/low_temperature.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
OBS = TOOLS.parent / "src/opensolids/observations"
PACK = OBS / "_low_temperature/low_temperature.json"
CONTROLS = TOOLS / "data/low_temperature.json"
sys.path.insert(0, str(OBS))
from _builder import ObservationRows, require
from _low_temperature import LOW_TEMPERATURE_SHA256
from _storage import canonical

TRACK = "low-temperature"
SCALES = {
    "W/(m*K)": ("W/(m*K)", 1),
    "microohm*m": ("ohm*m", D("1e-6")),
    "1e-8 V^2/K^2": ("V^2/K^2", D("1e-8")),
    "microvolt/K": ("V/K", D("1e-6")),
    "% IACS": ("S/m", 580000),
    "S/m": ("S/m", 1),
    "J/(g*K)": ("J/(kg*K)", 1000),
    "um/m": ("1", D("1e-6")),
    "%": ("1", D("0.01")),
    "GPa": ("Pa", 10**9),
    "MPa*m^0.5": ("Pa*m^0.5", 10**6),
    "MPa": ("Pa", 10**6),
    "1": ("1", 1),
}
HOLDS = {
    "lt-tobler-geometry": (
        "Table 2, printed p. 99. The crack length divided by width exceeds the reported "
        "0.45 to 0.55 range on p. 92. Retain this specimen for review only."
    ),
    "lt-thermopower": (
        "The absolute thermopower column in Table 8 does not follow from the displayed "
        "Eq. 3 and Table 4 coefficients as read. The experiment used a normal silver reference. "
        "Check units, fitted quantity and reference conversion against the original reduction."
    ),
}


def builder(controls):
    b = ObservationRows(TRACK, SCALES, HOLDS)
    for sid, original in controls["sources"].items():
        data = dict(original)
        data.pop("filename")
        credit = {
            k: data.pop(k) for k in ("authors", "version", "changes", "sha256_basis")
        }
        b.credits[sid] = dict(
            credit,
            doi=data["doi"],
            license=data["rights"],
            license_url=data["rights_url"],
        )
        b.tables["sources"].append(
            dict(
                data,
                source_id=sid,
                track=TRACK,
                notes=" ".join(
                    (credit["version"] + ".", credit["changes"], credit["sha256_basis"])
                ),
            )
        )
    return b


def _matrix(info, columns):
    require(
        info["columns"] == columns.split(), f"Unexpected column order for {columns}"
    )
    for row in info["rows"]:
        require(
            len(row) == len(info["columns"]) and all(isinstance(x, str) for x in row),
            columns,
        )
        yield row


def conductor(b, info):
    cid = "lt-cucrzr-21017"
    b.condition(
        cid,
        "CuCrZr",
        "wrought",
        "Forged, extruded and deformed, then formed at room temperature",
        "6.7 × 11 mm rectangular conductor with 1.6 mm corner radii",
        "Nominal 0.5 wt% Cr, 0.05 wt% Zr. No temper or specific final forming process assigned.",
        reported="CuCrZr_21017",
    )
    outputs = (
        ("E", "GPa", "tensile_unload_reload"),
        ("sigma_y", "MPa", "uniaxial_tensile"),
        ("sigma_uts", "MPa", "uniaxial_tensile"),
        ("reduction_of_area", "%", "uniaxial_tensile"),
        ("electrical_conductivity", "% IACS", "four_point"),
    )
    for temp, *row in _matrix(
        info, "K GPa MPa_yield MPa_uts reduction_area_pct EC_pct_IACS"
    ):
        require(temp in ("77", "295") and D(row[1]) < D(row[2]), "Han group")
        for (key, unit, method), value in zip(outputs, row, strict=True):
            electrical = method == "four_point"
            history = {
                "temperature_basis": "liquid nitrogen"
                if temp == "77"
                else "approximately room temperature",
                "minimum_samples_per_batch": 3,
                "protocol": (
                    "Nominal length 150 mm. Voltage tap spacing about 100 mm."
                    if electrical
                    else "ASTM E8 and E1450 as reported. 100 kN MTS at 0.5 mm/min. Unload/reload for modulus."
                ),
            }
            flags = ["batch result", "exact n unknown"]
            if temp == "295":
                flags.append("approximate test temperature")
            if electrical:
                history["conversion_reference"] = (
                    "https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular447.pdf"
                )
                flags.append("electrical only")
            if key == "sigma_y":
                flags.append("offset unspecified in table")
            b.add(
                "lt-han",
                cid,
                key,
                value,
                unit,
                temp=temp,
                temp_unit="K",
                locator=f"Table 1, p. 6, CuCrZr_21017, {temp} K",
                statistic="reported batch result",
                method=method,
                history=history,
                notes=(
                    "Electrical conductivity relative to the IACS reference. No thermal conductivity inferred."
                    if electrical
                    else "The offset example in Fig. 4 has a different specimen label. Only Table 1 is used."
                ),
                flags=flags,
                spread="1" if electrical else "",
                kind="authors' estimated accuracy, ±1 percentage point IACS"
                if electrical
                else "",
                steps=("100 % IACS = 58 MS/m. Multiply by 580000 for S/m.",)
                if electrical
                else (),
            )


def wires(b, info):
    """Niu et al. The large and small sections underwent different processing."""
    preparation = {
        "CCZL": ("6.7 × 11", "Received age hardened, then cold drawn", 1.10),
        "CCZS": (
            "0.8 × 1.2",
            (
                "Solution treated at 1000 °C for 2 h and water quenched, "
                "drawn from an 8 mm bar, then aged at 425 °C for up to 4 h in Ar with 1% hydrogen"
            ),
            3.97,
        ),
    }
    for code, temp, E, dE, ys, dys, uts, duts in _matrix(
        info, "code K GPa GPa_error MPa_yield MPa_yield_error MPa_uts MPa_uts_error"
    ):
        require(temp == "77" and D(ys) < D(uts), "CuCrZr wire tensile results")
        cid = "lt-cucrzr-" + code.lower()
        size, state, strain = preparation[code]
        b.condition(
            cid,
            "CuCrZr",
            "wrought",
            state,
            f"Drawn wire, {size} mm cross section",
            "Cu with 0.54 wt% Cr and 0.046 wt% Zr. The two wires represent different batches. "
            "The stated processing conditions do not establish identity with the Han et al. conductor.",
            reported=f"CuCrZr ({code})",
        )
        for prop, value, error in (
            ("E", E, dE),
            ("sigma_y", ys, dys),
            ("sigma_uts", uts, duts),
        ):
            modulus = prop == "E"
            flags = ["error type unspecified", "sample count unknown"]
            if code == "CCZS":
                flags.append("exact aging duration unresolved")
            if prop == "sigma_y":
                flags.append("yield offset unspecified")
            b.add(
                "lt-niu",
                cid,
                prop,
                value,
                "GPa" if modulus else "MPa",
                temp=temp,
                temp_unit="K",
                locator=f"Table I, p. 2, CuCrZr, {size} mm, 77 K",
                method="tensile_unload_reload" if modulus else "uniaxial_tensile",
                spread=error,
                kind="reported ± error, type unspecified",
                flags=flags,
                history={
                    "wire": code,
                    "drawing_true_strain": strain,
                    "extensometer_length_mm": 25,
                    "displacement_rate_mm_per_min": 0.5,
                    "unload_reload_strain_pct": 1.5,
                    "test_control": "displacement",
                },
                notes="Reported summary at 77 K. The authors do not define the ± terms or state the replicate count. "
                "Modulus from an unload/reload cycle. The Al60 comparison is excluded.",
            )


def hot_forging(b, info):
    """Ono et al. Keep the printed tensile temperatures independent of the fatigue series."""
    cid = "lt-in718-hot-forged"
    b.condition(
        cid,
        "IN718",
        "forged",
        "Hot forged after heating to 1473 K. Solution treated at 1233 K for 3.6 ks, water quenched, "
        "aged at 993 K then 898 K for 28.8 ks each",
        "Cylindrical tensile bar, diameter 6.25 mm, 35 mm gauge",
        "Mean gamma grain size about 25 µm. Chemistry in Table 1. "
        "Specimen orientation and replicate count unspecified. Distinct from the transverse Tobler forging.",
        reported="INCONEL 718",
    )
    for temp, proof, uts in _matrix(info, "K MPa_proof MPa_uts"):
        require(temp in ("4", "77", "293") and D(proof) < D(uts), "Ono tensile results")
        for prop, value, column in (
            ("sigma_y", proof, "0.2% proof stress"),
            ("sigma_uts", uts, "ultimate tensile strength"),
        ):
            history = {
                "diameter_mm": 6.25,
                "gauge_length_mm": 35,
                "initial_strain_rate_per_s": 0.00024,
                "mean_gamma_grain_size_um_approx": 25,
                "solution_treatment_K": 1233,
                "aging_K": [993, 898],
                "aging_s_each": 28800,
            }
            if prop == "sigma_y":
                history["offset_pct"] = 0.2
            b.add(
                "lt-ono",
                cid,
                prop,
                value,
                "MPa",
                temp=temp,
                temp_unit="K",
                locator=f"Table 2, p. 343, {column}, {temp} K",
                method="uniaxial_tensile",
                history=history,
                flags=("orientation unknown", "sample count unknown"),
                notes="Reported tensile result. The aggregation statistic and uncertainty are unspecified. "
                "Excludes the separate high-cycle fatigue tests.",
            )


def forging_20k(b, info):
    """Only the 20 K column adds a test temperature to the earlier report."""
    cid = "lt-in718-ams5663-20k"
    b.condition(
        cid,
        "IN718",
        "forged",
        "AMS 5663 forging, solution treated at 1233 K. Aging schedule unspecified here",
        "Forging, tensile specimen geometry unspecified",
        "Mean gamma grain size about 25 µm. Count and orientation unspecified. The stresses "
        "at 4, 77 and 293 K repeat those in Ono et al. (2004). No specimen identity assumed.",
        reported="INCONEL 718",
    )
    (row,) = _matrix(info, "K MPa_proof MPa_uts elongation_pct reduction_area_pct")
    temp, proof, uts, elongation, reduction = row
    require(
        temp == "20"
        and 0 < D(proof) < D(uts)
        and all(0 < D(v) < 100 for v in (elongation, reduction)),
        "Ono 20 K tensile results",
    )
    for prop, value, unit, field in (
        ("sigma_y", proof, "MPa", "0.2% proof stress"),
        ("sigma_uts", uts, "MPa", "tensile strength"),
        ("elongation", elongation, "%", "total elongation"),
        ("reduction_of_area", reduction, "%", "reduction of area"),
    ):
        history = {
            "specification": "AMS 5663",
            "temperature_basis": "liquid hydrogen temperature, §2",
            "solution_treatment_K": 1233,
            "mean_gamma_grain_size_um_approx": 25,
            "shared_stress_source": "lt-ono",
            "excluded_shared_temperatures_K": [4, 77, 293],
        }
        if prop == "sigma_y":
            history["offset_pct"] = 0.2
        b.add(
            "lt-ono-2006",
            cid,
            prop,
            value,
            unit,
            temp=temp,
            temp_unit="K",
            locator=f"Table 1, p. 260, INCONEL 718 (forging), 20 K, {field}",
            statistic="reported mean",
            method="uniaxial_tensile",
            history=history,
            flags=(
                "orientation unknown",
                "sample count unknown",
                "aging schedule unresolved",
            ),
            notes="Section 4.1 identifies Table 1 as averages. No dispersion reported. "
            "Do not import the geometry, strain rate or aging schedule from the 2004 study. "
            "The Ti alloy and fatigue tests are excluded.",
        )


def rolled_plate(b, info):
    """Umezawa (2015). The three final reductions share a source, not a condition."""
    sid = "lt-umezawa"
    symbols = {"20": "circle", "40": "triangle", "60": "square"}
    for reduction in symbols:
        b.condition(
            f"lt-cucrzr-cr{reduction}",
            "CuCrZr",
            "wrought",
            f"Aged then cold rolled, {reduction}% final reduction",
            "plate",
            "Nominal mass % Cr 0.3, Zr 0.1, Mg 0.05, Si 0.02, balance Cu. "
            "Vacuum melted, forged, hot rolled after heating to 1093 K, solution treated at 1223 K, "
            "water quenched, cold rolled, aged at 773 K for 3.6 ks, water quenched and cold rolled again. "
            f"Fig. 6a labels RRR = {info['rrr'][reduction]}.",
            reported="Cu-0.3Cr-0.1Zr",
        )
    outputs = (
        ("sigma_y", "MPa", 10),
        ("sigma_uts", "MPa", 10),
        ("elongation", "%", 2),
        ("reduction_of_area", "%", 2),
    )
    for reduction, temp, *row in _matrix(
        info["tensile"],
        "reduction_pct K MPa_proof MPa_uts elongation_pct reduction_area_pct",
    ):
        require(temp in ("4", "77", "293") and D(row[0]) < D(row[1]), "Umezawa tension")
        for (key, unit, allowance), value in zip(outputs, row, strict=True):
            b.add(
                sid,
                f"lt-cucrzr-cr{reduction}",
                key,
                value,
                unit,
                temp=temp,
                temp_unit="K",
                locator=f"Fig. 4a, p. 4, {symbols[reduction]}, {reduction}% reduction at {temp} K",
                method="uniaxial_tensile",
                basis="digitized",
                statistic="plotted marker",
                flags=("digitized marker", "sample count unknown"),
                notes="Tested along the rolling direction. Proof stress uses 0.2% offset. "
                "Symbols can overlap at the resolution of this chart. Differences smaller than the reading limits are unresolved.",
                history={
                    "loading": "along rolling direction",
                    "control": "displacement",
                    "approx_strain_rate_per_s": 0.0004,
                    "offset_pct": 0.2,
                    "medium": {
                        "4": "liquid helium",
                        "77": "liquid nitrogen",
                        "293": "air",
                    }[temp],
                    "reading_allowance": {"value": allowance, "unit": unit},
                },
                steps=(
                    "Use the reported bath temperatures. Read stress and strain on different linear scales.",
                    "Round to 5 MPa or one percentage point. Cross-check the proof to ultimate ratio against Fig. 5.",
                ),
            )
    for x, y, temp, value in _matrix(info["thermal"], "x_px y_px K W_per_m_K"):
        require(
            3.5 <= float(temp) * 0.93 and float(temp) * 1.07 <= 60,
            "Umezawa conductivity interval",
        )
        b.add(
            sid,
            "lt-cucrzr-cr20",
            "k",
            value,
            "W/(m*K)",
            temp=temp,
            temp_unit="K",
            locator=f"Fig. 7, p. 7, Cu-0.3Cr-0.1Zr, 20% reduction, pixel ({x}, {y})",
            method="steady_state",
            basis="digitized",
            statistic="plotted marker",
            flags=(
                "digitized marker",
                "approximate test temperature",
                "heat flow orientation unresolved",
            ),
            notes="Both coordinates are approximate. Retain the lower CuCrZr series within the 3.5–60 K range "
            "of §2.2. Exclude the OFHC data and higher-temperature markers.",
            history={
                "conductor": "10 × 4 × 50 mm polished strip",
                "temperature_definition": "mean of two carbon-glass thermometers",
                "sensor_spacing_mm": 20,
                "vacuum_Pa": 1e-5,
                "rrr": info["rrr"]["20"],
                "rrr_locator": "Fig. 6a, 20% reduction",
                "reading_allowance": {
                    "pixels": 3,
                    "temperature_pct": 7,
                    "value_pct": 8,
                },
            },
            steps=(
                "Calibrate both log axes using the published 411 × 360 pixel panel.",
                "Read the marker center from the upper-left origin. Keep three significant digits for retrieval.",
            ),
        )


def transport(b, info):
    cid = "lt-in718-age-hardened"
    b.condition(
        cid,
        "IN718",
        "conventional",
        "Age hardened, Rockwell C39",
        "11.3 mm diameter specimen",
        "Mean grain diameter 0.06 mm. Table 1 gives the chemistry but no complete aging cycle, forming history or orientation.",
        reported="Inconel 718",
    )
    outputs = (
        (
            "k",
            "W/(m*K)",
            "steady_state",
            "0.70% between 50 and 200 K. Increases toward 1.5% at 4 K and 2.5% at 300 K.",
        ),
        ("electrical_resistivity", "microohm*m", "electrical_transport", "0.25%."),
        (
            "lorenz_number",
            "1e-8 V^2/K^2",
            "transport_ratio",
            "No separate estimate stated.",
        ),
        (
            "thermopower",
            "microvolt/K",
            "absolute_thermopower",
            "0.5% + 0.2 µV/K at 4 K, 0.2% + 0.05 µV/K at 30 K, 0.1% + 0.03 µV/K above 76 K.",
        ),
    )
    for temp, *row in _matrix(
        info, "K W_per_m_K microohm_m Lorenz_x1e8 microvolt_per_K"
    ):
        require(7 <= int(temp) <= 280, "Hust interval")
        for (key, unit, method, accuracy), value in zip(outputs, row, strict=True):
            flags = ["fit evaluation", "shared specimen"]
            notes = "Table 8 contains smoothed results. No raw replicates or annealed material included."
            if key == "k" and temp == "65":
                notes += " Rounded Eq. 1 coefficients give 5.865003895. Their printing precision can account for the difference from 5.86."
                flags.append("fit coefficient rounding")
            if key in ("electrical_resistivity", "lorenz_number"):
                flags.append("printed resistivity equation mismatch")
                notes += " The printed Eq. 2 exponent i+1 disagrees with Table 8. Powers i−1 reproduce the table. No replacement equation supplied."
            if key == "thermopower":
                flags.append("unresolved fit")
            b.add(
                "lt-hust",
                cid,
                key,
                value,
                unit,
                temp=temp,
                temp_unit="K",
                method=method,
                basis="derived" if key == "lorenz_number" else "published_fit",
                locator=f"Table 8, p. 273, Inconel 718, {temp} K",
                statistic="tabulated fitted value",
                flags=flags,
                notes=notes,
                hold="lt-thermopower" if key == "thermopower" else "",
                history={
                    "uncertainty_basis": "p. 275, estimated at 95% confidence",
                    "reported_uncertainty": accuracy,
                    "conditions": "Table 1, p. 270",
                },
                steps=(
                    "Read the Lorenz ratio column as k times electrical resistivity divided by K.",
                )
                if key == "lorenz_number"
                else (),
            )


def forging(b, info):
    cid = "lt-in718-forged-transverse"
    b.condition(
        cid,
        "IN718",
        "forged",
        "Solution treated and double aged",
        "77 mm square forged bar, 38 mm long × 5.1 mm diameter reduced test section",
        "Mill anneal 1200 K for 1 h. Machined before 1256 K for 45 min, air cool. "
        "992 K for 8 h, furnace cool to 894 K, hold 10 h, air cool.",
        orientation="transverse",
        reported="Inconel 718",
    )
    outputs = (
        ("sigma_y", "GPa"),
        ("sigma_uts", "GPa"),
        ("elongation", "%"),
        ("reduction_of_area", "%"),
    )
    counts = Counter()
    for temp, *row in _matrix(
        info, "K GPa_yield GPa_uts elongation_pct reduction_area_pct"
    ):
        counts[temp] += 1
        index = counts[temp]
        require((row[0] == "") == ((temp, index) == ("295", 2)), "Tobler missing yield")
        for (key, unit), value in zip(outputs, row, strict=True):
            if not value:
                continue
            history = {
                "test": "ASTM E8-72",
                "crosshead_mm_per_s": 0.008,
                "loading": "transverse to forging axis",
                "group_row": index,
                "specimen_id_basis": "Local row identifier. No coupon serial number supplied.",
            }
            flags = ["individual test"]
            if key == "sigma_y":
                history["offset_pct"] = 0.2
                if temp == "76":
                    flags.append("conflicting secondary unit on group mean")
                    history["source_check"] = (
                        "Table 1 pairs 1.342 GPa with 197.4 ksi. The GPa entries support about 194.7 ksi. Exclude both summary columns."
                    )
            b.add(
                "lt-tobler",
                cid,
                key,
                value,
                unit,
                temp=temp,
                temp_unit="K",
                locator=f"Table 1, p. 98, {temp} K, test row {index}",
                method="uniaxial_tensile",
                specimen=f"Tobler-T1-{temp}K-{index}",
                history=history,
                flags=flags,
                n="1",
                statistic="individual test",
                notes="Original GPa and percent cells. No printed averages counted as tests. The second 295 K yield cell is blank.",
            )
    require(counts == {"295": 3, "76": 2, "4": 2}, "Tobler groups")


def elastic(b, info):
    cid = "lt-in718-hot-rolled"
    b.condition(
        cid,
        "IN718",
        "wrought",
        "As received, hot rolled",
        "19 mm rod",
        "Table 1. No aging cycle assigned. Density and ultrasonic velocities enter the elastic calculation.",
        reported="Inconel 718",
    )
    outputs = (
        ("longitudinal_modulus", "GPa", 0.5),
        ("shear_modulus", "GPa", 0.2),
        ("E", "GPa", 0.2),
        ("bulk_modulus", "GPa", 0.2),
        ("nu", "1", 0.0002),
    )
    for temp, *row in _matrix(info, "K C_L_GPa G_GPa E_GPa B_GPa nu"):
        require(4 <= int(temp) <= 295, "Weston grid")
        for panel, ((key, unit, allowance), value) in enumerate(
            zip(outputs, row, strict=True), 1
        ):
            b.add(
                "lt-weston",
                cid,
                key,
                value,
                unit,
                temp=temp,
                temp_unit="K",
                locator=f"Fig. {panel}, p. {190 + panel}, 718 solid trace at {temp} K",
                method="dynamic_ultrasonic",
                basis="digitized_fit",
                statistic="chart reading of fitted curve",
                flags=(
                    "dynamic",
                    "digitized curve",
                    "shared specimen",
                    "temperature on reading grid",
                ),
                notes="Solid IN718 trace only. Temperatures are chart coordinates, not individual test temperatures. Dynamic elastic properties cannot establish static stiffness.",
                history={
                    "frequency_MHz": 10,
                    "mode": "pulse-echo superposition",
                    "fit": "Varshni fits of longitudinal and transverse moduli, then elastic relations",
                    "reading_allowance": {
                        "temperature_K": 1,
                        "value": allowance,
                        "unit": unit,
                    },
                    "reported_mean_fit_difference_pct": {
                        "transverse": 0.06,
                        "longitudinal": 0.05,
                    },
                },
                steps=(
                    "Calibrate the linear axes on both sides of the scan. Read the 718 trace on a common grid.",
                    "Convert plotted units to GPa for moduli. Retain dimensionless Poisson ratio.",
                ),
            )


def deposited(b, info):
    cid = "lt-in718-lp-ded"
    b.condition(
        cid,
        "IN718",
        "LP-DED",
        "Heat treated",
        "Machined tensile specimen",
        "Laser powder directed energy deposition. Specific post-build schedule and orientation left unresolved.",
        reported="Alloy 718",
    )
    outputs = (
        ("sigma_y", "MPa", "red circle", 15),
        ("sigma_uts", "MPa", "black diamond", 15),
        ("elongation", "%", "blue triangle", 2),
    )
    for temp, *row in _matrix(info, "degC MPa_yield MPa_uts elongation_pct"):
        require(temp in ("-195", "25") and D(row[0]) < D(row[1]), "Ahmad group")
        for (key, unit, symbol, allowance), value in zip(outputs, row, strict=True):
            flags = ["digitized marker", "scatter unresolved", "exact n unknown"]
            if key == "sigma_y":
                flags.append("offset unspecified in panel")
            b.add(
                "lt-ahmad",
                cid,
                key,
                value,
                unit,
                temp=temp,
                method="uniaxial_tensile",
                basis="digitized",
                statistic="plotted central marker",
                flags=flags,
                locator=f"Fig. 5b, {temp} °C, {symbol}",
                notes="Original approximate readout. No numerical uncertainty or sample count inferred from obscured error bars. Separate from laser powder bed fusion.",
                history={
                    "reading_allowance": {"value": allowance, "unit": unit},
                    "test_temperature": "nominal from article, not inferred from pixel position",
                    "process_context": "https://ntrs.nasa.gov/citations/20220016353",
                    "context_scope": "Related presentation cites the article. No numerical results, process settings or error bars imported from the presentation.",
                },
                steps=(
                    "Use the elongation axis on the right."
                    if key == "elongation"
                    else "Use the engineering strength axis on the left, excluding panel a true stress.",
                ),
            )


def compact_tension(b, info):
    cid = "lt-in718-forged-compact"
    source = b.tables["conditions"]
    forging = next(
        c for c in source if c["condition_id"] == "lt-in718-forged-transverse"
    )
    b.condition(
        cid,
        "IN718",
        "forged",
        forging["state"],
        "Compact tension specimen, 25.4 mm thick and 50.8 mm wide",
        forging["details"]
        + " Loading and crack propagation transverse to forging. Modified notch for clip gauge.",
        orientation="TS",
        reported="Inconel 718",
    )
    held = []
    for temp, num, aw, kf, edge, load, toughness in _matrix(
        info, "K specimen a_W Kf edge_a Pm_PQ KIc"
    ):
        require(
            D(kf) <= D("0.6") * D(toughness)
            and D(edge) >= D("0.90")
            and D(load) < D("1.10"),
            f"Review Table 2 criteria on compact specimen {num}",
        )
        off_grid = not D("0.45") <= D(aw) <= D("0.55")
        if off_grid:
            held.append(num)
        b.add(
            "lt-tobler",
            cid,
            "fracture_toughness",
            toughness,
            "MPa*m^0.5",
            temp=temp,
            temp_unit="K",
            locator=f"Table 2, p. 99, specimen {num}, K_Ic column",
            method="compact_tension",
            statistic="individual test",
            specimen=num,
            n="1",
            flags=("as reported", "historical protocol", "check crack length"),
            notes="Reported K_Ic. A check of the printed ratios cannot certify the test or supply an allowable. "
            "The text counts three deviations in a/W while four printed ratios exceed 0.55. No published average is used.",
            history={
                "test": "ASTM E399-74 as reported",
                "thickness_mm": 25.4,
                "width_mm": 50.8,
                "orientation": "TS",
                "a_over_W": float(aw),
                "K_f_MPa_sqrt_m": float(kf),
                "edge_over_mean_crack_length": float(edge),
                "P_m_over_P_Q": float(load),
                "precrack_temperature_K": int(temp),
                "loading_rate_MPa_sqrt_m_per_s": 1,
                "medium": {
                    "4": "liquid helium",
                    "76": "liquid nitrogen",
                    "195": "alcohol and dry ice",
                    "295": "ambient air",
                }[temp],
            },
            hold="lt-tobler-geometry" if off_grid else "",
        )
    require(
        set(held) == {"2", "8", "9", "14"} and len(held) == 4,
        "Review compact specimen holds",
    )


def powder_bed(b, info):
    """Kim et al. Use a distinct ID for each specimen geometry and condition."""
    sid = "lt-kim"
    states = {
        "AB": "As built",
        "SA": "Solution annealed at 950 °C for 30 min",
        "SA+A": "Solution annealed at 950 °C for 30 min then aged at 500 °C for 120 min",
        "DA": "Direct aged at 500 °C for 120 min",
    }

    def register(material, treatment, thermal):
        require(
            treatment in states
            and (
                material == "CuCr1Zr"
                or material == "316L"
                and treatment == "AB"
                and not thermal
            ),
            "Kim alloy and state",
        )
        suffix = treatment.lower().replace("+", "")
        cu = material == "CuCr1Zr"
        name = "cucrzr" if cu else "316l"
        cid = f"lt-{name}-lpbf-{suffix}" + ("-k" if thermal else "")
        if not any(c["condition_id"] == cid for c in b.tables["conditions"]):
            configuration = (
                "CuCr1Zr feedstock per CW106C. Powder specification Cr 0.50–1.20%, Zr 0.03–0.30%. "
                if cu
                else "STS 316L powder, reported Cr 16.9%, Ni 11.8%, Mo 2.4%, C 0.02%. "
            )
            if treatment.startswith("SA"):
                configuration += (
                    "The authors report furnace cooling after solution annealing. "
                )
            configuration += (
                "Mean porosity "
                + ("5.3" if cu else "2.8")
                + "% across six random specimens. "
                "Build direction, scan settings and individual coupon porosity unspecified."
            )
            b.condition(
                cid,
                "CuCrZr" if cu else "SS316L",
                "LPBF",
                states[treatment],
                "25 × 25 × 50 mm thermal block"
                if thermal
                else "Pin-loaded tensile bar, 25 mm gauge, 6 × 3 mm section",
                configuration,
                reported="CuCr1Zr" if cu else "STS 316L",
            )
        return cid

    def process(material, treatment):
        return {
            "powder": "CW106C specification" if material == "CuCr1Zr" else "STS 316L",
            "treatment_code": treatment,
            "porosity_mean_pct": 5.3 if material == "CuCr1Zr" else 2.8,
            "porosity_scope": "alloy-level mean on six specimens",
            "build_orientation": "unreported",
            "heat_treatment_locator": "Table 4, p. 26 and §4.2",
        }

    grids = Counter()
    for state, temp, k in _matrix(info["k"], "treatment K W_per_m_K"):
        require(
            temp
            in (
                ("8", "20", "40", "77", "90", "111", "200", "293")
                if state == "DA"
                else ("20", "40", "77", "90")
            ),
            "Kim selected coordinates",
        )
        grids[state] += 1
        b.add(
            sid,
            register("CuCr1Zr", state, True),
            "k",
            k,
            "W/(m*K)",
            temp=temp,
            temp_unit="K",
            locator=f"Table 5, p. 28, {state}, {temp} K",
            method="steady_state",
            basis="derived",
            statistic="reported comparison value",
            flags=(
                "temperature on comparison grid",
                "orientation unknown",
                "sample count unknown",
            ),
            notes="Reported conductivity from axial heating and temperature difference. "
            "The comparison temperatures are not necessarily original test setpoints. "
            "No sample count or experimental uncertainty inferred from the tensile study.",
            history={
                **process("CuCr1Zr", state),
                "protocol": "Conduction cooling, top heater, sensors at the top and bottom. Fourier law, Eq. 1.",
                "apparatus": "Sumitomo RDK-415D",
                "block_mm": [25, 25, 50],
                "temperature_basis": "published comparison grid",
                "direction_relative_to_build": "unresolved",
            },
        )
    require(grids == {"AB": 4, "SA": 4, "SA+A": 4, "DA": 8}, "Kim thermal grid")

    for material, state, temp, yield_, dy, ultimate, du in _matrix(
        info["strength"], "material treatment K YS_MPa YS_error UTS_MPa UTS_error"
    ):
        require(temp == "77" and D(yield_) < D(ultimate), "Kim tensile group")
        cid = register(material, state, False)
        for key, value, spread in (
            ("sigma_y", yield_, dy),
            ("sigma_uts", ultimate, du),
        ):
            flags = ["group mean", "error type unspecified", "orientation unknown"]
            history = {
                **process(material, state),
                "displacement_rate_mm_per_min": 0.1,
                "instrument": "MTDI MINOS 250H. Epsilon 3542-025M-025-LT extensometer.",
                "geometry": "ASTM E8 pin-loaded type as reported",
                "gauge_length_mm": 25,
                "section_mm": [6, 3],
                "bath": "liquid nitrogen",
                "displacement_correction": "after stabilization in the bath",
            }
            if key == "sigma_y":
                if material == "316L":
                    history["offset_pct"] = 0.2
                else:
                    flags.append("yield offset not confirmed for CuCr1Zr")
            b.add(
                sid,
                cid,
                key,
                value,
                "MPa",
                spread=spread,
                kind="reported ± error, type unspecified",
                n="3",
                temp=temp,
                temp_unit="K",
                method="uniaxial_tensile",
                statistic="mean",
                locator=f"Mechanical Table 4, p. 27, {material} ({state}), 77 K",
                flags=flags,
                history=history,
                notes="Three repeat tests per case. The paper does not specify what the ± error measures. "
                "The 0.2% offset discussion is in the 316L section. No comparison stock imported.",
            )


def printed_nickel(b, info):
    """SLM only. Separate the probes, specimen geometries and directions."""
    state = "Solution treated at 980 °C for 1 h, aged at 720 °C for 8 h, cooled at 55 °C/h to 620 °C and held for 8 h"
    cut = "EDM specimens from an approximately 40 mm SLM cube. Table 5 gives typical chemistry limits only. "
    schedule = {
        "solution_C_h": [980, 1],
        "age_C_h": [[720, 8], [620, 8]],
        "cooling_rate_between_aging_steps_C_per_h": 55,
        "instrument": "Quantum Design PPMS, KIT CryoMaK",
        "build_axis": "z",
    }

    def condition(suffix, form, description, direction="unknown"):
        cid = "lt-in718-slm-" + suffix
        b.condition(
            cid,
            "IN718",
            "LPBF",
            state,
            form,
            cut + description,
            orientation=direction,
            reported="Inconel 718",
        )
        return cid

    conductors, gauges = {}, {}
    for axis in ("x", "z"):
        conductors[axis] = condition(
            f"{axis}-transport",
            "Four-probe transport specimen",
            "Section 3 gives approximate transport specimen dimensions. The two measurements need not use the identical coupon.",
            axis,
        )
        gauges[axis] = condition(
            f"{axis}-strain",
            "Dilatometer specimen, 2 mm measuring length",
            "Axis inferred from left-to-right colours in the split x/z legend. Reference length at 290 K.",
            axis,
        )
    cube = condition(
        "heat",
        "Calorimetry cube",
        "Section 3 gives a general mass range of 40–100 mg, not an individual mass. Section 4.4 treats heat capacity as a bulk property.",
    )

    def ordered(key, count):
        rows = info[key]
        require(
            len(rows) == count and all(isinstance(v, str) for row in rows for v in row),
            key,
        )
        temperatures = [D(row[0]) for row in rows]
        require(
            temperatures == sorted(set(temperatures)) and min(temperatures) > 0, key
        )
        return rows

    for prop, count, cid, fig, method, unit, symbol, mask, reported, reading in (
        (
            "k",
            22,
            conductors["x"],
            "7b",
            "four_probe_thermal",
            "W/(m*K)",
            "filled blue x circles",
            "Hollow z symbols and the bulk comparison line are excluded.",
            "Below 1% in §3 for the temperatures retained.",
            4,
        ),
        (
            "cp",
            37,
            cube,
            "10a",
            "heat_pulse",
            "J/(g*K)",
            "filled blue Inconel circles",
            "No x/z split assigned from the caption. Only one SLM series is keyed.",
            "About 0.5% in §3.",
            9,
        ),
    ):
        for t, v in ordered(prop, count):
            below = D(t) < 4
            flags = ["digitized marker", "temperature read from marker"]
            if below:
                flags.append("below approximate 4 K method description")
            b.add(
                "lt-weiss",
                cid,
                prop,
                v,
                unit,
                temp=t,
                temp_unit="K",
                locator=f"Fig. {fig}, p. {6 if prop == 'k' else 7}, {symbol}, near {t} K",
                method=method,
                basis="digitized",
                statistic="plotted marker",
                flags=flags,
                notes=f"{mask} Both coordinates are approximate. Merged high-temperature markers omitted. Instrument estimates do not include chart reading error.",
                history={
                    **schedule,
                    "authors_method_uncertainty": reported,
                    "reading_allowance": {
                        "pixels": 2,
                        "temperature_percent": 4,
                        "value_percent": reading,
                    },
                    "lower_limit_context": "Section 3 describes the campaign as starting at about 4 K. Retained visible markers describe the plot only.",
                },
                steps=(
                    "Calibrate both log axes. Locate the selected filled disks by template matching, omit the unresolved rightmost cluster and round to three significant digits.",
                )
                + (
                    ("Multiply J/(g·K) by 1000 to get J/(kg·K).",)
                    if prop == "cp"
                    else ()
                ),
            )

    for t, x, z in ordered("electrical", 20):
        require(4 <= D(t) <= 295 and D(x) > D(z) > 0, "Electrical traces")
        for axis, value, colour in (("x", x, "violet"), ("z", z, "blue")):
            b.add(
                "lt-weiss",
                conductors[axis],
                "electrical_conductivity",
                value,
                "S/m",
                temp=t,
                temp_unit="K",
                locator=f"Fig. 8b, p. 6, {colour} SLM {axis} trace at {t} K",
                method="four_probe_electrical",
                basis="digitized",
                statistic="chart reading of trace",
                flags=("digitized curve", "temperature on reading grid"),
                notes="Only the two printed traces. The separate bulk dots are excluded. The small x/z separation is comparable with the scale of the stated measurement uncertainty.",
                history={
                    **schedule,
                    "authors_method_uncertainty": "Below 1% in §3.",
                    "reading_allowance": {
                        "pixels": 2,
                        "temperature_percent": 4,
                        "value_percent": 1,
                    },
                },
                steps=(
                    "Calibrate both axes logarithmically. Read the indicated trace and round to 1000 S/m.",
                ),
            )

    for t, *values in ordered("strain", 19):
        require(
            len(values) == (2 if D(t) <= 90 else 1) and 4 <= D(t) <= 300,
            "Dilatometer directions",
        )
        for axis, v in zip("xz", values):
            anchor = t == "290"
            require(
                (D(v) == 0 if anchor else D(v) * (D(t) - 290) > 0) and abs(D(v)) < 2500,
                "Thermal strain sign",
            )
            colour = "violet" if axis == "x" else "blue"
            mapping = "Violet x, blue z by the split legend order, consistent with Fig. 8b. The z trace is not followed through overlap."
            b.add(
                "lt-weiss",
                gauges[axis],
                "eps_th",
                v,
                "um/m",
                temp=t,
                temp_unit="K",
                reference=290.0,
                locator=f"Fig. 9a, p. 7, {colour} Inc718 {axis}, {t} K"
                if not anchor
                else "Fig. 9a, p. 7, explicit TE(290 K) zero",
                method="dilatometry",
                basis="derived" if anchor else "digitized",
                statistic="zero by definition" if anchor else "chart reading of trace",
                flags=("reference zero",)
                if anchor
                else (
                    "digitized curve",
                    "temperature on reading grid",
                    "direction from legend order",
                ),
                notes=f"Axial length change relative to 290 K. {mapping} No slope or coefficient inferred.",
                history={
                    **schedule,
                    "reference_K": 290,
                    "authors_method_uncertainty": "About 30 ppm in §3. No coverage factor given.",
                    "reading_allowance": None
                    if anchor
                    else {"pixels": 2, "temperature_K": 2, "value": 40, "unit": "um/m"},
                },
                steps=(
                    (
                        "Use the stated reference zero."
                        if anchor
                        else "Calibrate the linear axes and read the trace to 10 µm/m."
                    ),
                    "Multiply by 1e-6 for dimensionless strain.",
                ),
            )


def build(controls):
    b = builder(controls)
    conductor(b, controls["han"])
    wires(b, controls["niu"])
    hot_forging(b, controls["ono"])
    forging_20k(b, controls["ono_2006"])
    rolled_plate(b, controls["umezawa"])
    transport(b, controls["hust"])
    forging(b, controls["tobler"])
    compact_tension(b, controls["fracture"])
    powder_bed(b, controls["kim"])
    elastic(b, controls["weston"])
    deposited(b, controls["ahmad"])
    printed_nickel(b, controls["weiss"])
    require(
        len(b.details) == 568 and len(b.tables["row_holds"]) == 43,
        "Low-temperature inventory",
    )
    return b.result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="Write only the reviewed digest"
    )
    parser.add_argument(
        "--raw", type=Path, help="Check local copies of the primary sources"
    )
    args = parser.parse_args()
    controls = json.loads(CONTROLS.read_text(encoding="utf-8"))
    payload = build(controls)
    if args.raw:
        from low_temperature_sources import verify

        verify(controls, args.raw)
    content = canonical(payload)
    digest = sha256(content).hexdigest()
    print("Low-temperature SHA-256", digest)
    require(
        digest == LOW_TEMPERATURE_SHA256,
        "Review the low-temperature evidence before changing the pin",
    )
    if args.write:
        PACK.write_bytes(content)
    require(content == PACK.read_bytes(), "Unexpected low-temperature pack")
    print(
        "Verified 568 low-temperature and companion observations, including 43 on hold"
    )


if __name__ == "__main__":
    main()
