"""CuCrZr overageing controls and local measurements on HIP-bonded tube walls."""

from dataclasses import replace
from statistics import mean

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

_RISO_URL = "https://backend.orbit.dtu.dk/ws/portalfiles/portal/7711231/ris_r_1436.pdf"
_RISO = Publication(
    "singh04",
    "B.N. Singh, D.J. Edwards and S. Tähtinen (2004). Effect of Heat Treatments on Precipitate Microstructure and Mechanical Properties of CuCrZr Alloy. Risø-R-1436(EN).",
    _RISO_URL,
    "5313b6de1bcec1858fbee4f3e124a7dd63867f3f1a1334a311e8f59f1046b452",
    "Selected numerical facts with attribution. DTU Orbit general rights apply to the report. No distribution license assumed.",
    _RISO_URL,
)
_ZHANG = Publication(
    "zhang26",
    "Xinhao Zhang et al. (2026). Microstructural evolution and mechanical response of CuCrZr heat-sink tubes under high heat flux loading. Nuclear Fusion 66, 096051.",
    "https://iopscience.iop.org/article/10.1088/1741-4326/ae9535",
    "7d6adcba9c89680a8d27cd70aae766525f53f8ea59d5c05d0a991d3f5ec57fc6",
    CC_BY,
    CC_URL,
    "10.1088/1741-4326/ae9535",
)

# Unirradiated test rows of Table 2 only. Keep the test number, σ0.2, σmax, εu, εt.
_CONTROLS = (
    (
        "PA",
        0,
        (
            ((1225, 290, 398, 24, 28), (1226, 295, 416, 22, 30)),
            (
                (1219, 240, 304, 18, 27),
                (1220, 250, 328, 17, 23),
                (1385, 244, 308, 15, 19),
            ),
        ),
    ),
    (
        "HT1",
        1,
        (
            ((1217, 200, 318, 26, 30),),
            ((1221, 180, 255, 19, 24), (1222, 150, 227, 17, 21)),
        ),
    ),
    (
        "HT2",
        4,
        (
            ((1211, 175, 289, 24, 32), (1218, 165, 307, 34, 41)),
            ((1223, 135, 218, 22, 28), (1224, 120, 201, 25, 36)),
        ),
    ),
)


def _controls():
    for tag, hours, groups in _CONTROLS:
        steps = (
            cycle("solution anneal", 960, 3, "water quench"),
            cycle("prime age", 460, 3),
        )
        state = "prime aged"
        if hours:
            steps += (cycle("overage", 600, hours, "water quench", "vacuum"),)
            state += f" + {hours} h at 600 °C"
        c = _RISO.condition(
            "cucrzr-" + tag.lower(),
            f"CuCrZr · {state} · Risø {tag}",
            "CuCrZr",
            "unspecified",
            "overaged" if hours else "prime_aged",
            state,
            steps=steps,
            manufacturer="Outokumpu Oyj, Finland",
            composition="Cu–0.73% Cr–0.14% Zr (§2)",
            parameters=(("strain_rate_s-1", "0.0012"), ("vacuum_torr", "<0.0001")),
            details="§2, pp. 5–6 and Table 2 notes, p. 9. No irradiation. Test numbers 1382 and 1384 give 60 °C in the table, outside the stated 50 and 300 °C schedule, and are excluded.",
            compatibility="Only controls with the same thermal sequence and test setpoint are averaged. σ0.2 is reported as 0.2% engineering stress. Offset procedure unspecified. Specimen form and fabrication route unresolved.",
        )
        ds = []
        for i, (key, unit) in enumerate(
            (
                ("sigma_y", "MPa"),
                ("sigma_uts", "MPa"),
                ("uniform_elongation", "%"),
                ("elongation", "%"),
            ),
            1,
        ):
            loc = f"Table 2, p. 8, controls {tag}"
            d = _RISO.data(
                c,
                key,
                tuple(mean(row[i] for row in g) for g in groups),
                unit,
                loc,
                "vacuum tensile test, 1.2 × 10⁻³/s",
                ts=(50, 300),
                tu="degC",
                basis="derived",
                statistic="arithmetic mean of listed controls",
                yield_definition="σ0.2, 0.2% engineering stress as reported"
                if i == 1
                else "",
            )
            ev = tuple(
                tuple(
                    replace(
                        e[0],
                        basis="measured",
                        statistic="individual specimen",
                        n=1,
                        original_value=f"{row[i]:.1f}",
                        specimen_id=str(row[0]),
                        locator=f"{loc}, test {row[0]}",
                    )
                    for row in g
                )
                for g, e in zip(groups, d.evidence, strict=True)
            )
            ds.append(replace(d, evidence=ev))
        yield c, tuple(ds)


# Table 1. Each axial row holds the Outer, Medial and Inner HV0.2 readings with ±.
# Table 2. A separate miniature tensile specimen at the Top spans no specified radial group.
_TUBES = (
    (0, 0, ((100.2, 3.1, 96.0, 3.3, 99.1, 5.0),), (197.0, 264.7, 13.5)),
    (
        20,
        300,
        (
            (94.8, 3.7, 95.1, 1.6, 99.8, 2.1),
            (104.8, 5.1, 97.4, 2.9, 103.3, 5.3),
            (103.2, 3.3, 99.3, 1.8, 105.0, 4.2),
        ),
        (225.4, 297.0, 13.7),
    ),
    (
        20,
        1000,
        (
            (77.4, 7.8, 79.4, 2.3, 85.0, 3.9),
            (100.1, 2.9, 95.6, 4.1, 95.7, 1.3),
            (96.2, 2.6, 93.5, 1.7, 94.0, 4.6),
        ),
        (167.1, 266.4, 17.0),
    ),
    (
        23,
        300,
        (
            (82.1, 2.3, 87.4, 1.9, 99.8, 2.3),
            (103.6, 2.7, 104.2, 2.1, 106.0, 4.5),
            (100.1, 1.9, 88.2, 4.3, 100.4, 5.5),
        ),
        (),
    ),
    (
        25,
        300,
        (
            (80.8, 8.8, 81.7, 3.3, 86.4, 7.3),
            (98.1, 4.2, 93.2, 2.2, 95.9, 4.7),
            (90.3, 7.6, 93.2, 3.8, 91.5, 6.3),
        ),
        (193.6, 281.9, 14.9),
    ),
)


def _tube(flux, cycles, axial, radial=""):
    suffix = f"{flux}-{cycles}" if flux else "hip"
    exposure = (
        f"{flux} MW/m² × {cycles} cycles" if flux else "before heat flux exposure"
    )
    detail = f"{axial} {radial}".strip() if radial else "Top tensile specimen"
    settings = (
        ("HIP_MPa", "100"),
        ("axial", axial or "unspecified"),
        ("radial", radial or "unspecified"),
    )
    if flux:
        settings += (
            ("flux_MW_m2", str(flux)),
            ("cycles", str(cycles)),
            ("heating_s", "15"),
            ("cooling_s", "15"),
            ("coolant_pressure_MPa", "3.9"),
            ("coolant_inlet_K", "273"),
            ("flow_kg_s", "≈3"),
        )
    return _ZHANG.condition(
        f"cucrzr-{suffix}-{axial.lower() or 'all'}-{radial.lower() or 'tensile'}",
        f"CuCrZr HIP · {exposure} · {detail}",
        "CuCrZr",
        "rolled",
        "hip_exposed" if flux else "hip",
        f"HIP, {exposure}, {detail}",
        prior_exposure=exposure,
        steps=(
            cycle("solution treatment", 950, 4),
            cycle("hot extrusion", 950),
            cycle("cold rolling"),
            cycle(
                "HIP",
                600,
                2,
                details="100 MPa, Ni interlayer. Second bond in Fig. 1a. Tube absent during first HIP.",
            ),
        ),
        composition="Cu–0.70Cr–0.07Zr wt%",
        work_history="vacuum induction melt, hot extrusion and cold rolling",
        form=f"monoblock tube, 12 mm ID × 15 mm OD, {detail}",
        parameters=settings,
        surface="mechanically polished for indentation" if radial else "",
        details="§2, Figs. 1–2. Exposure is the imposed cyclic heat flux on the armor. Coolant inlet and processing temperatures do not locate the subsequent mechanical tests.",
        compatibility="Post-exposure results for the indicated location only. No inference across wall positions, flux levels, cycle counts or test temperatures.",
    )


def _tubes():
    for flux, cycles, rows, tensile in _TUBES:
        for axial, row in zip(
            ("Top", "Mid", "Bot") if flux else ("",), rows, strict=True
        ):
            for i, radial in enumerate(("Outer", "Medial", "Inner")):
                c = _tube(flux, cycles, axial, radial)
                v, u = row[2 * i : 2 * i + 2]
                d = _ZHANG.data(
                    c,
                    "vickers_hardness",
                    v,
                    "kgf/mm^2",
                    f"Table 1, p. 8, {c.prior_exposure}, {axial or '/'} {radial}",
                    "MH-6 HV0.2, 200 gf, 10 s",
                    original_unit="HV0.2",
                    original_values=(v,),
                    statistic="reported location result",
                    n=10,
                    uncertainties=(u,),
                    uncertainty_kind="reported ±, interpretation unspecified",
                    unlocated="test temperature unspecified",
                )
                yield c, (d,)
        if tensile:
            c = _tube(flux, cycles, "Top")
            yield (
                c,
                tuple(
                    _ZHANG.data(
                        c,
                        key,
                        v,
                        unit,
                        f"Table 2, p. 10, Top, {c.prior_exposure}",
                        "GNT-300 miniature tension, 5 mm specimen, 1 mm gauge, 2 µm/s",
                        yield_definition="yield strength, offset unspecified"
                        if key == "sigma_y"
                        else "",
                    )
                    for (key, unit), v in zip(
                        (
                            ("sigma_y", "MPa"),
                            ("sigma_uts", "MPa"),
                            ("uniform_elongation", "%"),
                        ),
                        tensile,
                        strict=True,
                    )
                ),
            )


def entries():
    yield from _controls()
    yield from _tubes()
    yield _vtt()
    yield from _billings()


_VTT = Publication(
    "tahtinen98",
    "S. Tähtinen, M. Pyykkönen, B. N. Singh and P. Toft (1998). Tensile and Fracture Toughness Properties of Copper Alloys and Their HIP Joints with Austenitic Stainless Steel in Unirradiated and Neutron Irradiated Condition. VTT VALB282.",
    "https://www.osti.gov/etdeweb/servlets/purl/348540",
    "a2745c79ff46a25b4af753a90d69c16a24d5729d83aae1199126aceaef095c23",
    "Public VTT report. Selected facts with attribution. No license to redistribute the publication is asserted.",
    "https://www.osti.gov/etdeweb/biblio/348540",
)


def _vtt():
    c = _VTT.condition(
        "cucrzr-f",
        "CuCrZr · hot-rolled plate · F cycle · VTT",
        "CuCrZr",
        "rolled",
        "solution_aged",
        "F, hot-rolled plate, solution annealed and aged",
        manufacturer="Outokumpu Oy",
        composition="0.78 wt% Cr, 0.13 wt% Zr, Cu base",
        orientation="TL",
        form="40 mm plate",
        work_history="hot rolling",
        steps=(
            cycle("solution anneal", 960, 1, "water quench"),
            cycle("age", 460, 2, "air"),
        ),
        parameters=(("strain_rate_s-1", "0.0013"),),
        details="Unirradiated TL plate, code F in Table 1. Elevated tests in vacuum. The code is specific to this study.",
        compatibility="Only unirradiated CuCrZr controls. No displacement-dose, HIP, joint or dispersion-strengthened alloy rows.",
    )
    return c, tuple(
        _VTT.data(
            c,
            key,
            values,
            unit,
            "p. 7, Table 1, first three CuCrZr rows, " + column,
            "Instron tension at 1.3e-3/s, elevated tests at 1e-5 torr",
            ts=(22, 200, 350),
            tu="degC",
            yield_definition="0.2% offset" if key == "sigma_y" else "",
        )
        for key, unit, column, values in (
            ("sigma_y", "MPa", "σ0.2", (265, 223, 213)),
            ("sigma_uts", "MPa", "σmax", (370, 290, 263)),
            ("elongation", "%", "εt", (22.0, 18.6, 17.5)),
            ("uniform_elongation", "%", "εu", (21.0, 17.5, 15.8)),
        )
    )


_BILLINGS = Publication(
    "billings24",
    "Amelia Billings (2024). Understanding and Modelling the Damage Evolution in CuCrZr via Mechanical Testing, Electron Microscopy, X-ray Tomography and Finite Element Simulation Techniques. University of Bristol doctoral dissertation, Chapter 3.",
    "https://research-information.bris.ac.uk/ws/portalfiles/portal/437587943/PGR_submission_Billings_Amelia_1520569_Final.pdf#page=98",
    "a8025947e24b3cb8367a48d4038f771330644923f0d6a909457ed008a9c6bcab",
    "The thesis is CC BY-NC-ND 4.0. Selected numerical facts and independent summaries only. No thesis content or figures distributed.",
    "https://creativecommons.org/licenses/by-nc-nd/4.0/",
)


def _billings():
    """The second aged state repeats the solution treatment in Fig. 3.4."""
    for tag, label, condition, ids, hv, ys, e in (
        ("sa", "SA", "solution_annealed", "3.1, 3.2", (55, 0.60), (78, 9.6), (93, 24)),
        (
            "saa1",
            "SAA_1",
            "solution_aged",
            "3.7, 3.8",
            (140, 1.2),
            (270, 7.1),
            (120, 12),
        ),
        (
            "saa2",
            "SAA_2",
            "repeated_solution_aging",
            "3.13, 3.14",
            (160, 2.4),
            (320, 8.4),
            (130, 0.30),
        ),
    ):
        atmosphere = "vacuum" if tag == "saa1" else "air"
        solution = cycle(
            "solution anneal", 1000, 0.5, "water quench", details=atmosphere
        )
        steps = (solution,)
        if tag == "saa2":
            steps += (cycle("age", 475, 1, "air", details=atmosphere), solution)
        if tag != "sa":
            steps += (cycle("age", 475, 2, "air", details=atmosphere),)
        c = _BILLINGS.condition(
            "cucrzr-" + tag,
            "CuCrZr · extruded rod · " + label + " · Billings",
            "CuCrZr",
            "extruded",
            condition,
            label + " hot-extruded EN 12163 rod",
            form="16 mm rod",
            work_history="hot extruded",
            manufacturer="Goodfellow Cambridge Ltd.",
            composition="Table 3.1, wt% Cr 0.95, Zr 0.09, Fe 0.003, Cu balance (EN 12163 row)",
            steps=steps,
            parameters=(
                ("atmosphere", atmosphere),
                ("smooth_bar_IDs", ids),
                ("preload_MPa", "10"),
                ("crosshead_mm_min", "0.525"),
                ("gauge_mm", "25"),
                ("diameter_mm", "6"),
            ),
            details="Sections 3.2–3.4.2, Tables 3.1–3.4, Figs. 3.4 and A.1. The repeated schedule includes a second solution anneal and quench. Test direction not specified. No numerical test temperature.",
            compatibility="One treatment of rod. Smooth bars only for tensile measurements. Hardness measured before mechanical testing. The peak values in Table 3.4 track true stress in Fig. 3.17 and have no confirmed engineering stress basis, so no conventional tensile strength is assigned.",
        )
        data = []
        loc = f"Table 3.4, p. 74, {label}"
        for key, unit, pair in (
            ("E", "GPa", e),
            ("sigma_y", "MPa", ys),
            ("vickers_hardness", "kgf/mm^2", hv),
        ):
            hard = key == "vickers_hardness"
            note = (
                "Load 0.5 kgf. Number of indents unresolved."
                if hard
                else f"IDs {ids}, smooth specimens. Axial strain over a 25 mm DIC gauge. Stress convention and yield offset unspecified."
            )
            data.append(
                _BILLINGS.data(
                    c,
                    key,
                    pair[0],
                    unit,
                    loc,
                    "Vickers HV0.5, ASTM E92-17"
                    if hard
                    else "uniaxial tension, ASTM E8M, 3D DIC",
                    n=None if hard else 2,
                    statistic="reported average",
                    uncertainties=(pair[1],),
                    uncertainty_kind="standard deviation",
                    unlocated="test temperature unspecified" if hard else "RT",
                    original_unit="HV0.5" if hard else "",
                    original_values=(pair[0],) if hard else (),
                    yield_definition="yield stress, offset unspecified"
                    if key == "sigma_y"
                    else "",
                    notes=note,
                )
            )
        yield c, tuple(data)
