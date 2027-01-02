"""Condition-resolved tensile results in original units and explicit histories."""

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

LI = Publication(
    "li24",
    "N. Li, C. Wang & C. Li (2024). Microstructures and High-Temperature Mechanical Properties of Inconel 718 Superalloy Fabricated via Laser Powder Bed Fusion. Materials 17, 3735.",
    "https://www.mdpi.com/1996-1944/17/15/3735",
    "7f6072bfbc4ffbaeeff8691e759279603df5b5310a33bf012836da2dda1f3001",
    CC_BY,
    CC_URL,
    "10.3390/ma17153735",
)
LIM = Publication(
    "lim25",
    "Y. Lim, C. Jeon, Y.-S. Lee & I. Jo (2025). Influence of Build Orientation and Heat Treatment on the Microstructure and Mechanical Properties of SUS316L Fabricated by Selective Laser Melting. Metals 15, 971.",
    "https://www.mdpi.com/2075-4701/15/9/971",
    "67caf9cf20f3387c7630593d046b7cfcec468cfd1d550586378fed0c0f45816d",
    CC_BY,
    CC_URL,
    "10.3390/met15090971",
)
SADEK = Publication(
    "sadek26",
    "A. Sadek (2026). Microstructural Evolution and Mechanical Properties of Post-Processed IN 625 Fabricated by Laser Powder Bed Fusion. High-Temp. Mater. 3, 10007.",
    "https://www.sciepublish.com/article/pii/978",
    "9fa2c37849fceddacd0ae30af27348550b494cdd086f2ea04f61143e612bbc5f",
    CC_BY,
    CC_URL,
    "10.70322/htm.2026.10007",
)


def _li():
    solution = cycle("solution", 980, 1, "air")
    # §2.2 gives both 8 h and 50 °C/h for the fall from 720 to 620 °C.
    # Neither a ramp duration nor a separate 620 °C hold can be inferred.
    states = {
        "AB": ("as_built", "as-built, substrate preheated to 200 °C", ()),
        "ST": ("solution_treated", "solution 980 °C 1 h, air cooled", (solution,)),
        "STDA": (
            "solution_double_aged",
            "solution 980 °C 1 h plus double aging, second stage timing unresolved",
            (
                solution,
                cycle("age", 720, 8, "to 620 °C, conflicting timing"),
                cycle(
                    "second aging stage",
                    620,
                    None,
                    "air",
                    "§2.2 gives 8 h and 50 °C/h for a 100 °C drop. Hold duration unresolved.",
                ),
            ),
        ),
    }
    for label, uts, ys, elong in (
        ("AB", (967, 813, 6, 8), (638, 567, 14, 13), (36.6, 42.8, 1.2, 8.3)),
        ("ST", (904, 735, 3, 13), (570, 507, 10, 21), (47.2, 45.1, 0.6, 6.4)),
        ("STDA", (1394, 1124, 4, 6), (1229, 1025, 5, 20), (18.6, 12.3, 0.3, 3.6)),
    ):
        treatment, state, steps = states[label]
        c = LI.condition(
            "in718-" + label.lower(),
            f"IN718 LPBF · Li {label} · parallel to build",
            "IN718",
            "LPBF",
            treatment,
            state,
            steps=steps,
            manufacturer="Ninbo Zhonghe (feedstock)",
            composition="powder wt% Cr 19.2 Fe 19.7 Nb 5.4 Mo 3.2 Ti 1.1 Al 0.5 C 0.05 Mn 0.2 Si 0.01 Ni balance (Table 1)",
            orientation="parallel to build",
            build_direction="Z",
            form="12 × 150 mm bar, tensile gauge Ø5 × 35 mm",
            parameters=(
                ("atmosphere", "Ar"),
                ("baseplate_K", "473.15"),
                ("hatch_um", "100"),
                ("layer_um", "40"),
                ("machine", "EOS M290"),
                ("power_W", "260"),
                ("scan", "stripes, rotation 67°"),
                ("speed_mm_s", "1000"),
            ),
            details="Wire EDM removal. At 25 °C GB/T 228.1, 1.5 mm/min. At 650 °C GB/T 228.2, 0.5 mm/min after 15 min equilibration, ±4 °C. Three samples per group (Table 2).",
            compatibility="One processing group, build-parallel specimens only. Distinct rates and exposures at the two test temperatures. No interpolation between them.",
        )
        yield (
            c,
            tuple(
                LI.data(
                    c,
                    key,
                    values[:2],
                    unit,
                    f"Tables 3 and 4, pp. 8 and 10, this work, {label}",
                    "engineering tensile",
                    ts=(25, 650),
                    tu="degC",
                    n=3,
                    statistic="group result",
                    uncertainties=values[2:],
                    uncertainty_kind="reported ±, interpretation unspecified",
                    yield_definition="engineering stress, offset unspecified"
                    if key == "sigma_y"
                    else "",
                )
                for key, values, unit in (
                    ("sigma_uts", uts, "MPa"),
                    ("sigma_y", ys, "MPa"),
                    ("elongation", elong, "%"),
                )
            ),
        )


def _lim():
    for code, treatment, label, steps, rows in (
        ("ab", "as_built", "as-built", (), ((567, 62.40), (590, 69.24), (563, 76.12))),
        (
            "sr",
            "stress_relieved",
            "600 °C 2 h, air cooled",
            (cycle("stress relief", 600, 2, "air"),),
            ((556, 58.96), (579, 58.80), (533, 62.04)),
        ),
        (
            "tp",
            "tempered",
            "860 °C 1 h then 350 °C 15 min, air cooled",
            (cycle("heat", 860, 1), cycle("hold", 350, 0.25, "air")),
            ((532, 68.24), (504, 65.88), (505, 77.52)),
        ),
    ):
        for angle, (uts, elong) in zip((0, 45, 90), rows, strict=True):
            c = LIM.condition(
                f"316l-{code}-{angle}",
                f"316L SLM · {label} · {angle}° · Lim",
                "SS316L",
                "LPBF",
                treatment,
                label,
                steps=steps,
                variant="SLM",
                orientation="transverse tensile",
                build_direction=f"{angle}° per Fig. 2c",
                form="flat specimen, 35 × 19 × 3.2 mm gauge",
                composition="Table 1 ranges, wt% C ≤0.03, Cr 16–18, Ni 10–14, Mo 2–3, Fe balance with minor elements",
                parameters=(
                    ("atmosphere", "Ar, O₂ <0.2%"),
                    ("hatch_um", "105"),
                    ("layer_um", "35"),
                    ("power_W", "180"),
                    ("speed_mm_s", "1200"),
                ),
                details="Universal tensile machine KSU-20M. Three replicate tests per condition. Table 2 yield column labelled Kqf is withheld. No stress conversion assumed.",
                held=1,
                evidence_properties=("sigma_y",),
                compatibility="One heat treatment and reported build angle in Table 2. Room temperature is unspecified.",
            )
            yield (
                c,
                tuple(
                    LIM.data(
                        c,
                        key,
                        v,
                        u,
                        f"Table 2, p. 11, {label}, BD {angle}°",
                        "transverse tensile",
                        n=3,
                        statistic="group result",
                    )
                    for key, v, u in (
                        ("sigma_uts", uts, "MPa"),
                        ("elongation", elong, "%"),
                    )
                ),
            )


def _sadek():
    for direction, ys, uts, elong in (
        (
            "XY",
            (300, 290, 280, 270, 260),
            (780, 760, 745, 740, 480),
            (58, 57, 59, 58, 43),
        ),
        (
            "XZ",
            (300, 280, 270, 255, 245),
            (785, 755, 730, 730, 470),
            (58, 56, 57, 59, 50),
        ),
    ):
        c = SADEK.condition(
            "in625-ht3-" + direction.lower(),
            f"IN625 LPBF · Sadek HT3 · {direction}",
            "IN625",
            "LPBF",
            "stress_relieved_hip",
            "HT3, stress relief at 1040 °C for 1 h then HIP at 1120 °C for 4 h, 100 MPa",
            steps=(
                cycle("stress relief", 1040, 1),
                cycle("HIP", 1120, 4, details="100 MPa"),
            ),
            form="machined tensile specimen, 150 × 150 × 15 mm wall",
            orientation="transverse (XY)"
            if direction == "XY"
            else "build direction (XZ)",
            surface="machined",
            reported_designation="IN625",
            variant="gas-atomized powder, 10–45 µm",
            parameters=(
                ("atmosphere", "Ar, oxygen 70–120 ppm"),
                ("hatch_um", "110"),
                ("layer_um", "40"),
                ("machine", "EOS M280-400"),
                ("power_W", "300"),
                ("scan", "60° rotation"),
                ("speed_mm_s", "1000"),
            ),
            details="Tables 1–2 and §§2.1–2.3, 3.4–3.6. Stress convention, rate and final cooling unresolved. Omits RT and the disputed 500/540 °C marker.",
            held=3,
            evidence_properties=("sigma_y", "sigma_uts", "elongation"),
            compatibility="One HT3 group and one direction from Fig. 5. No merging of walls, transfer to untreated material, or interpolation across the missing marker.",
        )
        yield (
            c,
            tuple(
                SADEK.data(
                    c,
                    key,
                    vs,
                    unit,
                    f"Fig. 5, p. 10, {direction} panel",
                    "elevated tensile, E21 specimen preparation",
                    ts=(200, 300, 400, 600, 700),
                    tu="degC",
                    basis="digitized",
                    statistic="approximate marker",
                    allowance="Estimated reading only, ±"
                    + ("1.5 percentage points" if key == "elongation" else "10 MPa"),
                    yield_definition="unspecified" if key == "sigma_y" else "",
                )
                for key, vs, unit in (
                    ("sigma_y", ys, "MPa"),
                    ("sigma_uts", uts, "MPa"),
                    ("elongation", elong, "%"),
                )
            ),
        )


_POUDEL = Publication(
    "poudel24",
    "A. Poudel, P. R. Gradl, S. Shao & N. Shamsaei (2024). Tensile deformation behavior of laser powder direct energy deposited Inconel 625: Cryogenic to elevated temperatures. Materials Science and Engineering A 889, 145826.",
    "https://doi.org/10.1016/j.msea.2023.145826",
    "a5b292144f1646722493baba542f7ae869b8a6bad3357f5ba042ff0db78eccc1",
    CC_BY,
    CC_URL,
    "10.1016/j.msea.2023.145826",
    hash_basis="Normalized numerical cells from Table 2, tests/fixtures/poudel24-table2.csv (UTF-8, LF). PDF bytes not pinned.",
)


def _poudel():
    c = _POUDEL.condition(
        "625-vertical",
        "IN625 · vertical LP-DED · Poudel",
        "IN625",
        "LP-DED",
        "stress_relieved_homogenized_solution_treated",
        "vertical bars, stress relief, homogenization and solution treatment",
        steps=(
            cycle("stress relief", 1065, 1.5, "air", "argon"),
            cycle("homogenize", 1165, 3, "argon quench, approx. 150 °C/min", "argon"),
            cycle("solution treat", 1175, 1, "argon quench", "argon"),
        ),
        form="Ø15 mm deposited cylindrical bars, machined tensile coupons",
        surface="machined after heat treatment",
        orientation="vertical",
        build_direction="perpendicular to build plate",
        manufacturer="AP&C (virgin plasma-atomized powder)",
        composition="Table 1 powder wt% Ni balance, Cr 21.65, Mo 9.09, Nb 3.53, Fe 1.18, Al 0.15, Ti 0.14, Si 0.06, C 0.03, Co 0.02, Mn 0.01, P 0.005, S 0.005",
        parameters=(
            ("machine", "RPM Innovations Model 222"),
            ("power_W", "1070"),
            ("speed_mm_s", "16.93"),
            ("layer_mm", "0.38"),
            ("feed_g_s", "0.27"),
            ("particle_size_um", "45–150"),
            ("strain_rate_per_s", "8.33e-5"),
        ),
        details="§2 and Fig. 1. Six specimens at each setpoint. Five minutes in liquid nitrogen at −195 °C, 30 min soak at elevated temperatures. Extensometer removed at 1.5% strain. No HIP reported.",
        compatibility="Table 2 only. One three-stage heat treatment. The wrought and LPBF comparisons are separate. No pooling of raw bars, no interpolation through strength changes.",
    )
    ts = (-195, 20, 200, 425, 650, 870, 980)
    data = (
        (
            "sigma_y",
            "MPa",
            (535.8, 321.4, 252.3, 215.3, 203.8, 214.3, 116.1),
            (3.2, 16, 15.6, 16.2, 15.1, 1.3, 18.4),
        ),
        (
            "sigma_uts",
            "MPa",
            (1150.6, 794.1, 709.3, 670.8, 586.5, 284.6, 149.4),
            (1.8, 22.7, 20.3, 23.5, 10.4, 5.9, 1.5),
        ),
        (
            "reduction_of_area",
            "%",
            (51.5, 63.3, 60.4, 56.2, 41.8, 54.7, 26.7),
            (2.3, 3.5, 2.9, 3.3, 4, 2.5, 1.3),
        ),
        (
            "elongation",
            "%",
            (70, 66.7, 63.4, 66.4, 51.2, 68.4, 34),
            (2.5, 6, 2.6, 2.1, 3.9, 11.1, 1.4),
        ),
    )
    yield (
        c,
        tuple(
            _POUDEL.data(
                c,
                k,
                values,
                unit,
                "p. 5, Table 2, §§2 and 3.2",
                "uniaxial tension, ASTM E8 at 20 °C and E21 at other setpoints as reported, 8.33e-5 /s",
                ts=ts,
                tu="degC",
                n=6,
                statistic="arithmetic mean",
                uncertainties=sd,
                uncertainty_kind="reported standard deviation across six specimens",
                yield_definition="0.2% offset" if k == "sigma_y" else "",
                notes="The 870 °C yield mean exceeds the 650 °C mean. Preserve the reported values and scatter. No continuous fit.",
            )
            for k, unit, values, sd in data
        ),
    )


_BON = Publication(
    "bon26",
    "D. Bon et al. (2026). Process–Structure–Property Mapping of Inconel 625 Processed by Laser Beam Directed Energy Deposition (DED-LB). Journal of Materials Engineering and Performance 35, 45264–45278.",
    "https://link.springer.com/article/10.1007/s11665-026-14887-8",
    "bd3f02770ef54600ff724d930c38ddb30f57f3b1c5f3b7ead5ff82bec477186e",
    CC_BY,
    CC_URL,
    "10.1007/s11665-026-14887-8",
)


def _bon():
    # Tables 4 and 6 in common block order. The parameter table's Dz is
    # the programmed increment, not the measured mean layer thickness.
    for label, speed, power, hatch, dz, ed, th, uth, void, hv, uhv, values in (
        (
            "P415",
            1500,
            400,
            "0.46",
            "0.60",
            60,
            583,
            22,
            2.40,
            318,
            25,
            (988, 4, 656, 12, 20, 5, 211, 2),
        ),
        (
            "P515",
            1500,
            500,
            "0.56",
            "0.60",
            63,
            570,
            16,
            0.20,
            309,
            12,
            (1037, 8, 680, 8, 26.6, 1, 214, 3),
        ),
        (
            "P420",
            2000,
            400,
            "0.44",
            "0.55",
            53,
            518,
            8,
            2.42,
            315,
            19,
            (960, 9, 660, 11, 16.3, 1, 201, 4),
        ),
        (
            "P520",
            2000,
            500,
            "0.53",
            "0.55",
            58,
            488,
            14,
            0.16,
            324,
            16,
            (1034, 18, 680, None, 31.6, 3, 208, 1),
        ),
    ):
        mismatch = (
            " Table 7's comparison gives ±13 MPa against ±16 MPa in Table 6 for P520 yield. The mean agrees, but its SD is withheld. Table 6 gives 31.6% elongation and Table 7 gives 31%."
            if label == "P520"
            else ""
        )
        c = _BON.condition(
            "625-" + label.lower(),
            f"IN625 · LP-DED · {label} · Bon",
            "IN625",
            "LP-DED",
            "as_built",
            f"{label}, as built, {power} W, {speed} mm/min, {th} µm mean layer",
            manufacturer="Carpenter Additive (argon-atomized feedstock)",
            form="70 × 70 × 13 mm block, nominal",
            orientation="horizontal",
            build_direction="Z",
            composition="Table 1 powder wt% Ni 63.22, Cr 21.52, Mo 9.21, Nb+Ta 3.97, Fe 0.85, Mn <0.01, Si 0.20, Ti 0.24, Al 0.24, C 0.03, Co <0.01, S 0.001, P 0.015",
            porosity=round(void / 100, 6),
            parameters=(
                ("machine", "BeAM Modulo 250"),
                ("power_W", str(power)),
                ("speed_mm_min", str(speed)),
                ("nominal_powder_um", "45–105"),
                ("spot_mm", "0.8"),
                ("feed_g_min", "5.20"),
                ("layer_increment_mm", dz),
                ("layer_mean_um", str(th)),
                ("layer_reported_plus_minus_um", str(uth)),
                ("hatch_mm", hatch),
                ("rotation_deg", "90"),
                ("bead_overlap_percent", "30"),
                ("reported_energy_density_J_mm3", str(ed)),
                ("gas", "Ar, nozzle/carrier/former 3/3/6 L/min"),
                (
                    "porosity_scope",
                    "Table 4 defect fraction includes lack of fusion. ImageJ on ten fields over approximately 20 mm² of polished cross sections.",
                ),
            ),
            details="§2.2, Fig. 1b, Tables 4 and 6. Machined in-plane coupon, 2.40 mm thick. Tensile gauge axis follows Fig. 1b. Hardness is a separate block measurement. Reported energy density retained without recomputing from nominal settings."
            + mismatch,
            compatibility="Block-specific data only. Tensile values are ambient means of three specimens. The block defect fraction is not a coupon-specific relative density. No attribution of differences to porosity alone.",
        )
        data = [
            _BON.data(
                c,
                "vickers_hardness",
                hv,
                "kgf/mm^2",
                f"p. 45270, Table 4, {label}",
                "ASTM E384 Vickers, 0.5 N for 15 s, ten central block indentations from bottom to top",
                original_values=(hv,),
                original_unit="HV",
                statistic="block result",
                n=10,
                uncertainties=(uhv,),
                uncertainty_kind="reported ±, interpretation unspecified",
                unlocated="test temperature unspecified",
            )
        ]
        for i, (key, unit) in enumerate(
            (
                ("sigma_uts", "MPa"),
                ("sigma_y", "MPa"),
                ("elongation", "%"),
                ("E", "GPa"),
            )
        ):
            sd = values[2 * i + 1]
            data.append(
                _BON.data(
                    c,
                    key,
                    values[2 * i],
                    unit,
                    f"p. 45274, Table 6, {label}",
                    "ambient uniaxial tension, MTS Landmark",
                    statistic="arithmetic mean",
                    n=3,
                    uncertainties=(sd,) if sd is not None else None,
                    uncertainty_kind="sample group standard deviation as reported"
                    if sd is not None
                    else "",
                    yield_definition="yield strength, offset unspecified"
                    if key == "sigma_y"
                    else "",
                    notes="Gauge-strain instrumentation unspecified." + mismatch,
                )
            )
        yield c, tuple(data)


def entries():
    yield from _li()
    yield from _lim()
    yield from _sadek()
    yield from _poudel()
    yield from _bon()
