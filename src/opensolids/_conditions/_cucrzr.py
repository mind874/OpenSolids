"""CuCrZr within-study data. No connection across laboratories or thermal cycles."""

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

_FACTS = "Selected numerical facts and independently implemented formulas only. No license to redistribute the original publication is asserted."
DLR = Publication(
    "thiede19",
    "R. G. Thiede. DLR Forschungsbericht 2019-23, Validation of Damage Parameter Based Finite Element Fatigue Life Analysis Results to Combustion Chamber Type Thermomechanical Fatigue Panel Tests, §§2.1.2, 4.1.",
    "https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf",
    "d104d73c229aeddbd0cfa07f746365c9e4bf4c497774e2343cea81d4cee3d372",
    _FACTS,
    "https://elib.dlr.de/131273/",
)
OSCH = Publication(
    "oschwald",
    "M. Oschwald, D. Suslov & A. Woschnak. Temperature Dependence of Material Properties and its Influence on the Thermal Distribution in Regeneratively Cooled Combustion Chamber Walls. EUCASS.",
    "https://elib.dlr.de/53352/1/EUCASS_Osch_paper.pdf",
    "e3ab727c280b9e8c3f1629f43d4218b69ecd3880295522a715c2166fa531ce65",
    _FACTS,
    "https://elib.dlr.de/53352/",
)
BIFFI = Publication(
    "biffi24",
    "C. A. Biffi, J. Fiocchi, S. Boldrini & A. Tuissi (2024). CuCrZr Alloy Manufactured by LPBF Process: Correlation Between Microstructure, Mechanical and Thermal Properties. Lasers in Manufacturing and Materials Processing 11, 143–153.",
    "https://d-nb.info/1330136861/34",
    "ab0ecb0a74fc46bd70387dede18e01b3c4282ec5ff29741aa8a8aae1c9e44f24",
    CC_BY,
    CC_URL,
    "10.1007/s40516-023-00240-7",
)

_ALPHA = (16.93485, -0.00195, 5.81797e-6, -2.13853e-9)
_REFERENCE = 293.15
# Scale of strain is µm/m. Multiply the secant by (T - reference) exactly
# once. Do not integrate an interval-mean coefficient as a tangent.
_STRAIN = tuple((0, *_ALPHA)[i] - _REFERENCE * (*_ALPHA, 0)[i] for i in range(5))
_FITS = {
    "rho": (
        "kg/m^3",
        (8938.867, -0.40565, -5.89726e-5),
        "Eqs. 4.2–4.3, p. 48",
        "mass, dimensions and thermal expansion",
        "Ambient density adjusted for expansion. Regression of two plate directions.",
    ),
    "cp": (
        "J/(kg*K)",
        (432.561, -0.02753),
        "Eq. 4.9, pp. 50–51",
        "DSC cooling regression",
        "Weak cooling regression (R² 0.14). Unsteady rates near the lower limit. Heating/cooling results differ by up to about 25% at high temperature. No prediction uncertainty supplied.",
    ),
    "k": (
        "W/(m*K)",
        (310.3419, -0.08291, 2.35704e-4, -2.11769e-7),
        "Eqs. 4.13–4.14, p. 53",
        "density, DSC and laser flash, combined regression",
        "Derived fit (R² 0.81). Author estimates about ±9.5% propagated uncertainty in calculated k. This is distinct from the fit interval. Below 400 K the DSC rate was unsteady.",
    ),
    "alpha_mean": (
        "micrometer/(m*K)",
        _ALPHA,
        "Eqs. 4.1 and 4.4, p. 48, Fig. 4.1",
        "uniaxial thermomechanical analysis",
        "Secant referenced to 293.15 K, averaged over both directions. Unsteady heating below 400 K.",
    ),
    "eps_th": (
        "micrometer/m",
        _STRAIN,
        "Eqs. 4.1 and 4.4, pp. 48–49, Fig. 4.1",
        "mean coefficient times temperature difference",
        "OpenSolids derivation from the mean expansion fit and the stated 293.15 K reference.",
    ),
}


def _plate():
    from .._profiles._series import Series, Source
    from ._dataset import bind

    c = DLR.condition(
        "cucrzr-plate",
        "CuCrZr · cold-worked plate · Thiede",
        "CuCrZr",
        "wrought",
        "cold_worked",
        "Elbrodur N rolled cold-worked plate, laboratory thermal cycles",
        manufacturer="KME",
        form="plate",
        work_history="rolled and cold worked",
        composition="wt% Cu 99.425, Cr 0.500, Zr 0.054, Ag 0.005, Fe 0.003, Al 0.001, Sn 0.0008, other ≤0.012 (Table 2.1)",
        orientation="published combined longitudinal and through-thickness fits",
        kind="fit",
        details="IWM thermophysical parameter set. No extrapolated rows at 0, 160 or 1300 K. Test history matters. Cooling heat capacity has low explanatory power.",
        compatibility="One plate and the author's own parameter set in Table 4.1, with direction averaging. Fits use different laboratory cycles. No equivalence to isothermal virgin material, printed parts or a specific direction.",
    )
    data = []
    for key, (unit, coeffs, where, method, notes) in _FITS.items():
        src = Source(DLR.code, c.alloy, c.route, c.state, DLR.url, where, notes, method)
        s = Series(
            src,
            key,
            unit,
            (300.0, 1000.0),
            (),
            "plate_fit",
            coefficients=coeffs,
            reference_K=_REFERENCE if key in ("alpha_mean", "eps_th") else None,
            revision=DLR.sha256,
            input_basis=("derived" if key == "eps_th" else "published_fit",),
        )
        data.append(
            bind(
                s,
                c.id,
                DLR.rights,
                rights_url=DLR.rights_url,
                citation=DLR.citation,
                source_sha256=DLR.sha256,
                source_hash_basis="Original document",
            )
        )
    return c, tuple(data)


def validate_plate(s):
    from ..validation import DataIntegrityError

    if (
        s.key not in _FITS
        or s.source.identifier != DLR.code
        or s.revision != DLR.sha256
        or s.temperatures != (300.0, 1000.0)
        or s.values
        or s.room
        or s.row_ids
        or s.material_ids
        or (s.unit, s.coefficients) != _FITS[s.key][:2]
        or s.reference_K != (_REFERENCE if s.key in ("alpha_mean", "eps_th") else None)
    ):
        raise DataIntegrityError("Unrecognized plate correlation")


def entries():
    yield _plate()
    yield _panel()
    c = OSCH.condition(
        "cucrzr-probe1",
        "CuCrZr · DLR probe 1 · Oschwald",
        "CuCrZr",
        "unspecified",
        "unspecified",
        "L42 CuCrZr, manufacture and treatment unreported",
        form="probe 1",
        details="Select markers only. The red approximation, constant data sheet input and elemental copper heat capacity are excluded.",
        compatibility="One experimental symbol sequence in Fig. 3. No documented link to other plate or LPBF studies.",
    )
    yield (
        c,
        (
            OSCH.data(
                c,
                "k",
                (
                    38,
                    52,
                    76,
                    93,
                    126,
                    165,
                    186,
                    224,
                    248,
                    256,
                    261,
                    269,
                    281,
                    288,
                    298,
                    314,
                    320,
                    327,
                    338,
                    339,
                    344,
                ),
                "W/(m*K)",
                "Fig. 3, p. 3, DLR probe 1 open symbols",
                "conductivity experiment, apparatus unspecified",
                ts=(
                    5.4,
                    7.9,
                    11.9,
                    13.9,
                    20.0,
                    26.0,
                    30.0,
                    40.0,
                    50.0,
                    60.0,
                    70.0,
                    79.9,
                    119.9,
                    139.9,
                    160.1,
                    201.9,
                    219.9,
                    241.9,
                    260.0,
                    279.9,
                    290.0,
                ),
                basis="digitized",
                statistic="selected marker centres",
                specimen_id="DLR probe 1",
                allowance="Estimated reading tolerance ±1.5 K and ±4 W/(m·K) only",
                notes="Selected non-repeated coordinates of the descending plotted sequence. The marker order does not establish test chronology. The red line is a simulation approximation.",
            ),
        ),
    )
    for code, ht, axis, mark, values in (
        ("ab-h", False, "H", "open triangle", (114, 121, 133, 145, 154, 162, 173)),
        ("ab-v", False, "V", "open circle", (93, 87, 95, 106, 112, 118, 129)),
        ("ht-h", True, "H", "filled triangle", (345, 361, 359, 367, 362, 356, 354)),
        ("ht-v", True, "V", "filled circle", (336, 325, 324, 325, 318, 311, 303)),
    ):
        state = (
            "solution 1000 °C 1 h, water quench, age 580 °C 5 h, air cool"
            if ht
            else "as-built at start of test"
        )
        c = BIFFI.condition(
            "cucrzr-" + code,
            f"CuCrZr LPBF · {'solution + aged' if ht else 'as-built'} · Biffi {axis}",
            "CuCrZr",
            "LPBF",
            "solution_aged" if ht else "as_built",
            state,
            composition="nominal powder Cr 0.5–1.2, Zr 0.03–0.3 wt%",
            form="12.7 mm disc, approximately 2.5 mm thick",
            surface="graphite coated",
            orientation=f"{axis} as plotted in Fig. 7b, physical direction unresolved",
            parameters=(
                ("atmosphere", "Ar"),
                ("hatch_um", "80"),
                ("layer_um", "30"),
                ("machine", "modified Sharebot METALONE"),
                ("power_W", "440"),
                ("speed_mm_s", "500"),
            ),
            steps=(
                cycle("solution", 1000, 1, "water quench"),
                cycle("age", 580, 5, "air"),
            )
            if ht
            else (),
            details="Fig. 7a defines heat flux. The abstract's direction claim conflicts with Fig. 7b. Do not map H/V to a tensor component. Possible precipitation or stress relaxation during heating.",
            compatibility="One marker type in Figure 7b only. No borrowing from the ambient tensile coupons. As-built values are restricted to points because the authors discuss microstructural change during testing.",
        )
        yield (
            c,
            (
                BIFFI.data(
                    c,
                    "k",
                    values,
                    "W/(m*K)",
                    f"Fig. 7b, p. 151, {mark}",
                    "laser flash diffusivity × comparative specific heat × density",
                    basis="digitized",
                    ts=(25, 50, 100, 150, 200, 250, 300),
                    tu="degC",
                    linear=ht,
                    statistic="approximate marker centres",
                    allowance="Estimated reading tolerance ±3 W/(m·K)",
                    notes=c.details
                    + " Authors assume 7% measurement uncertainty. No confidence level specified.",
                ),
            ),
        )


def wire_supplement(c, items):
    """Complete the two existing Niu wire groups without creating parallel IDs.

    The original observation pack remains byte-for-byte reproducible. The 77 K
    mechanical rows retain their IDs. New points link to the same document.
    """
    from dataclasses import replace

    from ..validation import DataIntegrityError

    if c.id not in ("obs:lt-cucrzr-cczl", "obs:lt-cucrzr-cczs"):
        return c, items
    original = "9dfcfdbbe5b3256a6da13c3e951ffb5233cc209ff7b66c626e866b52a6f21d97"
    if (
        c.sources != ("lt-niu",)
        or {d.key for d in items} != {"E", "sigma_y", "sigma_uts"}
        or any(d.temperatures != (77,) or d.source_sha256 != original for d in items)
    ):
        raise DataIntegrityError("Recheck the Niu wire supplement against Table I")
    first = items[0]
    pub = Publication(
        "lt-niu",
        first.citation,
        first.source.url,
        original,
        first.rights,
        first.rights_url,
        first.doi,
    )
    large = c.id.endswith("cczl")
    section = "6.7 × 11 mm" if large else "0.8 × 1.2 mm"
    c = replace(
        c,
        compatibility="Niu Tables I–II identify the same wire section and batch at 77 and 295 K. Distinct wire sizes, drawing histories and heat treatments are separate. No interpolation.",
        composition="Cu, 0.54 wt% Cr and 0.046 wt% Zr",
        parameters=tuple(
            sorted(
                {
                    **dict(c.parameters),
                    "true_drawing_strain": "1.10" if large else "3.97",
                }.items()
            )
        ),
        details=c.details
        + " Displacement-controlled tension at 0.5 mm/min, unload/reload at 1.5% strain. Grip spacing about 50 mm for elongation.",
    )
    mechanical_295 = (
        {"E": (123, 0), "sigma_y": (612, 2), "sigma_uts": (614, 0)}
        if large
        else {"E": (129, 2), "sigma_y": (577, 16), "sigma_uts": (614, 17)}
    )
    out = []
    spread = "reported ± error, type unspecified"
    loc = f"Table I, p. 2, CuCrZr, {section}"
    for d in items:
        source = replace(d.source, locator=loc)
        out.append(replace(d, source=source))
        value, error = mechanical_295[d.key]
        result = pub.data(
            c,
            d.key,
            value,
            d.unit,
            loc + ", 295 K",
            source.test_method,
            ts=(295,),
            uncertainties=(error,),
            uncertainty_kind=spread,
            statistic="reported group result",
            yield_definition="yield offset unspecified" if d.key == "sigma_y" else "",
        )
        out.append(replace(result, source=source))
    out.append(
        pub.data(
            c,
            "elongation",
            (19.8, 9) if large else (23.7, 10.6),
            "%",
            loc,
            "grip-to-grip elongation at failure",
            ts=(77, 295),
            uncertainties=(0.6, 0.3) if large else (0.5, 1.4),
            uncertainty_kind=spread,
            statistic="reported group result",
        )
    )
    values = (322.8, 84.2) if large else (306.0, 85.6)
    errors = (4.8, 0.9) if large else (0.7, 0.2)
    out.append(
        pub.data(
            c,
            "electrical_conductivity",
            tuple(v * 0.58 for v in values),
            "MS/m",
            f"Table II, p. 2, CuCrZr, {section}",
            "four-point electrical measurement",
            ts=(77, 295),
            statistic="reported group result",
            original_values=values,
            original_unit="% IACS",
            uncertainties=tuple(v * 0.58 for v in errors),
            uncertainty_kind=spread,
            notes="100% IACS = 58 MS/m. The method section quotes ±1% IACS separately. Use the table's own ± terms. No inference of thermal conductivity.",
        )
    )
    return c, tuple(out)


# Tables 4.1 and 4.2 are the inputs of one published simulation. These are
# different objects from the unrounded thermal fits. Keep the 600 K and
# 800 K thermal knots. Section 4.2.3 omits them from the structural model.
_THERMAL_T = (300, 500, 600, 700, 800, 900, 1000)
_TMF_ALPHA = (16.8157, 17.1470, 17.3974, 17.6871, 18.0034, 18.3334, 18.6643)
_MECHANICAL_T = (300, 500, 700, 900, 1000)


def _panel():
    from dataclasses import replace

    c = DLR.condition(
        "cucrzr-tmf",
        "CuCrZr · DLR panel model · Thiede",
        "CuCrZr",
        "rolled",
        "cold_worked",
        "Elbrodur N, cold-worked plate, published TMF model inputs",
        manufacturer="KME",
        form="plate",
        work_history="rolled and cold worked",
        composition="Table 2.1, wt% Cu 99.425, Cr 0.500, Zr 0.054, Ag 0.005, Fe 0.003, Al 0.001, Sn 0.0008, other ≤0.012",
        kind="model",
        details="Tables 4.1–4.2 within the tested range. Rounded simulation inputs. E1 fitted to cyclic data, Poisson ratio assumed. Experimental static elasticity remains unknown.",
        compatibility="One DLR plate campaign and parameter set (pp. 47, 54–64, 89, 98). The report identifies the same material batch. The model ignores possible through-thickness anisotropy. No inference of yield proof stress, ageing resistance or damage life.",
        assumptions=(
            "Quasi-static elastic model within a cyclic viscoplastic calibration.",
            "Piecewise-linear inputs between retained knots. No extrapolated endpoints.",
            "Thermal property fits include directional averaging.",
        ),
    )
    data = []
    loc = "p. 54, Table 4.1"
    tm = "rounded input from the thermal fit"
    for key, unit, values, ref in (
        (
            "k",
            "W/(m*K)",
            (300.96, 301.34, 299.71, 295.16, 286.44, 272.26, 251.37),
            None,
        ),
        (
            "cp",
            "J/(kg*K)",
            (424.30, 418.80, 416.04, 413.29, 410.54, 407.78, 405.03),
            None,
        ),
        (
            "rho",
            "kg/m^3",
            (8811.86, 8721.30, 8674.25, 8626.02, 8576.60, 8526.01, 8474.24),
            None,
        ),
        ("alpha_mean", "micrometer/(m*K)", _TMF_ALPHA, _REFERENCE),
    ):
        note = "Rounded numerical inputs, pp. 47–54. Extrapolated temperatures outside 300–1000 K omitted."
        if key == "cp":
            note += " Cooling regression R² = 0.14. No cryogenic calorimetry."
        d = DLR.data(
            c,
            key,
            values,
            unit,
            loc,
            tm,
            ts=_THERMAL_T,
            basis="model",
            linear=True,
            reference_K=ref,
            notes=note,
        )
        data.append(replace(d, origin="model"))
    strain = DLR.data(
        c,
        "eps_th",
        tuple(
            a * (t - _REFERENCE) for t, a in zip(_THERMAL_T, _TMF_ALPHA, strict=True)
        ),
        "micrometer/m",
        loc + " and Eq. 4.1",
        tm,
        ts=_THERMAL_T,
        basis="derived",
        linear=True,
        original_unit="micrometer/(m*K)",
        original_values=_TMF_ALPHA,
        reference_K=_REFERENCE,
        notes="Use the interpolated mean times the span from 293.15 K. No independent strain measurement.",
    )
    data.append(
        replace(
            strain,
            origin="model",
            source=replace(strain.source, test_method="secant_to_strain"),
        )
    )
    for key, unit, values, definition in (
        (
            "E",
            "GPa",
            (115, 105, 105, 87.5, 65),
            "E1 is the elastic model parameter from LCF calibration. No static coupon modulus is claimed.",
        ),
        (
            "nu",
            "1",
            (0.3,) * len(_MECHANICAL_T),
            "Fixed at 0.3 by the author. No measurement.",
        ),
        (
            "sigma_y_model",
            "MPa",
            (226, 198, 130, 42, 22),
            "Initial threshold in the viscoplastic model, before ageing, hardening and back stress. No proof stress definition.",
        ),
    ):
        origin = "constant_model" if key == "nu" else "model"
        d = DLR.data(
            c,
            key,
            values,
            unit,
            "pp. 63–64, §4.2.3 and Table 4.2",
            "numerical input, DLR structural model",
            ts=_MECHANICAL_T,
            linear=True,
            basis=origin,
            notes=definition
            + " The panel calculation omits 600 and 800 K structural knots. Extrapolated rows at 160 and 1300 K excluded.",
        )
        data.append(replace(d, origin=origin))
    return c, tuple(data)
