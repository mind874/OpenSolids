"""AlSi10Mg exposures. No matching by temper alone or reuse of comparison controls."""

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

RT = Publication(
    "diegidio23-tension",
    "G. Di Egidio, C. Martini, J. Börjesson, E. Ghassemali, L. Ceschini and A. Morri (2023). Influence of Microstructure on Fracture Mechanisms of the Heat-Treated AlSi10Mg Alloy Produced by Laser-Based Powder Bed Fusion. Materials 16, 2006.",
    "https://www.mdpi.com/1996-1944/16/5/2006",
    "1662dc5e88107a6df38699eb14fd018200a6b178e23b0a353d8abed70b0a788f",
    CC_BY,
    CC_URL,
    "10.3390/ma16052006",
)
HOT = Publication(
    "diegidio22-hot",
    "G. Di Egidio, A. Morri and L. Ceschini (2022). Evaluation of high-temperature tensile properties of heat-treated AlSi10Mg alloy produced by laser-based powder bed fusion. METAL 2022, pp. 580–586.",
    "https://www.confer.cz/metal/2022/4433-evaluation-of-high-temperature-tensile-properties-of-heat-treated-alsi10mg-alloy-produced-by-laser-based-powder-bed-fusion",
    "52e0166dbc7589c8fbeb10109bbcf0a2430790a808616d82de5e754ef89bba40",
    CC_BY,
    CC_URL,
    "10.37904/metal.2022.4433",
)
OA = Publication(
    "diegidio23-oa",
    "G. Di Egidio, A. Morri, L. Ceschini and L. Tonelli (2023). High-Temperature Behavior of the Heat-Treated and Overaged AlSi10Mg Alloy Produced by Laser-Based Powder Bed Fusion and Comparison with Conventional Al–Si–Mg-Casting Alloys. Advanced Engineering Materials, 2201238.",
    "https://advanced.onlinelibrary.wiley.com/doi/10.1002/adem.202201238",
    "cda339986d129b416e511c90c4ba4aa5c1ba069177407f1ff707208ec79fdd2f",
    CC_BY,
    CC_URL,
    "10.1002/adem.202201238",
    "Normalized numerical cells from §3.2.1, tests/fixtures/diegidio23-oa.csv (UTF-8, LF). PDF bytes not pinned.",
)
HCF = Publication(
    "diegidio23-hcf",
    "G. Di Egidio, L. Ceschini, A. Morri and M. Zanni (2023). Room- and High-Temperature Fatigue Strength of the T5 and Rapid T6 Heat-Treated AlSi10Mg Alloy Produced by Laser-Based Powder Bed Fusion. Metals 13, 263.",
    "https://www.mdpi.com/2075-4701/13/2/263",
    "cff13dc641c84ef718296d621b94ab297c9325871fc70dcd995d1b80358e9edd",
    CC_BY,
    CC_URL,
    "10.3390/met13020263",
)
COATED = Publication(
    "diegidio23-dlc",
    "G. Di Egidio, C. Martini, L. Ceschini and A. Morri (2023). Influence of Electroless Nickel—DLC (Diamond-like Carbon) Multilayer Coating on the Mechanical Performance of the Heat-Treated AlSi10Mg Alloy Produced by Powder Bed Fusion—Laser Beam. Materials 16, 3313.",
    "https://www.mdpi.com/1996-1944/16/9/3313",
    "05cd5e646161a8c5e7495448f5906893bc954c0fd2eb565b62256bdd54b3af97",
    CC_BY,
    CC_URL,
    "10.3390/ma16093313",
)

# Only the settings disclosed for all five publications. The spot diameter
# and individual loading variables are attached at their own scope below.
_PROCESS = (
    ("machine", "SLM500"),
    ("platform_C", "150"),
    ("power_W", "350"),
    ("speed_mm_per_s", "1150"),
    ("layer_um", "50"),
    ("hatch_um", "170"),
    ("stripe_rotation_deg", "67"),
    ("contour", "remelted"),
    ("atmosphere", "Ar"),
)
_TENSILE = (("nominal_strain_rate_per_s", "0.0033"),)
_FATIGUE = (
    ("R", "-1"),
    ("frequency_Hz", "33"),
    ("runout_cycles", "2000000"),
    ("step_MPa", "10"),
    ("loading", "rotating bending"),
)
_FATIGUE_TEST = "ISO 1143 fully reversed rotating bending, ISO 12107 staircase"
_KEYS = ("sigma_y", "sigma_uts", "elongation")
_UNITS = ("MPa", "MPa", "%")
_RODS = "GD-OES rod mean, wt% Al balance, Si 9.662, Mg 0.285, Fe 0.120, Mn 0.006, Pb 0.008, Sn 0.025, Ti 0.017, Zn 0.042 (original study, Table I)."


def _treatment(code):
    if code == "AB":
        return ()
    if code == "T5":
        return (cycle("age", 160, 4, "air"),)
    if code == "T6R":
        return (
            cycle("solution", 510, 1 / 6, "water quench"),
            cycle("age", 160, 6, "air"),
        )
    if code == "T6B":
        return (cycle("solution", 540, 1, "water quench"), cycle("age", 160, 4, "air"))
    raise ValueError(code)


def _room():
    # The authors' table reproduces their bulk tests from ref. 30. The
    # separate miniatures in Table 3 cannot supply orientation on these rods.
    for tag, ys, uts, ef in (
        ("AB", (250, 8), (447, 10), (4.1, 0.5)),
        ("T5", (256, 3), (452, 3), (4.3, 0.6)),
        ("T6R", (251, 4), (319, 6), (12.6, 0.7)),
        ("T6B", (221, 6), (308, 7), (11.8, 0.2)),
    ):
        state = "as_built" if tag == "AB" else tag
        c = RT.condition(
            "alsi-" + tag.lower(),
            f"AlSi10Mg · {tag} · vertical rods · Di Egidio",
            "AlSi10Mg",
            "LPBF",
            state,
            tag + " bulk tensile group",
            steps=_treatment(tag),
            temper=tag if tag != "AB" else "",
            orientation="vertical",
            build_direction="Z",
            composition=_RODS,
            form="machined round tensile bar",
            surface="machined",
            parameters=_PROCESS + _TENSILE,
            details="9 × 77 mm rods. Gauge Ø5 × 25 mm. At least four samples. See ref. 30, DOI 10.1007/s11663-021-02365-6, Tables I and IV and tensile methods.",
            compatibility="Table 2 repeats bulk tensile tests of ref. 30. No transfer from in-situ miniature tests, disks or other temperatures.",
        )
        yield (
            c,
            tuple(
                RT.data(
                    c,
                    key,
                    value,
                    unit,
                    "Table 2, p. 4, " + tag + " and ref. 30",
                    "ISO 6892-1/2, tensile",
                    statistic="mean",
                    uncertainties=(sd,),
                    uncertainty_kind="reported ± in Table 2, type unspecified",
                    yield_definition="unspecified" if key == "sigma_y" else "",
                )
                for key, unit, (value, sd) in zip(
                    _KEYS, _UNITS, (ys, uts, ef), strict=True
                )
            ),
        )


def _hot():
    for tag, ys, uts, ef, n, loss_y, loss_uts in (
        ("T5", 144, 160, 6.2, 0.05, 42, 60),
        ("T6R", 129, 133, 11.4, 0.02, 65, 70),
    ):
        for overaged, src in ((False, HOT), (True, OA)):
            extra = (cycle("overage", 210, 41),) if overaged else ()
            prior = "210 °C for 41 h, then " if overaged else ""
            c = src.condition(
                "alsi-" + tag.lower(),
                f"AlSi10Mg · {tag} · "
                + ("41 h overage · losses" if overaged else "short hold · tension"),
                "AlSi10Mg",
                "LPBF",
                tag + "_overaged" if overaged else tag,
                tag + (", overaged" if overaged else "") + ", tested at 200 °C",
                steps=_treatment(tag) + extra + (cycle("pretest hold", 200, 0.5),),
                temper=tag if not overaged else "",
                form="machined round tensile bar",
                surface="machined",
                prior_exposure=prior
                + "ramp within 30 min, hold at 200 °C for 30 min before tension",
                parameters=_PROCESS + (("spot_um", "80"),) + _TENSILE,
                composition=(
                    "Table 1, powder wt% Al balance, Si 9.210, Mg 0.270, Fe 0.150, Cu 0.001, Mn 0.006, Ni 0.003, Pb 0.001, Sn <0.001, Ti 0.05, Zn 0.002."
                    if overaged
                    else ""
                ),
                details="9 × 77 mm printed bars. 200 ± 5 °C test target. "
                + (
                    "Four tests. Percent losses relative to the same initial temper at RT."
                    if overaged
                    else "At least four specimens per group. Gauge Ø5 × 25 mm."
                ),
                compatibility=(
                    "Combined overaging and test temperature effect. No separate time law or absolute stresses inferred."
                    if overaged
                    else "Short hold only. Excludes comparative RT points and the 41-hour overaging study. Work-hardening exponent alone is insufficient for a flow law."
                ),
            )
            if overaged:
                yield (
                    c,
                    tuple(
                        src.data(
                            c,
                            key,
                            value,
                            "%",
                            "§3.2.1, p. 6, " + tag + " OA vs RT, Fig. 7",
                            "ISO 6892-1/2, tensile",
                            ts=(200,),
                            tu="degC",
                            basis="derived",
                            statistic="reported relative loss",
                            n=4,
                            notes=f"Rounded percent decrease from {tag} at RT. n applies to the exposed group only.",
                        )
                        for key, value in (
                            ("sigma_y_loss", loss_y),
                            ("sigma_uts_loss", loss_uts),
                        )
                    ),
                )
            else:
                rows = [
                    src.data(
                        c,
                        key,
                        value,
                        unit,
                        f"Fig. 1{panel}, PDF p. 4, {tag}-200",
                        "ISO 6892-1/2, tensile",
                        ts=(200,),
                        tu="degC",
                        statistic="mean",
                        yield_definition="unspecified" if key == "sigma_y" else "",
                        notes="Printed bar label. Fig. 8 of Metals 13, 263 repeats these data. Bar spread not transcribed.",
                    )
                    for key, value, unit, panel in zip(
                        _KEYS, (ys, uts, ef), _UNITS, "abc", strict=True
                    )
                ]
                rows.append(
                    src.data(
                        c,
                        "hollomon_n",
                        n,
                        "1",
                        f"Fig. 2b, PDF p. 4, {tag}-200",
                        "ISO 10275:2020, true plastic strain regression",
                        ts=(200,),
                        tu="degC",
                        basis="derived",
                        statistic="fitted exponent",
                        notes="Printed n, 2% plastic strain to maximum force. No K or extrapolation to zero strain.",
                    )
                )
                yield c, tuple(rows)


def _staircase():
    for tag, value, sd, after, spread in (
        ("T5", 92, 15, 110, 2),
        ("T6R", 108, None, 72, 2),
    ):
        meta = {
            "variant": "rotating bending",
            "form": "hourglass fatigue specimen",
            "steps": _treatment(tag),
            "surface": "polished, final 2500 grit along axis",
            "orientation": "vertical",
            "build_direction": "Z",
            "composition": "GD-OES, Table 1. Rod wt% Al balance, Si 9.66, Mg 0.28, Fe 0.12, Mn 0.006, Pb 0.008, Sn 0.025, Ti 0.017, Zn 0.042.",
            "parameters": _PROCESS + _FATIGUE,
        }
        c = HCF.condition(
            "alsi-" + tag.lower(),
            f"AlSi10Mg · {tag} · polished · rotating bending",
            "AlSi10Mg",
            "LPBF",
            tag,
            tag + " polished, 25 °C staircase",
            temper=tag,
            details="Table 2 explicitly states 25 °C. At 200 °C the abstract disagrees with the body for both conditions and Fig. 9 disagrees for T6R. High-temperature fatigue strengths withheld.",
            compatibility="Median strength estimate at one fixed cycle count for R = −1. No individual lives, S–N slope or design limit.",
            **meta,
        )
        yield (
            c,
            (
                HCF.data(
                    c,
                    "fatigue_strength_2e6_50",
                    value,
                    "MPa",
                    f"Table 2, p. 3 and §3.2, pp. 9–10, Fig. 9, {tag}-RT",
                    _FATIGUE_TEST,
                    ts=(25,),
                    tu="degC",
                    basis="derived",
                    n=15,
                    statistic="50% failure probability at 2,000,000 cycles",
                    uncertainties=(sd,) if sd else None,
                    uncertainty_kind="estimated standard deviation of fatigue strength"
                    if sd
                    else "",
                    notes="R = −1, 33 Hz. "
                    + (
                        "T6R SD withheld, ±5 MPa on p. 9 vs ±4 MPa on p. 17."
                        if not sd
                        else "One 15-specimen staircase."
                    ),
                ),
            ),
        )
        # Only the temperature history is known. Hardness was measured AFTER
        # the run-out, not during a 200 °C indentation test.
        meta.update(
            steps=(
                *meta["steps"],
                cycle("pretest hold", 200, 1),
                cycle(
                    "rotating bending", 200, details="2,000,000 cycle run-out, 33 Hz"
                ),
            ),
            parameters=(*meta["parameters"], ("pretest_hold_s", "3600")),
        )
        c = HCF.condition(
            "alsi-" + tag.lower() + "-runout",
            f"AlSi10Mg · {tag} · after 200 °C fatigue run-out",
            "AlSi10Mg",
            "LPBF",
            tag + "_runout",
            tag + " after rotating bending",
            prior_exposure="200 ± 5 °C for 60 min then 2,000,000 cycles at 33 Hz and 200 °C",
            details="Polished cross-sections. Five measurements in the stated protocol. Number of surviving specimens and hardness test temperature unreported.",
            compatibility="Residual hardness after run-out only. Surviving stresses may differ. No independent thermal degradation law.",
            **meta,
        )
        yield (
            c,
            (
                HCF.data(
                    c,
                    "brinell_hardness",
                    after,
                    "1",
                    f"§3.2, p. 9, {tag} after run-out",
                    "ASTM E10-18, steel ball 2.5 mm, 62.5 kgf",
                    unlocated="unknown",
                    uncertainties=(spread,),
                    uncertainty_kind="reported ±, type unspecified",
                    original_values=(after,),
                    original_unit="HB10",
                ),
            ),
        )


def _coated():
    for tag, ys, uts, ef, hv, amplitude in (
        ("T5-C", (217, 1), (323, 4), (1.8, 0.0), (122, 8), 142),
        ("T6R-C", (180, 5), (252, 4), (8.7, 0.5), (85, 6), 134),
    ):
        solution = (cycle("solution", 510, 1 / 6),) if tag == "T6R-C" else ()
        for label, form, context, scope in (
            (
                "tension",
                "machined round tensile bar",
                _TENSILE,
                "At least four tensile samples per treatment. No transfer from uncoated controls.",
            ),
            (
                "fatigue",
                "hourglass fatigue specimen",
                _FATIGUE,
                "15 specimens, R = −1, 33 Hz. No test temperature assigned to Figure 16.",
            ),
            (
                "hardness",
                "tensile and fatigue substrate",
                (),
                "The authors give one substrate hardness group across two specimen forms. No assignment to individual tensile or fatigue coupons.",
            ),
        ):
            c = COATED.condition(
                f"alsi-{tag.lower()}-{label}",
                f"AlSi10Mg · {tag} · {label} · Ni-P + DLC",
                "AlSi10Mg",
                "LPBF",
                tag.replace("-", "_"),
                tag + " integrated deposition",
                steps=(
                    cycle("machining"),
                    *solution,
                    cycle("Ni-P coating", details="9 wt% P, below 100 °C"),
                    cycle(
                        "DLC deposition",
                        details="arc evaporation PVD, about 180 °C for 4–5 h",
                    ),
                ),
                form=form,
                orientation="vertical",
                build_direction="Z",
                surface="Ni-P + DLC",
                parameters=(*_PROCESS, ("spot_um", "80"), *context),
                details="DLC deposition replaces artificial aging. Table 1 and Figs. 1–3. No conventional T5 or T6 temper assigned.",
                compatibility=scope,
            )
            if label == "hardness":
                yield (
                    c,
                    (
                        COATED.data(
                            c,
                            "vickers_hardness",
                            hv[0],
                            "kgf/mm^2",
                            f"Table 2, p. 8, {tag}, substrate",
                            "ASTM E92-17, substrate HV1, 10 s",
                            statistic="mean",
                            unlocated="unknown",
                            uncertainties=(hv[1],),
                            uncertainty_kind="reported ±, type unspecified",
                            original_values=(hv[0],),
                            original_unit="HV1",
                        ),
                    ),
                )
                continue
            if label == "fatigue":
                yield (
                    c,
                    (
                        COATED.data(
                            c,
                            "fatigue_strength_2e6_50",
                            amplitude,
                            "MPa",
                            f"Fig. 16, p. 13, {tag}",
                            _FATIGUE_TEST,
                            statistic="50% failure probability at 2,000,000 cycles",
                            unlocated="unknown",
                            basis="derived",
                            n=15,
                            notes="Printed bar label. Standard deviation shown graphically only.",
                        ),
                    ),
                )
                continue
            yield (
                c,
                tuple(
                    COATED.data(
                        c,
                        key,
                        value,
                        unit,
                        f"Table 2, p. 8, {tag}",
                        "ISO 6892-1:2020, tensile",
                        statistic="mean",
                        uncertainties=(spread,),
                        uncertainty_kind="reported ±, type unspecified",
                        unlocated="RT",
                        yield_definition="unspecified" if key == "sigma_y" else "",
                        notes="Reported ±0.0 reflects rounding." if spread == 0 else "",
                    )
                    for key, unit, (value, spread) in zip(
                        _KEYS, _UNITS, (ys, uts, ef), strict=True
                    )
                ),
            )


def entries():
    yield from _room()
    yield from _hot()
    yield from _staircase()
    yield from _coated()
