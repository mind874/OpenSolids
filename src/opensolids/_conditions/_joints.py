"""Welded, brazed and HIP-joined coupons. These properties belong to the assembly."""

from dataclasses import replace

from ._identity import Step, cycle
from ._publication import CC_BY, CC_URL, Publication

_WELD = Publication(
    "ellis05",
    "D. L. Ellis (2005). GRCop-84: A High-Temperature Copper Alloy for High-Heat-Flux Applications. NASA/TM-2005-213566.",
    "https://ntrs.nasa.gov/api/citations/20050123582/downloads/20050123582.pdf",
    "b2e309fe10458e0e770381fbbd07f3e9e46c6e1aa5fecacf100e4eda07440226",
    "NASA technical report. Selected numerical facts with attribution. No third-party images or text included.",
    "https://ntrs.nasa.gov/citations/20050123582",
)
_BRAZE = Publication(
    "wang23",
    "Y. Wang et al. (2023). Vacuum Brazing and Performance Evaluation of T2 Copper Block and 316L Stainless Steel Tube. Metals 13, 1349.",
    "https://www.mdpi.com/2075-4701/13/8/1349",
    "55b0912cc2fa34ab80f037dea4150d6120ae1fe01c901b9d77bfb1b47787a1ec",
    CC_BY,
    CC_URL,
    "10.3390/met13081349",
)
_ROTOR = Publication(
    "scherman22",
    "E. Scherman et al. (2022). Microstructure and Mechanical Properties of Steel and Ni-Based Superalloy Joints for Rotors of High-Speed Electric Motors. Materials 15, 6906.",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC9572894/",
    "9adcbc383b3df758ac11fd9219606d71ac1670a7fa646c6922952be8ca7f63d7",
    CC_BY,
    CC_URL,
    "10.3390/ma15196906",
)


def _pair(
    pub, slug, first, second, name, process, treatment, state, *, params=(), **fields
):
    label = first + " / " + second
    c = pub.condition(
        slug,
        label + " · " + name,
        label,
        process,
        treatment,
        state,
        parameters=(("first", first), ("second", second), *params),
        kind="bonded_pair",
        **fields,
    )
    return replace(c, family="Interface")


def _welds():
    # Neither a room-temperature test nor an exposure duration locates
    # a temperature point. Only the 538 °C tests in Table II have a setpoint.
    for slug, title, n, group, rt, hot in (
        ("round", "FSW · round", 6, "three welds", (203.6, 403.4, 18.0, 20.3), ()),
        ("full", "FSW · full thickness", 8, "two welds", (203.7, 404.6, 17.8), ()),
        (
            "spun",
            "FSW · metal spun",
            None,
            "weld region",
            (246.3, 419.5),
            (157.3, 176.6),
        ),
        (
            "plate",
            "rolled plate",
            None,
            "as rolled",
            (225.6, 403.1, 23.8, 41.9),
            (107.8, 138.9),
        ),
    ):
        plate = slug == "plate"
        spun = slug == "spun"
        if plate:
            c = _WELD.condition(
                "84-plate",
                "GRCop-84 · rolled plate · Ellis 2005",
                "GRCop-84",
                "rolled",
                "as_rolled",
                "As-rolled plate, control for weld tests",
                form="plate",
                work_history="rolled",
                composition="Cu–8 at% Cr–4 at% Nb nominal",
                details="Table I identifies a 12.7 mm plate. Table II lists a rolled plate baseline and repeats the same ambient strengths without a thickness.",
                compatibility="As-rolled control within Tables I–II. No assumption of equivalence to the later multi-thickness or annealed regressions.",
            )
        else:
            c = _pair(
                _WELD,
                "84-" + slug,
                "GRCop-84",
                "GRCop-84",
                title,
                "welded",
                "metal_spun" if spun else "friction_stir_welded",
                title + ", " + group,
                form="liner preform"
                if spun
                else "12.7 mm plate, "
                + ("round" if slug == "round" else "full-thickness")
                + " specimens",
                steps=(Step("friction stir welding"),)
                + ((Step("metal spinning"),) if spun else ()),
                composition="Cu–8 at% Cr–4 at% Nb nominal, both sides",
                details="Friction stir welded GRCop-84. Welding parameters and individual test scatter unavailable. "
                + (
                    "Only Table II reports this additional working step."
                    if spun
                    else "Grouped by test geometry."
                ),
                compatibility="Weld-region coupon only. Geometry and subsequent metal spinning are part of the identity. No plate substitution.",
            )
        keys = (
            ("sigma_y", "sigma_uts", "elongation", "reduction_of_area")
            if plate
            else (
                "joint_yield_02",
                "joint_uts",
                "joint_elongation",
                "joint_reduction_of_area",
            )
        )
        ds = []
        for numeric, values in ((False, rt), (True, hot)):
            for i, value in enumerate(values):
                ds.append(
                    _WELD.data(
                        c,
                        keys[i],
                        (value,) if numeric else value,
                        "MPa" if i < 2 else "%",
                        ("p. 19, Table II" if numeric or spun else "p. 18, Table I")
                        + ", "
                        + title,
                        "uniaxial tension",
                        ts=(538,) if numeric else (),
                        tu="degC",
                        n=n,
                        statistic="reported mean across " + group if n else "",
                        yield_definition="0.2% offset" if i == 0 else "",
                    )
                )
        yield c, tuple(ds)


def _braze():
    c = _pair(
        _BRAZE,
        "t2-316l",
        "T2 copper",
        "SS316L",
        "Ag-Cu vacuum braze",
        "brazed",
        "vacuum_brazed",
        "Ni-plated 316L tube in T2 copper block, Ag-Cu wire",
        form="17.10 mm OD × 2.25 mm tube, nominal 400 mm overlap",
        surface="electroless Ni on steel, 3–10 µm",
        composition="72Ag–28Cu wt% wire. T2 as designated by authors. Copper elemental percentages on p. 4 exceed 100% in total.",
        steps=(
            Step("Ni plate steel"),
            cycle("vacuum braze", 800, 0.5, "furnace to 580 °C", "8e-3 Pa"),
            cycle("argon cool", 200, cooling="10–20 °C/min"),
        ),
        params=(("braze_clearance_mm", "0–0.04"), ("wire_diameter_mm", "1")),
        details="Two coupon values, 202 and 208 MPa. Copper-side fracture. The article also calls the copper oxygen-free. No mapping to C10100 or C11000.",
        compatibility="Mean of the two micro-shear tests in Fig. 11. No temperature assigned. Failure occurred in copper, so interface failure stress is unknown.",
    )
    return c, (
        _BRAZE.data(
            c,
            "joint_shear",
            205,
            "MPa",
            "p. 8, Fig. 11 discussion and p. 10, conclusion 4",
            "micro-shear at 0.2 mm/s, Fig. 4 specimen",
            statistic="reported mean of 202 and 208 MPa",
            n=2,
            unlocated="test temperature unspecified",
        ),
    )


def _rotors():
    for tag, first, second, size, hold, mean, sd, source in (
        (
            "A",
            "S355MCD",
            "IN600",
            "50 × 10",
            0.5,
            230.1,
            5.5,
            "SSAB Europe / VDM Metals",
        ),
        (
            "B",
            "S1100MC",
            "IN718",
            "36 × 5",
            5,
            233.3,
            15.7,
            "SSAB Emea / ATI Specialty Rolled Products",
        ),
        (
            "C",
            "S355MC",
            "IN718",
            "50 × 6",
            4,
            203.5,
            15.5,
            "ArcelorMittal Bremen (3 mm) / ATI Specialty Rolled Products",
        ),
    ):
        hip = tag != "A"
        step = (
            cycle(
                "HIP",
                1150,
                hold,
                "192 °C/h, −16.3 MPa/h",
                "argon, 101 MPa, ramps 164 °C/h and 14.4 MPa/h",
            )
            if hip
            else cycle(
                "vacuum braze",
                1100,
                hold,
                "to 950 °C in 1 h, then RT in 1 h",
                "314 °C/h ramp, <0.0001 MPa, 100 µm Cu braze",
            )
        )
        c = _pair(
            _ROTOR,
            "rotor-" + tag.lower(),
            first,
            second,
            "rotor " + tag,
            "diffusion bonded" if hip else "brazed",
            "hip_bonded" if hip else "vacuum_brazed",
            f"Specimen {tag}, " + ("HIP" if hip else "Cu braze"),
            steps=(Step("fiber laser cutting"), step),
            manufacturer=source,
            form=f"laminated plate, {size} mm shear coupons",
            composition="Alloy certificates in Table A1.",
            details=f"Table 2 configuration {tag}. "
            + (
                "Table A2 lists S355MC at 3 mm only. The 6 mm sheet supplier is unresolved."
                if tag == "C"
                else ""
            ),
            compatibility="Table 5 joint group only. Table 6 uses separate controls with different exposure or thickness. Shear strength is specimen-specific.",
        )
        rate = 0.002 if hip else 0.001
        yield (
            c,
            (
                _ROTOR.data(
                    c,
                    "joint_shear",
                    mean,
                    "MPa",
                    "Tables 2, 3, 5 and A2, " + tag,
                    f"ultimate shear, strain rate {rate}/s",
                    n=12,
                    statistic="sample mean",
                    uncertainties=(sd,),
                    uncertainty_kind="reported standard deviation",
                    unlocated="test temperature unspecified",
                ),
            ),
        )


def entries():
    yield from _welds()
    yield _braze()
    yield from _rotors()
