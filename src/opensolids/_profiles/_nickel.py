"""IN718, IN625 and stainless recipes. Keep dynamic stiffness and model inputs distinct."""

import math

from .. import observations
from ..units import UREG, as_array_with_scalar_flag
from ..validation import DataIntegrityError
from . import _cryo, _handbook
from ._series import (
    Series,
    Source,
    _pack,
    celsius,
    nominal,
    observed,
    proxy,
    reference,
    table,
    tensile_mean,
)

_FAI = Source(
    "failla-718",
    "IN718",
    "simulation",
    "IN718 model for residual stress during LPBF",
    "https://doi.org/10.3390/met14111210",
    "Failla et al. (2024), Appendices A and B, Tables A1–A2",
    "Literature inputs to a process simulation. The model assumes constant density and Poisson ratio. "
    "Thermal expansion convention unspecified. Selected populated columns only.",
)
_MAL = Source(
    "malmelov-625",
    "IN625",
    "simulation",
    "Alloy 625 process simulation",
    "https://doi.org/10.3390/met10010058",
    "Malmelöv, Lundbäck and Lindgren (2020), Table 1",
    "Model inputs taken from literature. Heat capacity has a different temperature grid from modulus. "
    "Expansion convention unspecified. No fusion heat included.",
)
_SPECIAL = Source(
    "special-metals-625",
    "IN625",
    "wrought",
    "Solution-treated ¾-inch hot-rolled rod for elastic properties",
    "https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2",
    "Special Metals, INCONEL alloy 625, pp. 2–3, Tables 2–4",
    "Poisson ratio from the dynamic test series, selected printed Celsius coordinates. "
    "Density is a general alloy figure without test temperature or product condition.",
)
_NAIN = Source(
    "nain-316l",
    "SS316L",
    "simulation",
    "SS316L model for directed energy deposition",
    "https://doi.org/10.3390/ma15124093",
    "Nain et al. (2022), Table 1 and mechanical model",
    "Published model inputs from literature. Poisson ratio is assumed constant. "
    "Expansion convention unspecified.",
)
_BAM_IN = Source(
    "bam-718-geometry",
    "IN718",
    "LPBF",
    "Vertical tower bars, solution treated and aged",
    "https://zenodo.org/records/14617176",
    "Rehmer et al., IN718_final.xlsx v1.1, IN_A_V_1 and IN_A_V_2, A4 and F4",
    "Mean initial geometric density of two bars at 24 °C, 8.241 and 8.233 g/cm³. "
    "Elevated values in this workbook use expansion corrections and are omitted.",
)
_BAM_SS = Source(
    "bam-316l-geometry",
    "SS316L",
    "LPBF",
    "Vertical tower bars, 30 µm layers, 450 °C for 4 h, furnace cooled",
    "https://zenodo.org/records/14616480",
    "Rehmer et al., 316_final.xlsx v1.1, St_T_30_v_1 through St_T_30_v_3, A and F",
    "Mean of three bars. Above 24 °C the workbook corrects initial geometric density using external expansion inputs. "
    "The temperature trend is a calculated estimate.",
)
_HAYWARD = Source(
    "hayward-316l",
    "SS316L",
    "LPBF",
    "100 W, 1200 mm/s, 60 µm hatch, 25 µm layers",
    "https://doi.org/10.1016/j.mtcomm.2025.114583",
    "Hayward et al., Table 3, 1200 mm/s",
    "Approximate isotropic inversion of resonant ultrasound for two samples from one disc. "
    "Reported mean ±0.032. Assumed near room temperature, test temperature unspecified.",
)


def stock_718():
    t = celsius(21, 93, 204, 316, 427, 538, 649, 760)
    return (
        reference("in718-nist", "k"),
        reference("in718-nist", "eps_th"),
        _cryo.nickel_thermal(),
        *_cryo.nickel_dynamic(),
        *_cryo.wrought_strength(),
        *_cryo.hot_forging_strength(),
        *_cryo.forging_20k_strength(),
        *_handbook.series("IN718"),
        table(
            _FAI,
            "k",
            "W/(m*K)",
            celsius(20, 100, 300, 500, 700, 727, 927),
            (11.4, 12.5, 14, 15.5, 21.5, 21, 25),
            origin="model",
        ),
        table(
            _FAI,
            "cp",
            "J/(kg*K)",
            celsius(20, 100, 300, 500, 700, 900),
            (427, 442, 482, 522, 562, 602),
            origin="model",
        ),
        table(
            _FAI,
            "rho",
            "kg/m^3",
            celsius(20, 900),
            (8193, 8193),
            origin="constant_model",
        ),
        table(
            _FAI,
            "E",
            "GPa",
            t,
            (208, 205, 202, 194, 186, 179, 172, 162),
            origin="model",
            room=True,
        ),
        table(
            _FAI,
            "nu",
            "1",
            (t[0], t[-1]),
            (0.3, 0.3),
            origin="constant_model",
            room=True,
        ),
        table(
            _FAI,
            "alpha_model",
            "ppm/K",
            t[1:],
            (12.8, 13.5, 13.9, 14.2, 14.4, 15.1, 16),
            origin="model",
        ),
    )


def as_deposited_718():
    return tuple(
        reference(
            "in718-lpbf-as-deposited",
            key,
            note="As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.",
        )
        for key in ("k", "cp", "rho", "diffusivity")
    )


def aged_718():
    return _cryo.printed_nickel()


def printed_718():
    return (
        *as_deposited_718(),
        *aged_718(),
        reference(
            "in718-lpbf-bhandari",
            "k",
            room=True,
            note="Calculated conductivity for the heat-treated series. The general treatment omits HIP details. "
            "This source is separate from the as-deposited study.",
        ),
        table(
            _BAM_IN,
            "rho",
            "g/cm^3",
            celsius(24),
            (8.237,),
            origin="study_mean",
            room=True,
        ),
        observed(
            observations.pilot,
            ("el-bam-in-a-v-1", "el-bam-in-a-v-2"),
            "E_dynamic",
            celsius(24, 100, 200, 300, 400, 500, 600, 650, 700, 750, 800),
            "Vertical LPBF tower, 1065 °C and 965 °C treatments, aged at 720 and 620 °C",
            "Mean dynamic flexural modulus of two BAM bars. Do not use as a static tensile modulus.",
            room=True,
        ),
        *(reference("in718-lpbf-ab-pht1", key) for key in ("sigma_y", "sigma_uts")),
        *_cryo.deposited_strength(),
        *proxy(
            "Conventional test, handbook fit or model. No matching printed test.",
            *(
                s
                for s in stock_718()
                if s.key not in ("sigma_y", "sigma_uts")
                and (
                    s.key != "k"
                    or s.equation
                    or s.method == "handbook"
                    or s.source.identifier == "lt-hust"
                )
            ),
        ),
    )


def _nist_625():
    return tensile_mean(
        observations.ambench,
        "ni-625-b2-xy-0",
        "RT",
        count=12,
        label="As-built vertical miniature tensile bars, alternating XY scan",
        locator="NIST AM Bench 2022, mini-tensile results_TRUE stress strain.xlsx, true Elastic Modulus!D2:D13",
        note="Mean slope of the true elastic region for 12 specimens. Temperature recorded as RT only.",
    )


def _625_typicals():
    return (
        table(
            _MAL,
            "cp",
            "J/(kg*K)",
            celsius(-18, 21, 93, 204, 316, 427, 538, 649, 760, 871, 982, 1093),
            (402, 410, 427, 456, 481, 511, 536, 565, 590, 620, 645, 670),
            origin="model",
        ),
        nominal(_SPECIAL, "rho", "g/cm^3", 8.44),
        table(
            _MAL,
            "E",
            "GPa",
            celsius(20, 200, 300, 400, 500, 600, 700, 800, 900, 1000),
            (208, 199, 192, 186, 179, 171, 163, 153, 142, 126),
            origin="model",
        ),
        table(
            _SPECIAL,
            "nu",
            "1",
            celsius(21, 316, 538, 760),
            (0.312, 0.300, 0.312, 0.305),
            origin="typical",
            room=True,
        ),
        table(
            _MAL,
            "alpha_model",
            "ppm/K",
            celsius(20, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000),
            (12.7, 13.2, 13.8, 14.6, 15.4, 16.7, 18, 19.2, 20.4, 21.6, 22.9),
            origin="model",
        ),
    )


def printed_625():
    return (
        reference("in625-lpbf-bhandari", "k", room=True),
        _nist_625(),
        *(reference("in625-lpbf-powder-1-st", key) for key in ("sigma_y", "sigma_uts")),
        *proxy(
            "Grade-level model or supplier data without matching AM process or orientation.",
            *_625_typicals(),
        ),
    )


def stock_625():
    return (reference("in625-wrought-bhandari", "k", room=True), *_625_typicals())


def _supra(low_carbon: bool):
    grade = "SS316L" if low_carbon else "SS316"
    product = "316L/4404 (S31603)" if low_carbon else "316/4401 (S31600)"
    source = Source(
        "outokumpu-" + grade.lower(),
        grade,
        "stock",
        f"Supra {product}",
        "https://www.outokumpu.com/en/products/product-ranges/-/media/files/products/supra/outokumpu-supra-range-datasheet.pdf#page=8",
        f"Outokumpu, Supra range, p. 8, Table 7, row {product}",
        "Metric product data. Density lacks a test temperature.",
    )
    return (
        table(source, "k", "W/(m*K)", celsius(20), (15,), origin="typical", room=True),
        table(
            source, "cp", "J/(kg*K)", celsius(20), (500,), origin="typical", room=True
        ),
        nominal(source, "rho", "kg/dm^3", 8),
        table(source, "E", "GPa", celsius(20), (200,), origin="typical", room=True),
    )


def _annealed_expansion(low_carbon: bool):
    # Two separate ASSDA rows happen to agree at the reported precision.
    grade, code, values = (
        ("SS316L", "S31603 / 1.4404", (16.0, 17.0, 18.0))
        if low_carbon
        else ("SS316", "S31600 / 1.4401", (16.0, 17.0, 18.0))
    )
    source = Source(
        "assda-" + grade.lower(),
        grade,
        "stock",
        f"Annealed {code}",
        "https://www.assda.asn.au/images/2015/Technical_Pages/Typical_Physical_Properties_Annealed_Condition.pdf#page=1",
        f"ASSDA, Typical physical properties, annealed condition, p. 1, row {code}",
        "Approximate interval means from 20 °C to each listed temperature. The table gives no individual heat or test method.",
    )
    return table(
        source,
        "alpha_mean",
        "ppm/K",
        celsius(100, 300, 500),
        values,
        origin="typical",
        reference_K=293.15,
    )


def _elastic_316():
    modulus = Source(
        "inco-2980-316",
        "SS316",
        "unspecified",
        "Type 316, conventional grade compilation, unspecified heat",
        "https://nickelinstitute.org/media/8da00e0d350e3e1/2980_nickelpubincoausteniticchromiumnickel.pdf#page=17",
        "INCO 2980, Nickel Institute reprint, p. 17, Table 4, Type 316, after Fredericks and Garofalo",
        "Tension modulus. Use the original million psi and °F columns. The reprint’s parenthetical metric heading is inconsistent. "
        "The secondary Celsius scale is rounded. The specific loading protocol is unresolved.",
        "tension",
    )
    ratio = Source(
        "inco-2978-316",
        "SS316",
        "unspecified",
        "Type 316, conventional grade compilation, unspecified heat",
        "https://nickelinstitute.org/media/8d91ba68dc288de/ni_inco_2978_austeniticchromium_nickelstainlesssteelsatambienttemperaturesmechanicalandphysicalproperties.pdf#page=39",
        "INCO 2978, Nickel Institute reprint, printed p. 37, Table XXXI, Type 316, after Garofalo, Malenock and Smith",
        "Poisson’s ratio with the original temperature grid. No common specimen or heat with the modulus series is established.",
    )

    def imperial(source, key, unit, fahrenheit, values):
        temp = UREG.Quantity(fahrenheit, "degF")
        return Series(
            source,
            key,
            unit,
            tuple(as_array_with_scalar_flag(temp)[0].tolist()),
            values,
            "typical",
            room=True,
            original_temperatures=tuple((f, "degF") for f in fahrenheit),
        )

    return (
        imperial(
            modulus,
            "E",
            "Mpsi",
            (75, *range(200, 1501, 100)),
            (
                28.3,
                28.1,
                27.5,
                26.9,
                26.3,
                25.6,
                24.9,
                24.2,
                23.5,
                22.8,
                22.2,
                21.5,
                20.8,
                20.0,
                19.1,
            ),
        ),
        imperial(
            ratio,
            "nu",
            "1",
            (75, *range(300, 1501, 200)),
            (0.25, 0.26, 0.29, 0.34, 0.30, 0.32, 0.31, 0.24),
        ),
    )


def _matolich():
    # Select a complete, ordered heat with no rejected readings. Keep the raw
    # Fahrenheit grid rather than rounding the final knot from the legacy index.
    rows = sorted(
        observations.steel().find(condition_id="ss-nasa-3a", property="k"),
        key=lambda r: r.T_K,
    )
    if len(rows) != 30 or any(
        r.held
        or r.specimen_id != "3A"
        or r.source_id != "ss-nasa65"
        or r.original["temperature_unit"] != "degF"
        or r.unit != "Btu/(hr*ft*delta_degF)"
        or "IT Btu assumed" not in r.flags
        for r in rows
    ):
        raise DataIntegrityError("Check Type 316 bar 3A records")
    temp = UREG.Quantity([int(r.original["temperature"]) for r in rows], "degF")
    return Series(
        Source(
            "ss-nasa65",
            "SS316",
            "wrought",
            "3A, heat 38514, hot rolled, annealed and pickled",
            rows[0].source.url + "#page=29",
            "J. Matolich Jr., NASA CR-54151, Appendix B, Table B-1",
            "One Type 316 bar measured along the machined section. The source reports ±5% method error. "
            "International Table Btu assumed. Linear interpolation follows the individual readings, including local scatter.",
            rows[0].method,
        ),
        "k",
        "Btu_it/(hr*ft*delta_degF)",
        tuple(as_array_with_scalar_flag(temp)[0].tolist()),
        tuple(r.value for r in rows),
        "observation",
        row_ids=tuple((r.row_id,) for r in rows),
        revision=rows[0].revision,
        input_basis=tuple(r.basis for r in rows),
        original_temperatures=tuple(
            (int(r.original["temperature"]), "degF") for r in rows
        ),
    )


def _mills():
    source = Source(
        "moose-316",
        "SS316",
        "simulation",
        "Grade-level 316 fits without a specified heat or product form",
        "https://mooseframework.inl.gov/releases/moose/2024-03-08/source/solidproperties/ThermalSS316Properties.html",
        "Idaho National Laboratory, MOOSE ThermalSS316Properties (2024-03-08), after K. C. Mills (2002)",
        "Temperature in kelvin. Reported uncertainties of 10% for conductivity, 5% for heat capacity and "
        "3% for density describe the underlying tabulation. No prediction interval or product qualification.",
    )
    t = celsius(25, 1300)
    return proxy(
        "Correlation for Type 316 without a matching product condition.",
        Series(
            source,
            "k",
            "W/(m*K)",
            t,
            (),
            "model",
            coefficients=(6.308, 0.02716, -7.301e-6),
        ),
        Series(source, "cp", "J/(kg*K)", t, (), "model", coefficients=(428.46, 0.1816)),
        Series(
            source,
            "rho",
            "kg/m^3",
            t,
            (),
            "model",
            coefficients=(8089.4, -0.4297, -4.454e-5),
        ),
    )


def stock_316():
    return (
        *(reference("ss316", key) for key in ("k", "cp", "E", "eps_th")),
        _matolich(),
        *(s for s in _supra(False) if s.key != "k"),
        _annealed_expansion(False),
        *_elastic_316(),
        *_mills(),
    )


def stock_316l():
    bars = ("ss-bam-st-c-1", "ss-bam-st-c-2")
    t = celsius(24, 100, 200, 300, 400, 500, 550, 600, 700, 800)
    label = "Hot-rolled 20 mm sheet, 1100 °C, water quenched, parallel to rolling"
    density = Source(
        "bam-316l-sheet",
        "SS316L",
        "wrought",
        label,
        "https://zenodo.org/records/14616480",
        "Rehmer et al., 316_final.xlsx v1.1, St_C_1 and St_C_2, columns A and F",
        "Mean of two bars. The workbook corrects initial geometry for thermal expansion above 24 °C. "
        "St_C_3 repeats the initial dimensions at elevated temperatures and is excluded from this paired series.",
    )
    return (
        reference("ss316l-rolled-eichler", "k"),
        observed(
            observations.experimental,
            bars,
            "E_dynamic",
            t,
            label,
            "Mean dynamic flexural modulus of two bars, St_C_1 and St_C_2. Keep separate from static tensile data.",
            room=True,
        ),
        observed(
            observations.experimental,
            bars,
            "rho",
            t[:1],
            label,
            "Mean geometric density of the same two bars at 24 °C.",
            room=True,
        ),
        *(s for s in _supra(True) if s.key != "rho"),
        _annealed_expansion(True),
        *proxy(
            "Expansion-corrected workbook density, no independent hot density test.",
            table(
                density,
                "rho",
                "g/cm^3",
                t,
                (
                    7.958,
                    7.929,
                    7.889,
                    7.847,
                    7.8025,
                    7.7565,
                    7.733,
                    7.7085,
                    7.659,
                    7.607,
                ),
                origin="calculated",
            ),
        ),
        *proxy(
            "Grade-level model for 316L without a matching stock product.",
            *_model_316l(),
        ),
    )


def _lens_diffusivity():
    """Keep all three table readings at each temperature without inventing a disk ID."""
    db = _pack(observations.thermomechanical)
    native = (40.2, 60.2, 80.2)
    temperatures = celsius(*native)
    groups = []
    for i, t in enumerate(temperatures):
        rows = sorted(
            db.find(condition_id="tm-lens-316l", property="diffusivity", temperature=t),
            key=lambda row: row.history["table_data_row"],
        )
        if [r.history["table_data_row"] for r in rows] != list(
            range(i * 3 + 1, i * 3 + 4)
        ) or any(
            r.held
            or r.value_SI is None
            or r.unit != "mm^2/s"
            or r.basis != "measured"
            or r.source_id != "tm-adamczyk"
            or r.condition.material != "SS316L"
            or r.condition.route != "LP-DED"
            or r.method != "laser_flash"
            or r.T_K != t
            or r.original["temperature_unit"] != "degC"
            or r.original["temperature"] != str(native[i])
            for r in rows
        ):
            raise DataIntegrityError("Check the 316L laser flash table entries")
        groups.append(rows)
    source = db.sources["tm-adamczyk"]
    return Series(
        Source(
            source.source_id,
            "SS316L",
            "LP-DED",
            "LENS 850-R, 600 W, S235 substrate",
            source.url,
            "Adamczyk et al. (2022), Table 3, 316L column",
            "Equal mean of three measured entries per temperature. Thickness and repeat identity unresolved. "
            "Interpolated only between these means. Excludes the pooled target and predicted blade values.",
            "laser_flash",
        ),
        "diffusivity",
        "mm^2/s",
        temperatures,
        tuple(math.fsum(r.value for r in rows) / 3 for rows in groups),
        "observation_mean",
        row_ids=tuple(tuple(r.row_id for r in rows) for rows in groups),
        revision=db.revision,
        input_basis=("measured",) * 3,
        original_temperatures=tuple((x, "degC") for x in native),
    )


def printed_316l():
    bars = tuple(f"ss-bam-st-t-30-v-{i}" for i in (1, 2, 3))
    t = celsius(24, 100, 200, 300, 400, 500, 600, 700, 800)
    return (
        reference(
            "ss316l-ded-bhandari",
            "k",
            room=True,
            note="Laser powder DED conductivity, general heat treatment. LPBF samples at 50 °C "
            "have separate condition IDs in the reference catalog.",
        ),
        observed(
            observations.experimental,
            bars,
            "E_dynamic",
            t,
            _BAM_SS.condition,
            "Mean dynamic flexural modulus of three vertical BAM bars. Fixed cohort through 800 °C.",
            room=True,
        ),
        observed(
            observations.experimental,
            bars,
            "rho",
            t[:1],
            _BAM_SS.condition,
            "Mean of three initial geometric densities at 24 °C.",
            room=True,
        ),
        *_cryo.printed_steel_strength(),
        nominal(_HAYWARD, "nu", "1", 0.261, origin="resonant_ultrasound"),
        *proxy(
            "Density adjusted with external thermal expansion coefficients.",
            table(
                _BAM_SS,
                "rho",
                "g/cm^3",
                t,
                (
                    7.936,
                    7.907666666666667,
                    7.868,
                    7.826,
                    7.782,
                    7.736,
                    7.688,
                    7.638,
                    7.587,
                ),
                origin="calculated",
            ),
        ),
        *proxy(
            "Annealed conventional 316L. Print history and direction are unresolved.",
            _annealed_expansion(True),
        ),
        *proxy(
            "316L model parameter, no matching AM test.",
            *(s for s in _model_316l() if s.key != "k"),
        ),
        _lens_diffusivity(),
    )


def _model_316l():
    temp = celsius(20, 100, 200, 300, 400, 500, 600, 700, 800)
    return (
        table(
            _NAIN,
            "k",
            "W/(m*K)",
            temp,
            (14, 15.1, 16.4, 17.8, 19.1, 20.5, 21.8, 23.2, 24),
            origin="model",
        ),
        table(
            _NAIN,
            "cp",
            "J/(kg*K)",
            temp,
            (450, 490, 522, 545, 555, 566, 583, 600, 614),
            origin="model",
        ),
        table(
            _NAIN,
            "E",
            "GPa",
            temp,
            (192, 186, 178, 170, 161, 153, 145, 137, 110),
            origin="model",
        ),
        table(
            _NAIN,
            "nu",
            "1",
            (temp[0], temp[-1]),
            (0.3, 0.3),
            origin="constant_model",
        ),
        table(
            _NAIN,
            "alpha_model",
            "ppm/K",
            temp,
            (14, 15, 16, 17, 17, 18, 18, 18, 19),
            origin="model",
        ),
    )
