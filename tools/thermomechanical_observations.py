"""Rebuild the reviewed thermomechanical catalog, without downloading source files.

Run with --raw DIR to also check publisher figures, PDF text, and the
underlying expansion supplement. See docs/thermomechanical_observations.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from statistics import mean, stdev

TOOLS = Path(__file__).resolve().parent
OBS = TOOLS.parent / "src/opensolids/observations"
PACK = OBS / "_thermomechanical/thermomechanical.json"
CONTROLS = TOOLS / "data/thermomechanical.json"
sys.path.insert(0, str(OBS))
from _storage import _ORDER, _ROW_KEY, canonical, checked_id, validate_links
from _thermomechanical import THERMOMECHANICAL_SHA256

TRACK = "thermomechanical"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
EXPANSION_PIN = "dbdf5d1164f2222d8790811a991533437c79ae52aa30bda5fe172e64eff381a4"
SCALES = {
    "mm^2/s": ("m^2/s", D("1e-6")),
    "mm/mm": ("1", 1),
    "g/cm^3": ("kg/m^3", 1000),
    "J/(kg*K)": ("J/(kg*K)", 1),
    "W/(m*K)": ("W/(m*K)", 1),
    "GPa": ("Pa", 10**9),
    "MPa": ("Pa", 10**6),
    "1": ("1", 1),
}
HOLDS = {
    "tm-625-mean": (
        "Adamczyk Table 3. Nine displayed IN625 entries average 3.8771 mm²/s. "
        "The printed mean and Fig. 13 target are 3.871. Rounding cannot bridge the gap. "
        "Preserve the entries without correcting or selecting among them."
    ),
    "tm-tosto-cp": (
        "Tosto p. 978 prints 0.54 ± 0.01 J/(kg K). Equation 1 with the reported densities and "
        "diffusivities gives about one thousandth of the Table 4 conductivities in those units. "
        "Confirm the unit, temperature and averaging basis before use."
    ),
    "tm-tosto-k": (
        "Table 4 comes from Eq. 1. The heat capacity printed on p. 978 fails the conductivity "
        "closure check. The propagated uncertainties also depend on this input."
    ),
    "tm-tosto-uts": (
        "Table 5 standard deviations and the ± terms in the results text on p. 980 differ. "
        "The Quality mean also differs. Keep the table and text together for review."
    ),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class Builder:
    def __init__(self, controls):
        self.tables = {name: [] for name in _ORDER}
        self.tables["holds"] = [{"rule": k, "reason": v} for k, v in HOLDS.items()]
        self.details, self.credits, self.support = {}, {}, {}
        for sid, info in controls["sources"].items():
            data = dict(info)
            credit = {
                k: data.pop(k)
                for k in ("authors", "version", "changes", "sha256_basis")
            }
            self.credits[sid] = dict(
                credit, doi=data["doi"], license="CC BY 4.0", license_url=LICENSE
            )
            self.tables["sources"].append(
                dict(
                    data,
                    source_id=sid,
                    accessed="2026-12-31",
                    rights="CC BY 4.0",
                    rights_url=LICENSE,
                    track=TRACK,
                    notes=" ".join(
                        (
                            credit["version"] + ".",
                            credit["changes"],
                            credit["sha256_basis"],
                        )
                    ),
                )
            )

    def condition(
        self,
        cid,
        material,
        route,
        state,
        form,
        details,
        *,
        orientation="unknown",
        reported=None,
    ):
        self.tables["conditions"].append(
            {
                "condition_id": cid,
                "family": material,
                "grade": material,
                "material": reported or material,
                "route": route,
                "state": state,
                "form": form,
                "orientation": orientation,
                "details": details,
                "track": TRACK,
            }
        )

    def add(
        self,
        sid,
        cid,
        prop,
        value,
        unit,
        *,
        locator,
        method,
        history,
        notes,
        basis="measured",
        statistic="reported value",
        temp="",
        spread="",
        kind="",
        n="",
        hold="",
        flags=(),
        specimen=None,
        reference=None,
        block=None,
        steps=(),
    ):
        target, scale = SCALES[unit]
        require(
            isinstance(value, str) and D(value).is_finite() and D(value) > 0, locator
        )
        require(bool(spread) == bool(kind) and (not spread or D(spread) >= 0), locator)
        require(not hold or hold in HOLDS, locator)
        disputed = "unit disputed" in flags
        require(not disputed or bool(hold), "Unresolved units require a hold")
        numeric = temp not in ("", "RT")
        if not numeric:
            flags = (
                *flags,
                "room temperature label" if temp else "temperature unknown",
            )
        row = {
            "source_id": sid,
            "condition_id": cid,
            "track": TRACK,
            "csv_row": None,
            "property": prop,
            "value": value,
            "unit": unit,
            "uncertainty": spread,
            "uncertainty_kind": kind,
            "statistic": statistic,
            "n": n,
            "basis": basis,
            "temperature": temp,
            "temperature_unit": "degC" if numeric else "",
            "T_K": float(D(temp) + D("273.15")) if numeric else None,
            "value_SI": None if disputed else float(D(value) * scale),
            "unit_SI": target,
            "uncertainty_SI": float(D(spread) * scale)
            if spread and not disputed
            else None,
            "reference_K": reference,
            "expansion_kind": "axial strain" if reference is not None else "",
            "locator": locator,
            "notes": notes,
            "flags": "|".join(flags),
            "hold_ids": hold,
        }
        row["row_id"] = sha256(canonical([row[k] for k in _ROW_KEY])).hexdigest()[:24]
        uid = checked_id(row)
        self.tables["observations"].append(row)
        self.tables["screening"].append({"row_id": uid, "split_block": block or sid})
        if hold:
            self.tables["row_holds"].append({"row_id": uid, "rule": hold})
        self.details[uid] = {
            "method": method,
            "history": history,
            "transformations": list(steps),
        }
        if specimen:
            self.details[uid]["specimen_id"] = specimen
        return uid

    def result(self):
        validate_links(self.tables)
        return {
            "tables": self.tables,
            "row_details": self.details,
            "credits": self.credits,
            "support": self.support,
        }


def flash(b, controls):
    """Read only the identifiable, full-span traces. Do not infer missing disks."""
    sid = "tm-chen"
    for panel, series in controls["panels"].items():
        left, right, top, bottom = controls["axes_px"][panel]
        for sample, ys in series.items():
            vendor, machine, layer, recoater, energy, scan = controls["builds"][sample]
            grade = "GRCop-" + sample.split("-")[0]
            cid = f"tm-lpbf-{sample}"
            b.condition(
                cid,
                grade,
                "LPBF",
                "HIP",
                "disks from feature build plate",
                f"GRCop-{sample}, vendor {vendor}, {machine}, {layer} µm. Three graphite-coated disks after HIP. "
                "Thermal transport group only. Disk orientation and individual HIP cycle unspecified.",
            )
            for t, y in zip(controls["temperatures_C"], ys, strict=True):
                # Image coordinates refer to pixel centers, origin top left.
                value = (
                    D(110)
                    - (D(str(y)) - D(str(top))) * 60 / (D(str(bottom)) - D(str(top)))
                ).quantize(D("0.1"))
                b.add(
                    sid,
                    cid,
                    "diffusivity",
                    str(value),
                    "mm^2/s",
                    temp=str(t),
                    basis="digitized",
                    method="xenon_flash",
                    statistic="plotted build group",
                    n="3",
                    locator=f"Fig. 3{panel}, GRCop-{sample}, {t} °C. Table 1 and §§2.3–2.4.",
                    flags=(
                        "digitized",
                        "orientation unknown",
                        "shared build",
                        "repeated measurements",
                    ),
                    block="kt-bhandari",
                    notes="Three disks per block, three readings per disk at each temperature and two cycles. "
                    "Aggregation across cycles unspecified. The ±0.4 mm²/s allowance is for reading the chart only.",
                    history={
                        "block_label": "GRCop-" + sample,
                        "vendor": vendor,
                        "machine": machine,
                        "layer_um": layer,
                        "recoater": recoater,
                        "energy_density_J_mm3": energy,
                        "scan": scan,
                        "instrument": "NETZSCH LFA 467 HT",
                        "flash_source": "xenon lamp",
                        "disk_diameter_mm": 12.56,
                        "approximate_thickness_mm": 2.5,
                        "surface": "400 grit SiC, graphite spray. Removed and reapplied graphite between cycles.",
                        "disks_per_block": 3,
                        "readings_per_disk_at_each_temperature": 3,
                        "cycles": 2,
                        "figure": {
                            "panel": panel,
                            "axes_px": [left, right, top, bottom],
                            "y_range_mm2_s": [110, 50],
                            "x_range_degC": [0, 800],
                            "y_center_px": y,
                            "legend_xy_px": controls["legend_xy_px"][sample],
                            "reading_allowance_mm2_s": 0.4,
                        },
                    },
                    steps=(
                        "Used the test schedule in §2.4 for temperature. Converted marker height on a linear scale to mm²/s, rounded to 0.1.",
                    ),
                )


def free_strain(b):
    """Recover ΔL/L0 from the published secant definition, once per specimen and endpoint."""
    raw = (OBS / "_expansion/expansion.json").read_bytes()
    require(sha256(raw).hexdigest() == EXPANSION_PIN, "Expansion parents changed")
    src = json.loads(raw)
    # Reuse both identities exactly so a query by the original specimen finds both quantities.
    for table in ("conditions", "sources"):
        b.tables[table].extend(src["tables"][table])
    b.credits.update(src["credits"])
    blocks = {r["row_id"]: r["split_block"] for r in src["tables"]["screening"]}
    for parent in src["tables"]["observations"]:
        if parent["property"] != "alpha_mean":
            continue
        uid = checked_id(parent)
        require(
            not parent["hold_ids"]
            and parent["expansion_kind"] == "secant"
            and parent["reference_K"] == 293.15
            and parent["unit"] == "ppm/K"
            and parent["temperature_unit"] == "degC"
            and parent["source_id"] == "sx-chen",
            uid,
        )
        detail = src["row_details"][uid]
        t = parent["temperature"]
        strain = D(parent["value"]) * D("1e-6") * (D(t) - 20)
        b.add(
            "sx-chen",
            parent["condition_id"],
            "eps_th",
            format(strain, "f"),
            "mm/mm",
            temp=t,
            reference=293.15,
            basis="derived",
            statistic="from mean of heating cycles 2 and 3",
            locator=parent["locator"]
            + ". Derived free strain from the §2.6 secant definition.",
            method="secant_to_strain",
            block=blocks[uid],
            specimen=detail["specimen_id"],
            flags=(
                "derived from alpha_mean",
                "shared specimen",
                "orientation unknown",
                "heating cycles 2 and 3",
            ),
            history={
                "parent_row_id": uid,
                "parent_revision": EXPANSION_PIN,
                "parent_pack": "expansion",
                "parent_value": parent["value"],
                "parent_unit": parent["unit"],
                "reference_degC": 20,
                "heating_cycles": [2, 3],
                "instrument": "DIL402C",
                "atmosphere": "argon",
                "pretest_treatment": None,
            },
            notes="ΔL/L₀ reconstructed from the rounded mean coefficient. Inherits its precision and history. "
            "The parent and this value describe one experiment. No local slope or HIP assumption.",
            steps=(
                "Multiplied Appendix A mean CTE in ppm/K by 10⁻⁶ and the interval from 20 °C.",
            ),
        )


def lens(b, controls):
    """Row order is not a specimen identity or thickness assignment."""
    sid = "tm-adamczyk"
    b.support[sid] = [
        {
            "url": controls["figure13_url"],
            "sha256": controls["figure13_sha256"],
            "locator": "Fig. 13, validation targets only. Table 3 supplies the observations.",
        }
    ]
    for index, (material, printed, power, rate, substrate, supplier) in enumerate(
        (
            ("IN625", "IN625", 580, 12.8, "IN625", "TLS Technik"),
            ("SS316L", "316L", 600, 9.2, "S235", "Carpenter Additive"),
        ),
        1,
    ):
        require(controls["columns"][index] == printed, "Recheck Adamczyk table header")
        nickel = material == "IN625"
        cid = "tm-lens-" + printed.lower()
        b.condition(
            cid,
            material,
            "LP-DED",
            "post-build treatment unspecified",
            "machined cylinders",
            f"LENS 850-R, {power} W, {rate} g/min, {substrate} substrate. Laser flash reference coupons. "
            "The authors do not map the three table entries at each temperature to individual disks.",
            reported=printed,
        )
        values = [D(row[index]) for row in controls["table3"]]
        avg, sd = controls["pooled_mean"][index - 1], controls["pooled_sd"][index - 1]
        # Rounding of all reported inputs as well as the summary contributes.
        require(
            (abs(mean(values) - D(avg)) > D("0.001")) == nickel
            and abs(stdev(values) - D(sd)) <= D("0.0011"),
            f"Check pooled statistics for {material}",
        )
        for pos, row in enumerate(controls["table3"], 1):
            temperature = row[0]
            b.add(
                sid,
                cid,
                "diffusivity",
                row[index],
                "mm^2/s",
                temp=temperature,
                method="laser_flash",
                statistic="individual table entry",
                locator=f"Table 3, {printed}, data row {pos} ({temperature} °C). Table 1 and §2.",
                notes="Commercial laser flash reading. Disk thickness, orientation and repeat identity unresolved. "
                "The pooled summary spans three temperatures. It is not an uncertainty on this row.",
                flags=("thickness unassigned", "orientation unknown", "shared series"),
                hold="tm-625-mean" if nickel else "",
                history={
                    "instrument": "NETZSCH LFA 457 MicroFlash",
                    "standard": "ASTM E1461",
                    "technique": "Parker flash",
                    "diameter_mm": 12.7,
                    "possible_thicknesses_mm": [3, 4, 6],
                    "preparation": "Wire EDM, ground through 600 grit, degreased, dried. Matte black coating reported.",
                    "machine": "Optomec LENS 850-R",
                    "laser_power_W": power,
                    "powder_g_min": rate,
                    "layer_mm": 0.5,
                    "hatch_spacing_mm": 0.7,
                    "rotation_deg": 45,
                    "contour_mm_s": 12,
                    "hatch_mm_s": 15,
                    "spot_mm": 1.4,
                    "substrate": substrate,
                    "powder_supplier": supplier,
                    "powder_size_um": [40, 100],
                    "table_data_row": pos,
                    "printed_pooled_mean_mm2_s": avg,
                    "printed_pooled_sd_mm2_s": sd,
                    "calculated_pooled_mean_mm2_s": float(mean(values)),
                },
                steps=(
                    "Selected individual Table 3 entries only. Excluded model predictions and pooled targets.",
                ),
            )


def filament(b, controls):
    sid = "tm-tosto"
    state = "catalytically debound and sintered"
    shared = {
        "machine": "Ultimaker S5",
        "filament": "BASF Ultrafuse 316L",
        "nozzle_mm": 0.6,
        "debinding_C": 120,
        "sintering_max_C": 1380,
        "sintering_atmosphere": "hydrogen",
    }
    pm = "reported ±, definition unspecified"
    b.condition(
        "tm-fff-dsc",
        "SS316L",
        "MEX",
        state,
        "DSC sample",
        "Metal fused filament fabrication. One average is reported without a printing profile or a single test temperature.",
        reported="316L",
    )
    b.add(
        sid,
        "tm-fff-dsc",
        "cp",
        "0.54",
        "J/(kg*K)",
        locator="p. 978, DSC average and §2.2.1(i).",
        method="differential_scanning_calorimetry",
        statistic="reported mean",
        n="3",
        spread="0.01",
        kind=pm,
        hold="tm-tosto-cp",
        history=dict(
            shared,
            instrument="Mettler DSC1 Star System",
            range_C=[25, 250],
            heating_K_min=10,
            atmosphere="nitrogen",
            approximate_mass_mg=8,
        ),
        flags=(
            "unit disputed",
            "single temperature unresolved",
            "printing profile unassigned",
        ),
        notes="One average for three measurements. Preserved the printed unit. "
        "The DSC scan interval does not establish a value at either endpoint.",
    )
    for profile, data in controls.items():
        cid = "tm-fff-" + profile.lower()
        b.condition(
            cid,
            "SS316L",
            "MEX",
            state + ", " + profile,
            "sintered FFF coupons",
            f"Ultrafuse 316L, {profile} setting, {data['layer_mm']} mm layers. "
            "No transfer to laser powder bed fusion. Printing and furnace temperatures describe processing.",
            reported="316L",
        )
        settings = dict(
            shared,
            setting=profile,
            layer_mm=data["layer_mm"],
            walls=data["walls"],
            print_C=data["print_C"],
            speed_mm_s=data["speed_mm_s"],
            infill_line_mm=0.6,
            infill_setting_percent=105,
            flow_percent=dict(
                zip(("wall", "top_bottom", "infill"), data["flow_percent"], strict=True)
            ),
        )
        b.add(
            sid,
            cid,
            "rho",
            data["rho"],
            "g/cm^3",
            locator=f"p. 977, {profile}, density and §2.2.1(iii).",
            method="archimedes",
            n="5",
            statistic="mean",
            spread="0.01",
            kind=pm,
            history=dict(
                settings, cube_side_mm=10, liquid="distilled water", resolution_mg=0.1
            ),
            notes="Five cubes. The authors give no bath temperature.",
        )
        b.add(
            sid,
            cid,
            "diffusivity",
            data["diffusivity"],
            "mm^2/s",
            temp="RT",
            locator=f"p. 978, {profile}, diffusivity and §2.2.1(ii).",
            method="laser_flash",
            statistic="mean",
            n="5",
            spread="0.01",
            kind=pm,
            history=dict(
                settings,
                instrument="NETZSCH LFA 467 HT HyperFlash",
                standard="ASTM E1461",
                size_mm=[12.7, 12.7, 2],
                coating="graphite",
                reported_temperature="ambient",
            ),
            notes="Five samples per printing setting for diffusivity. Ambient temperature has no numerical value.",
        )
        k, dk = data["k"]
        printed_k = D(data["rho"]) * D(data["diffusivity"]) * D("0.54") / 1000
        require(
            990 < D(k) / printed_k < 1010, f"Revisit the Cp discrepancy for {profile}"
        )
        b.add(
            sid,
            cid,
            "k",
            k,
            "W/(m*K)",
            temp="RT",
            basis="derived",
            locator=f"Table 4, {profile}, p. 978, Eq. 1.",
            method="diffusivity_density_heat_capacity",
            statistic="mean",
            spread=dk,
            kind="propagated standard deviation",
            history=dict(settings, closure_with_printed_units_W_m_K=float(printed_k)),
            notes="Conductivity inferred from three separately measured properties. "
            "The study describes three replicates of the response but five for density and diffusivity.",
            flags=("input unit disputed", "replication differs by method"),
            hold="tm-tosto-k",
        )
        uts, sd = data["uts"]
        b.add(
            sid,
            cid,
            "sigma_uts",
            uts,
            "MPa",
            locator=f"Table 5, {profile}, p. 978, compare p. 980.",
            method="uniaxial_tensile",
            statistic="mean",
            spread=sd,
            kind="standard deviation",
            n="3",
            history=dict(
                settings,
                standard="ASTM E8",
                text_mean_MPa=data["uts_prose"][0],
                text_plus_minus_MPa=data["uts_prose"][1],
            ),
            notes="Tensile table values retained. Check the different ± term in the results text.",
            flags=("summary discrepancy",),
            hold="tm-tosto-uts",
        )


def nickel_density(b):
    b.condition(
        "tm-dld-625",
        "IN625",
        "LP-DED",
        "post-build treatment unspecified",
        "cut disks",
        "Direct laser deposition of Höganäs Inconel 625 powder. Initial density for specimens cut in two directions.",
        reported="Inconel 625",
    )
    b.add(
        "tm-promakhov",
        "tm-dld-625",
        "rho",
        "8.422",
        "g/cm^3",
        locator="§2 p. 3, initial density ρ₀. Table 1 p. 2.",
        method="hydrostatic_weighing",
        history={
            "laser_power_W": 1300,
            "travel_mm_s": 20,
            "layer_step_mm": 0.4,
            "beam_diameter_mm": 1,
            "powder_g_min": 5.3,
            "nozzle": "COAX-40-S",
            "powder_supplier": "Höganäs",
            "nominal_thickness_mm": 2,
            "cuts": ["parallel to deposition axis", "perpendicular to deposition axis"],
        },
        notes="Reported once for the group before shock loading. No temperature or individual directional densities reported.",
        flags=("single group value",),
    )


def base_metals(b, controls):
    """Chierici Fig. 10. Base plates only, excluding every welded specimen."""
    sid = "tm-chierici"
    labels = ("Hot rolled", "Horizontal", "Inclined", "Vertical")
    planes = ("H", "HV", "Incl", "VH")
    for key, c in controls.items():
        ticks = c["ticks_y"]
        scale = D(str(c["maximum"])) / (D(str(ticks[-1])) - D(str(ticks[0])))
        tolerance = {"nu": 0.002, "E": 1, "sigma_y": 3, "sigma_uts": 3}[key]
        expected = (
            [0.36, 0.30, 0.25, 0.20, 0.15, 0.10, 0.05, 0]
            if key == "nu"
            else [c["maximum"] * (1 - i / (len(ticks) - 1)) for i in range(len(ticks))]
        )
        residual = max(
            abs((ticks[-1] - y) * float(scale) - target)
            for y, target in zip(ticks, expected, strict=True)
        )
        require(residual < tolerance / 1.5, "Recheck Fig. 10 ticks")
        for label, y, (upper, lower) in zip(
            planes if key == "nu" else labels, c["top_y"], c["caps_y"], strict=True
        ):
            rolled = label == "Hot rolled"
            gauge = key == "nu"
            cid = (
                "tm-316l-"
                + ("gauge-" if gauge else "")
                + label.lower().replace(" ", "-")
            )
            if key in ("nu", "E"):
                b.condition(
                    cid,
                    "SS316L",
                    "wrought" if rolled else "LPBF",
                    "hot rolled" if rolled else "sandblasted, no heat treatment",
                    "unwelded quarto plate" if rolled else "unwelded plate",
                    "Hot-rolled control. Tensile axis relative to rolling unspecified."
                    if rolled
                    else (
                        "Renishaw AM250. Fig. 5a strain-gauge code "
                        + label
                        + ". Keep the original plane code."
                        if gauge
                        else "Renishaw AM250. Orientation as labeled in Fig. 10. No welding heat cycle."
                    ),
                    orientation="unknown" if rolled else label,
                    reported="AISI 316L",
                )
            # Convert bar tops and half the length between the two error caps separately.
            require(
                abs((upper + lower) / 2 - y) < 0.25 and upper < y < lower,
                "Fig. 10 error caps",
            )
            value = (D(str(ticks[-1])) - D(str(y))) * scale
            error = (D(str(lower)) - D(str(upper))) * scale / 2
            history = {
                "machine": "MTS Alliance RT/100",
                "control": "displacement",
                "instruments": "Longitudinal extensometer and transverse strain gauge",
                "figure": {
                    "label": label,
                    "ticks_y_pt": ticks,
                    "top_y_pt": y,
                    "cap_y_pt": [upper, lower],
                    "top_tick": c["maximum"],
                    "bottom_tick": 0,
                    "reading_allowance": tolerance,
                    "maximum_tick_residual": round(residual, 6),
                },
            }
            if not rolled:
                history["printing"] = {
                    "machine": "Renishaw AM250",
                    "layer_um": 50,
                    "power_W": 200,
                    "exposure_us": 80,
                    "point_um": 60,
                    "hatch_um": 110,
                    "rotation_deg": 67,
                    "scan": "meander",
                    "atmosphere": "argon",
                    "oxygen_ppm_below": 1000,
                    "powder_um": [18, 47],
                }
            if gauge:
                history.update(
                    gauge_code=label, elastic_region="after 0.012% strain and 25 MPa"
                )
            b.add(
                sid,
                cid,
                key,
                str(value.quantize(D("0.001") if gauge else D(1))),
                c["unit"],
                spread=str(error.quantize(D("0.001") if gauge else D("0.1"))),
                kind="standard error (digitized)",
                basis="digitized",
                statistic="plotted central value",
                locator=f"Fig. 10 p. 480, {key}, {label}. Fig. 5a and §§2.1–2.5.",
                method="transverse_longitudinal_elastic_strain"
                if gauge
                else "uniaxial_tensile",
                notes=(
                    "Poisson ratio as plotted. HV and VH follow the gauge codes in Fig. 5a. "
                    if gauge
                    else "0.2% proof stress. "
                    if key == "sigma_y"
                    else ""
                )
                + "Unwelded base metal. The caption identifies standard errors. The test temperature is unspecified.",
                flags=("digitized", "group size unspecified"),
                history=history,
                steps=(
                    (
                        "Converted the PDF bar top on a linear axis. Read the standard error as half the span between caps. "
                        "The separate chart-reading allowance is in the plotted units."
                    ),
                ),
            )


def build(controls):
    b = Builder(controls)
    flash(b, controls["chen"])
    free_strain(b)
    lens(b, controls["adamczyk"])
    filament(b, controls["tosto"])
    nickel_density(b)
    base_metals(b, controls["chierici"])
    require(
        len(b.details) == 184 and len(b.tables["row_holds"]) == 16,
        "Unexpected inventory",
    )
    return b.result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="Write only the reviewed pack digest"
    )
    parser.add_argument(
        "--raw", type=Path, help="Also check the original source files under DIR"
    )
    args = parser.parse_args()
    controls = json.loads(CONTROLS.read_text(encoding="utf-8"))
    payload = build(controls)
    if args.raw:
        from thermomechanical_sources import verify

        verify(controls, payload, args.raw)
    content = canonical(payload)
    digest = sha256(content).hexdigest()
    print("Thermomechanical SHA-256", digest)
    require(
        digest == THERMOMECHANICAL_SHA256,
        "Review the thermomechanical inputs before changing the pin",
    )
    if args.write:
        PACK.write_bytes(content)
    require(content == PACK.read_bytes(), "Unexpected thermomechanical pack")
    print("Verified 184 thermomechanical observations, including 16 on hold")


if __name__ == "__main__":
    main()
