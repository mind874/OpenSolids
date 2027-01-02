"""AlSi10Mg studies separated by processing cycle, orientation and test protocol."""

from dataclasses import replace

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

PAPER = Publication(
    "van-cauwenbergh21",
    "Van Cauwenbergh et al. (2021). Unravelling the multi-scale structure–property relationship of laser powder bed fusion processed and heat-treated AlSi10Mg. Scientific Reports 11, 6423.",
    "https://www.nature.com/articles/s41598-021-85047-2",
    "5a7c14f5bdc7e01837bac3c46395e6765c5ad12d7c1267333c463ccbf2aa14b5",
    CC_BY,
    CC_URL,
    "10.1038/s41598-021-85047-2",
)
APPENDIX = replace(
    PAPER,
    citation=PAPER.citation + " Supplementary Information, Table A1.",
    url="https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-021-85047-2/MediaObjects/41598_2021_85047_MOESM1_ESM.docx",
    sha256="e4dd26d8bb682b1b3ccc7774d81394b6b3025618c201bc0e41ecf6f23c6bcfb7",
)

# Table 1. Baseplate preheating is a build parameter, not a furnace aging step.
_CYCLES = {
    "AB": ("as_built", "as-built", ()),
    "DA": (
        "direct_aged",
        "direct aged 170 °C, 6 h",
        (cycle("age", 170, 6, "furnace"),),
    ),
    "SR": (
        "stress_relieved",
        "stress relieved 270 °C, 2 h",
        (cycle("stress relief", 270, 2, "furnace"),),
    ),
    "PH": ("preheated", "baseplate preheated to 200 °C", ()),
    "AC": (
        "T6",
        "cast T6, 540 °C, 8 h + 160 °C, 6 h",
        (cycle("solution", 540, 8, "water quench"), cycle("age", 160, 6, "furnace")),
    ),
}
_HOLD = "E_dynamic withheld. The main text, p. 3 gives 70.2 GPa while supplementary Table A1 gives 70.3 GPa for DA."
_TENSILE = "ASTM E8/E8M, Instron 5985, nominal 0.015/min to yield then 0.4/min. Five tests per plotted group. Temperature not located. Caption describes 2σ error bars, which have not been transcribed."


def _condition(code, orientation=""):
    cast = code == "AC"
    route = "cast" if cast else "LPBF"
    treatment, state, steps = _CYCLES[code]
    params = (
        {}
        if cast
        else {
            "machine": "3D Systems DMP Flex 350",
            "layer_um": "60",
            "energy_density_J_mm3": "38.7",
            "parameter_set": "LaserForm AlSi10Mg(A)_Sv8",
        }
    )
    if code == "PH":
        params["baseplate_K"] = "473.15"
    tensile = bool(orientation)
    suffix = code.lower() + ("-" + orientation.lower() if tensile else "")
    label = orientation + " tensile" if tensile else "room-temperature reports"
    hold = not tensile and code == "DA"
    notes = (
        "As-built optical pixel density over ten locations, not a mass density. "
        if code == "AB"
        else ""
    )
    return PAPER.condition(
        suffix,
        f"AlSi10Mg {route} · {state} · {label} · Van Cauwenbergh",
        "AlSi10Mg",
        route,
        treatment,
        state,
        reported_designation="AlSi10Mg"
        if cast
        else "LaserForm AlSi10Mg0.3 (A), 10–63 µm powder",
        manufacturer="" if cast else "3D Systems (feedstock)",
        temper="T6" if cast else "",
        steps=steps,
        parameters=tuple(sorted(params.items())),
        form=(
            "round tensile coupon, ASTM E8M specimen 4"
            if not cast
            else "cast tensile coupon"
        )
        if tensile
        else "bulk coupons",
        orientation=orientation,
        build_direction=orientation if not cast else "",
        surface="post-machined" if tensile and not cast else "",
        relative_density=0.998 if code == "AB" and not tensile else None,
        details=notes
        + (
            _TENSILE
            if tensile
            else "Electrical transport and resonant moduli reported at room temperature only."
        )
        + (" " + _HOLD if hold else ""),
        evidence_properties=("E_dynamic",) if hold else (),
        held=int(hold),
        compatibility=(
            "One oriented Figure 1 group. Never joined to a second orientation or the thermal data."
            if tensile
            else "Same Table 1 processing group and feedstock. Four-point electrical tests and Reuss mean ultrasound results are different experiments. No assignment to oriented bars or a Kelvin temperature."
        ),
    )


def entries():
    yield from _sand()
    yield from _strip()
    yield from _hip()
    yield from _stress_relief()
    # Main paper, Table 2, p. 5. RUS means in supplementary Table A1.
    for code, conductivity, dk, electrical, de, E, G, nu in (
        ("AB", 124, 2, 17.4, 0.3, 67.7, 25.3, 0.337),
        ("DA", 153, 5, 21.4, 0.7, None, 26.3, 0.339),
        ("SR", 168, 4, 23.5, 0.6, 71.1, 26.5, 0.340),
        ("PH", 183, 3, 25.6, 0.4, None, None, None),
    ):
        c = _condition(code)
        kind = "reported ±, statistical meaning unspecified in Table 2"
        location = f"Table 2, p. 5, {code}"
        rows = [
            PAPER.data(
                c,
                "k",
                conductivity,
                "W/(m*K)",
                location,
                "Wiedemann–Franz conversion",
                basis="derived",
                uncertainties=(dk,),
                uncertainty_kind=kind,
                notes="Authors calculated k from electrical conductivity at an unlocated room temperature.",
            ),
            PAPER.data(
                c,
                "electrical_conductivity",
                electrical,
                "MS/m",
                location,
                "four-point contact resistivity",
                uncertainties=(de,),
                uncertainty_kind=kind,
                original_unit="10^6 S/m",
                original_values=(electrical,),
            ),
        ]
        for key, value, unit in (
            ("E_dynamic", E, "GPa"),
            ("G_dynamic", G, "GPa"),
            ("nu_dynamic", nu, "1"),
        ):
            if value is not None:
                rows.append(
                    APPENDIX.data(
                        c,
                        key,
                        value,
                        unit,
                        f"Supplement, Table A1, {code}",
                        "resonant ultrasound spectroscopy, 0.2–2.5 MHz",
                        basis="derived",
                        statistic="Reuss mean",
                        notes="Room-temperature resonance result. Static elasticity not inferred.",
                    )
                )
        yield c, tuple(rows)
    # Figure 1. The left axis has a higher zero-to-maximum margin than the
    # frame. Calibrate from the labelled ticks, not the edge of the box.
    for code, orientation, ys, uts, elong in (
        ("AB", "XY", 250, 435, 9.4),
        ("AB", "Z", 230, 410, 5.6),
        ("DA", "XY", 295, 440, 6.4),
        ("DA", "Z", 275, 430, 4.5),
        ("SR", "XY", 210, 325, 13.8),
        ("SR", "Z", 215, 335, 9.7),
        ("PH", "Z", 160, 310, 6.6),
        ("AC", "unknown", 180, 225, 1.2),
    ):
        c = _condition(code, orientation)
        yield (
            c,
            tuple(
                PAPER.data(
                    c,
                    key,
                    value,
                    unit,
                    "Fig. 1, p. 4, "
                    + ("AC T6" if code == "AC" else f"{code} {orientation}"),
                    "uniaxial tensile",
                    unlocated="unknown",
                    statistic="approximate bar mean",
                    n=5,
                    basis="digitized",
                    allowance="Estimated chart reading only, ±"
                    + ("0.2 percentage point" if key == "elongation" else "4 MPa"),
                    yield_definition="unspecified" if key == "sigma_y" else "",
                    notes=_TENSILE,
                )
                for key, value, unit in (
                    ("sigma_y", ys, "MPa"),
                    ("sigma_uts", uts, "MPa"),
                    ("elongation", elong, "%"),
                )
            ),
        )


NAEEM = Publication(
    "naeem25",
    "M. Naeem et al. (2025). Enhanced strength and ductility in an additively manufactured Al10SiMg alloy at cryogenic temperatures. Communications Materials 6, 65.",
    "https://www.nature.com/articles/s43246-025-00793-4",
    "fd4821ca9210eb52c9f1a0e422411b850ee45a0b543fed1df047230995ff7880",
    CC_BY,
    CC_URL,
    "10.1038/s43246-025-00793-4",
)
_SUPPLEMENT_SHA = "670e5311b1d70fd76353eca996105f3bd482ef2d367c083d8c6ff27fdc88bc76"
_REVIEW_SHA = "d206b8d097b6a164ac1b619f0cb4165c5fbfc0b996ef3ecdafc222448ce2d7d7"
RUZICKOVA = Publication(
    "ruzickova22",
    "L. Růžičková, J. Sobotová, L. Beránek, L. Pelikán & J. Šimota (2022). Influence of Stress Relief Annealing Parameters on Mechanical Properties and Decomposition of Eutectic Si Network of L-PBF Additive Manufactured Alloy AlSi10Mg. Metals 12, 1497.",
    "https://www.mdpi.com/2075-4701/12/9/1497",
    "c5c332b668bce43c8992473d1200646f898dd8f2684db20de63e8e534f8130cb",
    CC_BY,
    CC_URL,
    "10.3390/met12091497",
)


def _hip():
    # Table 1 is conventional tensile screening. Table 2 is a different
    # loading protocol, even though the latter uses the same parameter set 3.
    for trial, power, speed, results in (
        (1, 400, 600, ((80, 177, 20.3, 73),)),
        (2, 200, 800, ((63, 164, 19.6, 77),)),
        (3, 275, 1100, ((101, 179, 19, 77),)),
        (4, 85, 1400, ((24, 29, 1.4, 30),)),
        (3, 275, 1100, ((124, 395, 25.4, 89, 25), (80, 160, 19, 77, 15))),
    ):
        situ = len(results) == 2
        name = "in situ" if situ else "ex situ"
        method = (
            "J-PARC TAKUMI in-situ tension with neutron diffraction and digital image correlation"
            if situ
            else "Instron 3382 static tension with extensometer"
        )
        c = NAEEM.condition(
            "hip-" + ("insitu" if situ else str(trial)),
            f"AlSi10Mg LPBF · HIP · {power} W · {name} · Naeem",
            "AlSi10Mg",
            "LPBF",
            "hip",
            f"horizontal bars, HIP 520 °C and 100 MPa for 2 h, {name} tensile test",
            aliases=("Al10SiMg",),
            variant="Al10SiMg per publication",
            form="horizontal bar, 400 layers. Tensile gauge 25 × 4 × 3 mm",
            orientation="ND, perpendicular to build (Fig. S1)",
            build_direction="horizontal bar",
            manufacturer="Concept Laser (gas-atomized powder)",
            composition="Table S2 powder wt% Si 10.3 Mg 0.38 Fe 0.13 O 0.114 Mn, Ni, Pb, Sn, Ti and Zn each <0.03 Al balance",
            parameters=(
                ("atmosphere", "Ar, O₂ <0.4%"),
                ("hatch_um", "112"),
                ("hip_pressure_MPa", "100"),
                ("layer_um", "25"),
                ("machine", "Concept Laser M2"),
                ("power_W", str(power)),
                ("scan", "continuous"),
                ("speed_mm_s", str(speed)),
                ("spot_um", "140"),
                ("parameter_set", str(trial)),
            ),
            steps=(cycle("HIP", 520, 2, "30 °C/min", "100 MPa Ar, Quintus QIH-21"),),
            details=(
                "Ten elastic load steps with 300 s holds, then 0.04 mm/min. 15 K specimens held for about 2 h before loading. The 0.2% offset applies explicitly to phase stresses only."
                if situ
                else "Electric discharge machining. Strain rate 0.001/s. Room label only. Do not transfer the 293 K setpoint of the in-situ study."
            ),
            compatibility="Tables S1–S2 and review correspondence p. 9 identify the same AlSi10Mg designation under revised spelling. Only one process set and loading protocol. No individual Al or Si phase result used for bulk strength.",
        )
        fields = (
            ("sigma_y", "MPa"),
            ("sigma_uts", "MPa"),
            ("elongation", "%"),
            ("E", "GPa"),
            ("uniform_elongation", "%"),
        )
        yield (
            c,
            tuple(
                NAEEM.data(
                    c,
                    key,
                    tuple(r[i] for r in results),
                    unit,
                    "Table 2, p. 4, set 3"
                    if situ
                    else f"Table 1, p. 2, parameter set {trial}",
                    method,
                    ts=(15, 293) if situ else (),
                    yield_definition="bulk yield, offset unspecified"
                    if key == "sigma_y"
                    else "",
                    statistic="reported alloy result",
                    notes=c.details,
                )
                for i, (key, unit) in enumerate(fields[: len(results[0])])
            ),
        )


def _stress_relief():
    for label, temp, hours, ys, dys, uts, duts, hv, dhv in (
        ("AB", None, None, 264, 10, None, None, 128, 2),
        ("T", 240, 6, 258, 8, 415, 3, 114, 1),
        ("Z", 240, 2, 259, 3, 417, 2, 115, 1),
        ("P", 300, 2, 195, 8, 296, 5, 86, 2),
        ("E", 300, 2, 231, 6, 354, 4, 102, 1),
    ):
        cooling = "water quench" if label == "E" else "furnace to 100 °C, then air"
        state = (
            f"{temp} °C for {hours} h, {cooling}"
            if temp
            else "as-built metallurgy, machined for test"
        )
        c = RUZICKOVA.condition(
            "alsi-" + label.lower(),
            f"AlSi10Mg LPBF · {label} · {state}",
            "AlSi10Mg",
            "LPBF",
            "stress_relieved" if temp else "as_built",
            state,
            steps=(cycle("stress relief", temp, hours, cooling, "1 h to temperature"),)
            if temp
            else (),
            surface="CNC machined tensile bars",
            form="Ø8 mm × 40 mm tensile gauge",
            build_direction="Z",
            manufacturer="Concept Laser (CL 31AL feedstock)",
            composition="Table 1 nominal powder wt% Si 9–11 Mg 0.20–0.45 Fe ≤0.55 Mn ≤0.45 Ti ≤0.15 Cu and Zn ≤0.10 each, other minor elements, Al balance",
            parameters=(
                ("atmosphere", "nitrogen"),
                ("machine", "Concept Laser M2"),
                ("core", "370 W, 1400 mm/s, 50 µm layers, 190 µm spot"),
                ("skin", "200 W, 800 mm/s, 25 µm layers, 190 µm spot"),
                ("support", "200 W, 1600 mm/s, 50 µm layers, 50 µm spot"),
            ),
            details="Five samples per group. 5 mm/min crosshead, Instron 5582. HV10 values use conventional kgf/mm². "
            + (
                "As-built UTS held. Table 4 gives 486 MPa but Tables 5 and 6 give 488 MPa."
                if not temp
                else ""
            ),
            evidence_properties=("sigma_uts",) if not temp else (),
            held=int(not temp),
            compatibility="One processing group from Tables 2, 3 and 6 only. Furnace cooling and water quenching are distinct. No numeric test temperature stated.",
        )
        yield (
            c,
            tuple(
                RUZICKOVA.data(
                    c,
                    k,
                    v,
                    u,
                    f"Table 6, p. 8, group {label}",
                    method,
                    uncertainties=(err,),
                    uncertainty_kind="reported ±, type unspecified",
                    statistic="reported group result",
                    yield_definition="yield strength, offset unspecified"
                    if k == "sigma_y"
                    else "",
                    unlocated="test temperature unspecified",
                    original_unit="HV10" if k == "vickers_hardness" else "",
                    original_values=(v,) if k == "vickers_hardness" else (),
                    n=5 if k != "vickers_hardness" else None,
                )
                for k, v, err, u, method in (
                    ("sigma_y", ys, dys, "MPa", "ISO 6892-1 tension"),
                    ("sigma_uts", uts, duts, "MPa", "ISO 6892-1 tension"),
                    ("vickers_hardness", hv, dhv, "kgf/mm^2", "Vickers HV10"),
                )
                if v is not None
            ),
        )


SAND = Publication(
    "neuser22",
    "M. Neuser, O. Grydin, Y. Frolov and M. Schaper (2022). Influence of solidification rates and heat treatment on the mechanical performance and joinability of the cast aluminium alloy AlSi10Mg. Production Engineering 16, 193–202.",
    "https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf",
    "1e187e935150889678744f8787efcb63a3aafe246901471b03b36b01c297a967",
    CC_BY,
    CC_URL,
    "10.1007/s11740-022-01106-1",
)
STRIP = Publication(
    "neuser23",
    "M. Neuser, M. Schaper and O. Grydin (2023). Mechanical and Microstructure Characterisation of the Hypoeutectic Cast Aluminium Alloy AlSi10Mg Manufactured by the Twin-Roll Casting Process. J. Manuf. Mater. Process. 7, 132.",
    "https://www.mdpi.com/2504-4494/7/4/132",
    "bfe6fbe10133d398e4b2a41587fb9747c17b93fe90a9edb22f93ab919a8a96ae",
    CC_BY,
    CC_URL,
    "10.3390/jmmp7040132",
)
_TENSION = "Miniature flat tension, DIN EN ISO 6892-1"
_BRINELL = "DIN EN ISO 6506-1, HBW 2.5/62.5, 10–15 s"


def _sand():
    # Columns of Tables 3–5, in section order. The same solidification history
    # precedes both heat treatments. No interpolation along the thickness axis.
    for i, (thickness, rate, spacing, sd) in enumerate(
        (
            ("2.0", 4.42, 15.8, 1.9),
            ("2.5", 3.11, 18.4, 1.7),
            ("3.0", 2.81, 22.6, 1.7),
            ("3.5", 2.48, 26.5, 2.4),
            ("4.0", 1.89, 29.8, 1.6),
        )
    ):
        for state, hardness, dh, uts, du, elong in (
            (
                "F",
                (74, 72, 70.6, 70.4, 68.6),
                (0, 2, 2, 1, 2),
                (223, 189, 179, 163, 169),
                (33, 11, 18, 11, 14),
                (4.1, 3.9, 3.1, 2.7, 2.5),
            ),
            (
                "T6",
                (106, 102, 106.4, 108.4, 108.4),
                (1, 3, 2, 3, 2),
                (286, 286, 287, 291, 270),
                (23, 29, 42, 23, 48),
                (8.2, 6.0, 4.1, 3.3, 2.3),
            ),
        ):
            as_cast = state == "F"
            label = "as-cast (F)" if as_cast else "T6"
            c = SAND.condition(
                "alsi-sand-" + thickness.replace(".", "p") + "-" + state.lower(),
                f"AlSi10Mg · sand cast · {thickness} mm · {label}",
                "AlSi10Mg",
                "cast",
                "as_cast" if as_cast else state,
                "sand cast, " + label,
                variant="sand casting",
                temper=state,
                manufacturer="Trimet SE (feedstock)",
                form="stepped plate",
                reported_designation="EN AC-43000",
                composition="OES mean wt%, Table 2. Al 90.17, Si 9.115, Mn 0.099, Mg 0.353, Fe 0.123, Cu 0.0029, Sr 0.0001, Na 0.0002, others 0.1368.",
                parameters=(
                    ("section_mm", thickness),
                    ("solidification_rate_K_per_s", str(rate)),
                    ("superheat_C", "720"),
                ),
                steps=()
                if as_cast
                else (cycle("solution", 525, 4, "water quench"), cycle("age", 170, 6)),
                details=f"§§2.1–2.4. 40 × 80 mm plate step. Original secondary dendrite arm spacing {spacing} µm (SD {sd} µm, Table 4). Gauge width 3 mm. Hardness after 4000 grit grinding.",
                compatibility="One plate step and temper. Independent tensile and hardness tests, sample counts unspecified. Compare thicknesses only within the reported casting process. Excludes separate clinching plates.",
            )
            where = f"Table 5, p. 199, {thickness} mm, {state}"
            yield (
                c,
                tuple(
                    SAND.data(
                        c,
                        k,
                        v,
                        unit,
                        where,
                        method,
                        unlocated="unknown",
                        statistic="reported result",
                        uncertainties=(spread,) if spread is not None else None,
                        uncertainty_kind="reported ±, type unspecified"
                        if spread is not None
                        else "",
                        notes="A printed ±0 reflects reporting precision. No zero-error assumption."
                        if spread == 0
                        else "",
                        original_values=(v,) if k == "brinell_hardness" else (),
                        original_unit="HBW" if k == "brinell_hardness" else "",
                    )
                    for k, v, unit, spread, method in (
                        ("sigma_uts", uts[i], "MPa", du[i], _TENSION),
                        ("elongation", elong[i], "%", None, _TENSION),
                        ("brinell_hardness", hardness[i], "1", dh[i], _BRINELL),
                    )
                ),
            )


def _strip():
    # Fig. 6 has two vertical axes. Prefer the numerical TRC cells of Table 5
    # and never re-import its sand-casting comparison as a second experiment.
    for label, age, hb, sd, ys, uts, elong in (
        ("as-cast", None, 73.2, 3, 127, 259, 7.6),
        ("ht1", 120, 70.4, 2, 117, 244, 20.2),
        ("ht2", 170, 107.3, 2, 241, 319, 12.1),
    ):
        c = STRIP.condition(
            f"alsi-trc-{label}",
            f"AlSi10Mg · twin-roll cast · {label}",
            "AlSi10Mg",
            "cast",
            "as_cast" if age is None else "T6" if age == 170 else "solution_aged",
            "twin-roll cast, " + label,
            variant="twin-roll casting",
            temper="T6" if age == 170 else "",
            form="1.9 mm strip",
            reported_designation="EN AC-AlSi10Mg",
            composition="OES mean wt%, Table 2. Al 88.73, Si 10.18, Mg 0.386, Fe 0.122, Cu 0.0028, Na 0.0001, Sr 0.00005, others 0.5791.",
            parameters=(
                ("gap_mm", "0.9"),
                ("pour_C", "635"),
                ("roll_diameter_mm", "370"),
                ("section_mm", "1.9"),
            ),
            steps=()
            if age is None
            else (cycle("solution", 525, 4), cycle("age", age, 4.5)),
            details="§§2.2–2.4 and Table 1. Vertical caster. At least nine tensile specimens and five hardness readings per condition. Cooling after solution treatment unspecified. Hardness after 1200 grit grinding.",
            compatibility="Same twin-roll strip and treatment. Separate tests. Excludes sand cast controls and riveted joints. No numerical test temperature.",
        )
        rows = [
            STRIP.data(
                c,
                "brinell_hardness",
                hb,
                "1",
                "Table 4, p. 9, " + label,
                _BRINELL,
                uncertainties=(sd,),
                uncertainty_kind="sample standard deviation",
                statistic="mean",
                original_unit="HBW 2.5/62.5",
                original_values=(hb,),
                unlocated="unknown",
            )
        ]
        for key, val, unit in (
            ("sigma_y", ys, "MPa"),
            ("sigma_uts", uts, "MPa"),
            ("elongation", elong, "%"),
        ):
            digitized = key == "sigma_y" or label == "ht1"
            rows.append(
                STRIP.data(
                    c,
                    key,
                    val,
                    unit,
                    ("Fig. 6, p. 10, " if digitized else "Table 5, p. 11, TRC, ")
                    + label,
                    "DIN EN ISO 6892-1, crosshead 1.5 mm/min",
                    unlocated="unknown",
                    statistic="approximate bar height"
                    if digitized
                    else "reported result",
                    basis="digitized" if digitized else "measured",
                    allowance=("±0.1 percentage point" if unit == "%" else "±1 MPa")
                    if digitized
                    else "",
                    yield_definition="unspecified" if key == "sigma_y" else "",
                    notes="Figure whiskers have no defined statistical basis. The table takes precedence where available.",
                )
            )
        yield c, tuple(rows)
