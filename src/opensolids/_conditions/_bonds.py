"""CERN reference blanks, recovery sequence and HIP diffusion-bonded coupons."""

from dataclasses import replace

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

_CERN = Publication(
    "pianese21",
    "S. Pianese et al. (2021). Hot isostatic pressing assisted diffusion bonding for application to the Super Proton Synchrotron internal beam dump at CERN. Phys. Rev. Accel. Beams 24, 043001.",
    "https://journals.aps.org/prab/abstract/10.1103/PhysRevAccelBeams.24.043001",
    "b2e33b3968f90f5aa8f56c971d5b32675131418c9919d0fb93cee939007560a4",
    CC_BY,
    CC_URL,
    "10.1103/PhysRevAccelBeams.24.043001",
)

_CU = "CuCr1Zr CW106C, C18150. Product wt% Cr 0.8 Fe <0.01 Si <0.01 Zr 0.09 Cu balance (Table I)"
_SS = "EN 1.4435. Product wt% C 0.024 Si 0.42 Mn 1.54 P 0.029 S 0.008 N 0.045 Cr 17.59 Mo 2.56 Ni 13.08 (Table II)"
_MILL = "Zollern GmbH (CuCr1Zr blanks)"
_PH = (
    cycle("solution anneal", hours=0.5, cooling="water quench", details="950–1000 °C"),
    cycle(
        "age",
        hours=2,
        cooling="slow air cooling",
        details="480–500 °C, prototype near the upper limit",
    ),
)
_BOND = (
    *_PH,
    cycle("HIP", 950, 3, "natural, about 5 °C/min", "105 MPa, ASEA QIH307"),
    *_PH,
)
_TEST = "DIN EN ISO 6892-1:2017 tension, non-proportional IFAM specimen, 2 × 1.5 mm cross section, 4.6 mm gauge"
_ALLOWANCE = "Chart reading tolerance approximately ±2 K and ±1 W/(m·K). The prose gives ranges by group, without per-point uncertainties."


def _conductivity(c, values, trace, notes, *, joint=False):
    return _CERN.data(
        c,
        "joint_k" if joint else "k",
        values,
        "W/(m*K)",
        f"Fig. 11, p. 043001-6, {trace}",
        "NETZSCH nanoflash LFA447",
        ts=(25, 50, 100, 150, 200, 250, 300),
        tu="degC",
        basis="digitized",
        statistic="marker centres",
        allowance=_ALLOWANCE,
        linear=not joint,
        notes=notes,
    )


def _strength(c, v, s, tag, notes, *, joint=False):
    return _CERN.data(
        c,
        "joint_uts" if joint else "sigma_uts",
        v,
        "MPa",
        f"Table V, p. 043001-7, {tag}",
        _TEST,
        statistic="reported mean",
        uncertainties=(s,),
        uncertainty_kind="sample standard deviation s",
        notes=notes,
    )


def _reference():
    # The paper assigns the precipitation treatment to the bulk reference.
    # It does not identify the HIP history of every reference bar.
    c = _CERN.condition(
        "cucrzr-ph",
        "CuCr1Zr · precipitation hardened reference · CERN",
        "CuCrZr",
        "forged",
        "precipitation_hardened",
        "solution annealed, quenched and aged",
        composition=_CU,
        manufacturer=_MILL,
        form="bulk reference",
        work_history="multidirectional forging to EN 12420",
        steps=_PH,
        details="pp. 043001-2–3. Reference coupons share the authors’ precipitation-hardened CuCr1Zr designation. Individual heat numbers and precise furnace setpoints not reported.",
        compatibility="Figs. 11 and 16 and Table V explicitly designate bulk precipitation-hardened reference material. HIP history unconfirmed for these tests. Separate from measurements on the rear of the HIP assembly and joint-bearing specimens.",
    )
    data = [
        _conductivity(
            c,
            (367, 362, 366, 366, 360, 361, 351),
            "orange",
            "CuCr1Zr bulk curve only. Linear estimates between the seven markers. The prose summarizes several distinct series together.",
        ),
        _strength(
            c,
            352,
            3,
            "Bulk CuCr1Zr",
            "Room temperature unspecified. Table V statistics remain independent of the 20 °C chart marker.",
        ),
    ]
    for k, trace, v in (
        ("sigma_y", "blue", (230, 220, 206, 188, 172)),
        ("sigma_uts", "orange", (352, 324, 291, 257, 219)),
    ):
        data.append(
            _CERN.data(
                c,
                k,
                v,
                "MPa",
                f"Fig. 16, p. 043001-7, {trace}",
                "tensile test",
                ts=(20, 100, 200, 300, 400),
                tu="degC",
                basis="digitized",
                statistic="marker centres",
                allowance="Chart reading tolerance approximately ±2 K and ±2 MPa",
                notes="The 300 °C demarcation is specific to this application. The chart reports tests through 400 °C.",
                yield_definition="yield strength, offset unspecified"
                if k == "sigma_y"
                else "",
            )
        )
    yield c, tuple(data)


def _recovery():
    for suffix, tag, state, n, conductivity, hb in (
        ("hip", "hip", "HIP", 3, 41.7, 45),
        ("hip-sa", "hip_solution", "HIP + solution anneal and quench", 4, 25, 60),
        (
            "hip-saa",
            "hip_solution_aged",
            "HIP + solution anneal, quench and age",
            5,
            51,
            108,
        ),
    ):
        c = _CERN.condition(
            f"cucrzr-{suffix}",
            f"CuCr1Zr · {state} · CERN prototype",
            "CuCrZr",
            "forged",
            tag,
            state,
            steps=_BOND[:n],
            composition=_CU,
            manufacturer=_MILL,
            form="rear side of cooling plate",
            work_history="multidirectional forging to EN 12420",
            parameters=(("HIP_MPa", "105"),),
            compatibility="Table III is a sequence of local measurements after successive process steps. Test temperatures for electrical conductivity and hardness are unspecified.",
        )
        where = f"Table III, p. 043001-3, {state}"
        yield (
            c,
            (
                _CERN.data(
                    c,
                    "electrical_conductivity",
                    conductivity,
                    "MS/m",
                    where,
                    "bulk electrical conductivity",
                    unlocated="test temperature unspecified",
                ),
                _CERN.data(
                    c,
                    "brinell_hardness",
                    hb,
                    "1",
                    where,
                    "Brinell, load and ball diameter unspecified",
                    original_unit="HB",
                    original_values=(hb,),
                    unlocated="test temperature unspecified",
                ),
            ),
        )


def _coupons():
    for steel, values, uts, locator in (
        (False, (356, 355, 360, 360, 354, 351, 348), 347, "upper panel, dark blue"),
        (True, (38, 40, 40, 42, 43, 44, 45), 359, "lower panel, green"),
    ):
        suffix = "316l" if steel else "cucrzr"
        second = "SS316L" if steel else "CuCrZr"
        faces = f"CuCrZr / {second}"
        prep = (
            "SS316L tube cold bent and annealed at 950 °C for at least 2 h, natural cooling. "
            if steel
            else ""
        )
        c = _CERN.condition(
            f"bond-{suffix}",
            f"{faces} · HIP diffusion bond · CERN",
            faces,
            "diffusion bonded",
            "hip_solution_aged",
            "HIP and post-bond solution anneal, water quench and age",
            kind="bonded_pair",
            steps=_BOND,
            composition=_CU + (" / " + _SS if steel else ""),
            manufacturer=_MILL,
            form="joined coupon from cooling plate prototype",
            parameters=(
                ("first", "CuCr1Zr forged PH blank"),
                (
                    "second",
                    "SS316L annealed tube, ID 15 mm, OD 18 mm"
                    if steel
                    else "CuCr1Zr forged PH blank",
                ),
                ("HIP_MPa", "105"),
            ),
            surface="alkaline degreasing, ultrasonic agitation, demineralized water rinse and drying",
            details=prep
            + "Steps follow the copper side. Both parts see the HIP and recovery cycle. Applied pressure is for processing. No roughness or in-service pressure inferred.",
            compatibility="Only coupons containing this exact interface. Effective conductivity includes the constituent materials and depends on coupon geometry. No intrinsic contact resistance or interface failure stress can be extracted.",
        )
        c = replace(c, family="Interface")
        breakage = " Dissimilar specimens fractured in the copper." if steel else ""
        yield (
            c,
            (
                _conductivity(
                    c,
                    values,
                    locator,
                    "Effective joint-bearing specimen conductivity. The steel-only line in the lower panel conflicts with the text and is excluded. Test geometry insufficient to recover contact conductance.",
                    joint=True,
                ),
                _strength(
                    c,
                    uts,
                    2,
                    faces,
                    f"Room-temperature coupon mean. Final Table V is used. The accompanying prose reports {uts + 1} MPa, 1 MPa higher. Non-proportional geometry."
                    + breakage,
                    joint=True,
                ),
            ),
        )


def entries():
    yield from _reference()
    yield from _recovery()
    yield from _coupons()
    yield from _lens()


_ONUIKE = Publication(
    "onuike19",
    "B. Onuike and A. Bandyopadhyay (2019). Bond strength measurement for additively manufactured Inconel 718–GRCop84 copper alloy bimetallic joints. Additive Manufacturing. Author manuscript NIHMS1527537, PMC6675028.1.",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC6675028/",
    "a2dc6e952cf47d83e6540138911b5e43b56e5e2b3379f6efcf08a6b4adfb475f",
    "Factual test results with attribution. NIH author manuscript for text mining, no redistribution license assumed for the article, tables or images.",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC6675028/",
    "10.1016/j.addma.2019.04.003",
)
_SHEAR = "Instron 600DXS single-shear device, 13.35 kN load cell, 0.3 mm/min, friction correction"


def _lens():
    # The joint and the controls were shear tested at one diameter and compressed at another.
    # Table 1 supplies deposition settings for the build, not the stand-alone controls.
    for tag, suffix, values in (
        ("Inconel 718", "718", (653, 11, 712, 38, 41, 4)),
        ("GRCop-84", "84", (110, 5, 162, 11, 11, 0.3)),
        ("Bimetallic joint (A)", "as", (220, 18, 232, 3, 17, 0.6)),
        ("Bimetallic joint (T)", "cycled", (231, 27, 337, 15, 23, 1)),
    ):
        joint = suffix in ("as", "cycled")
        cycled = suffix == "cycled"
        tag_state = (
            "thermally cycled"
            if cycled
            else "as printed"
            if joint
            else "LENS control, treatment unspecified"
        )
        alloy = (
            "IN718 / GRCop-84" if joint else "IN718" if suffix == "718" else "GRCop-84"
        )
        steps = (
            (
                cycle(
                    "thermal cycling",
                    500,
                    10,
                    "10 °C/min to 200 °C",
                    "10 cycles, 10 h hold per cycle, heating rate 10 °C/min",
                ),
            )
            if cycled
            else ()
        )
        settings = (("method", "LENS"),)
        if joint:
            settings += (
                ("first", "IN718"),
                ("second", "GRCop-84"),
                ("power_W", "450"),
                ("first_scan_m_min", "0.5"),
                ("second_scan_m_min", "0.4"),
                ("hatch_um", "530"),
                ("first_layer_um", "250"),
                ("second_layer_um", "100"),
                ("powder_g_min", "≈12"),
            )
            if cycled:
                settings += (("cycles", "10"), ("hold_s_per_cycle", "36000"))
        c = _ONUIKE.condition(
            "lens-" + suffix,
            f"{alloy} · LENS · {tag_state}",
            alloy,
            "LP-DED",
            "thermally_cycled" if cycled else "as_built" if joint else "unspecified",
            tag_state,
            steps=steps,
            parameters=settings,
            form="8 mm long cylinders. 3 mm diameter in shear and 4 mm in compression.",
            prior_exposure="10 cycles to 500 °C with 10 h hold" if cycled else "",
            details=(
                "Table 1. GRCop-84 deposited over IN718. Nominal 14 mm build diameter, 7 mm initial IN718 and about 12 mm final height. Waterjet cut and machined."
                if joint
                else "Results, Figs. 4–5 and 8–10. Single-material control. No transfer of process settings or thermal cycling from the joint."
            ),
            compatibility=(
                "Only the specified deposited pair and history. The shear zone can include adjacent material. Compression represents the complete coupon."
                if joint
                else "Standalone LENS specimens of this alloy only. Treatment of the single-material controls is not established."
            ),
        )
        if joint:
            c = replace(c, family="Interface", kind="bonded_pair")
        ds = []
        for j, (k, u) in enumerate(
            (
                ("joint_shear" if joint else "shear_strength", "MPa"),
                ("joint_compressive_yield" if joint else "compressive_yield", "MPa"),
                ("joint_E_compression" if joint else "E_compression", "GPa"),
            )
        ):
            v, error = values[2 * j : 2 * j + 2]
            ds.append(
                _ONUIKE.data(
                    c,
                    k,
                    v,
                    u,
                    "Table 2, " + tag,
                    _SHEAR + ", 3.1 mm hole"
                    if not j
                    else "Shimadzu AG-15 compression, 0.33 mm/min",
                    n=3,
                    statistic="reported group result",
                    uncertainties=(error,),
                    uncertainty_kind="reported ±, interpretation unspecified",
                    yield_definition="0.2% compressive yield" if j == 1 else "",
                    notes="Apparent compression modulus. Deformation measurement and machine compliance correction unspecified. Do not use as static tensile E."
                    if j == 2
                    else c.compatibility,
                )
            )
        yield c, tuple(ds)
    for suffix, alloy, temper, v in (
        ("316l", "SS316L", "", 682),
        ("360", "Brass 360", "", 294),
        ("6061", "Al6061", "T6", 226),
    ):
        c = _ONUIKE.condition(
            "rod-" + suffix,
            f"{alloy}{'-' + temper if temper else ''} · shear calibration rod",
            alloy,
            "unspecified",
            temper or "unspecified",
            "calibration rod" + (" " + temper if temper else ""),
            temper=temper,
            form="standardization rod",
            kind="calibration",
            compatibility="Preliminary fixture check only. Route and working history unspecified. Separate from LENS controls and from handbook comparisons in the source.",
        )
        yield (
            c,
            (
                _ONUIKE.data(
                    c,
                    "shear_strength",
                    v,
                    "MPa",
                    "Results, opening paragraph and Fig. 2a",
                    _SHEAR,
                    notes=c.compatibility,
                    basis="calibration",
                ),
            ),
        )
