"""NASA GRCop-42 process trials. Preserve each build and cyclic test setting."""

from ._identity import Step
from ._publication import Publication

_PUBLIC = "NASA NTRS, public use permitted. Selected facts and unit conversions."
_UNRESOLVED = "Source may contain protected material. Selected numerical facts only. Original text, artwork and layout excluded."


def _ntrs(code, title, number, filename, sha, terms=_PUBLIC, doi=""):
    source = f"https://ntrs.nasa.gov/citations/{number}"
    return Publication(
        code,
        title,
        source.replace("/citations/", "/api/citations/") + "/downloads/" + filename,
        sha,
        terms,
        source,
        doi,
    )


COOPER = _ntrs(
    "cooper18",
    "Cooper et al. (2018). Three-Dimensional Printing GRCop-42. NASA/TM-2018-220129.",
    20190001243,
    "20190001243.pdf",
    "99e3e25d9bd97cb30647bdc592a6b9881e0f0adc830aca7c4060f65b3d3b7962",
)
RECYCLE = _ntrs(
    "barnes22",
    "Barnes et al. (2022). M2 Selective Laser Melting GRCop-42 Recycling Study. MPFR-22-008.",
    20220008611,
    "MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf",
    "2210192cbc2b961493c85f4bdffdd6f501dcf707a57928e4d37366fb77e47384",
)
DED = _ntrs(
    "landes20",
    "Landes et al. (2020). Investigation of Additive Manufactured GRCop-42 Alloy Developed by Directed Energy Deposition Methods. IMECE2020-24400.",
    20205008272,
    "Investigation%20of%20AM%20GR-Cop%2042%20Alloy-REVISED2.pdf",
    "a8af542c525e02fb2f5b2065cc5d08e6e6273e834c76591c365bd9162cf17727",
    "ASME 2020. US Government rights stated in the report. Selected summary statistics only. No redistribution of the report or figures.",
    "10.1115/IMECE2020-24400",
)
LCF = _ntrs(
    "demeneghi24",
    "Demeneghi, Gradl, Diaz & Hazeli (2024). Low Cycle Fatigue Behavior of GRCop-42 at Cryogenic, Ambient, and Elevated Temperatures. TMS presentation.",
    20240002513,
    "LCF%20GRCop-42_TMS2024-Gabriel%20Demeneghi_final.pdf",
    "ffd87519974f9ca04ea0f433d791da85405a2c463127505ac8f247251b0cdb4d",
    _UNRESOLVED,
)


def _deposited():
    # Average area columns only. Do not count results computed with the area
    # at the failure location as additional samples. Tables 3 and 4, p. 6.
    for axis, direction, table, uts, du, modulus, de, n_mod in (
        ("x", "longitudinal", 3, 297.03, 10.23, 121.07, 4.89, 3),
        ("z", "lateral", 4, 283.61, 7.83, 129.98, 17.58, 5),
    ):
        c = DED.condition(
            "42-" + axis,
            f"GRCop-42 DED · {direction} · Landes",
            "GRCop-42",
            "DED",
            "hip",
            "Batch 2, blown powder, HIP cycle unspecified",
            variant="blown powder DED",
            steps=(Step("HIP"), Step("waterjet cutting"), Step("light sanding")),
            form="flat tensile coupon, 37 × 6 mm reduced section per Fig. 5",
            orientation=f"{direction}, layers parallel to {axis} per §3.1",
            surface="lightly sanded",
            parameters=(("feedstock_um", "45–105"), ("batch", "2")),
            details="MTS 858, 0.375 mm/min, ASTM E8 dimensions. §4.2 specifies room temperature despite the wording of the methods section. First two extensometer readings invalid. Specimen stresses use the average original area.",
            compatibility="One orientation of HIP batch 2. Longitudinal E excludes specimens 01 and 02. Failure-area columns not counted. No link to the cubes used for porosity.",
        )
        yield (
            c,
            tuple(
                DED.data(
                    c,
                    k,
                    x,
                    unit,
                    f"Table {table}, p. 6, average area column, AVG and STD DEV",
                    "uniaxial tension, average area",
                    statistic="mean",
                    n=n,
                    uncertainties=(u,),
                    uncertainty_kind="reported sample standard deviation",
                    notes=c.details,
                )
                for k, x, unit, n, u in (
                    ("sigma_uts", uts, "MPa", 5, du),
                    ("E", modulus, "GPa", n_mod, de),
                )
            ),
        )


# Read by cell location in Figure 2. Embedded PDF text order swaps the
# two rightmost headings. Compare Table 3 and the exceptions on p. 6.
_TRIALS = (
    ("NW2-2", 230, 925, 50.5, 27.2),
    ("NW1-2", 230, 825, 51.1, 27.1),
    ("N-2", 250, 975, 50.8, 26.2),
    ("NE1-2", 250, None, 51.5, 15.3),
    ("NE2-2", 270, 1025, 50.8, 21.4),
    ("NW2-1", 230, 875, 51.1, 26.9),
    ("NW1-1", 250, 1175, 66.7, 12.1),
    ("N-1", 250, 1025, 50.8, 29.8),
    ("NE1-1", 250, 925, 49.2, 12.3),
    ("NE2-1", 270, 825, 51.4, 26.4),
    ("W-2", 310, 825, 50.5, 27.0),
    ("W-1", 310, 875, 50.8, 26.5),
    ("O", 270, 975, 51.0, 25.5),
    ("E-1", 250, 1125, 26.1, 0.0),
    ("E-2", 250, 1075, 28.6, 1.0),
    ("SW2-1", 310, 975, 50.8, 27.8),
    ("SW1-1", 290, 875, 50.3, 27.5),
    ("S-1", 270, 925, 51.0, 26.3),
    ("SE1-1", 270, 825, 51.4, 26.2),
    ("SE2-1", 290, 975, 51.3, None),
    ("SW2-2", 310, 925, 49.9, 27.5),
    ("SW1-2", 290, 825, 51.3, 26.2),
    ("S-2", 270, 875, 51.2, 25.7),
    ("SE1-2", 290, 1025, 51.6, 26.8),
    ("SE2-2", 290, 925, 51.1, 25.9),
)


def _trials():
    for cell, power, speed, uts, elong in _TRIALS:
        hip = cell != "NW1-1"
        extras = ""
        params = {
            "build": "7-1072-3",
            "position": cell,
            "machine": "ConceptLaser M2",
            "layer_um": "45",
            "hatch_um": "100",
            "power_W": str(power),
            "atmosphere": "Ar",
        }
        if speed is not None:
            params["speed_mm_s"] = str(speed)
        else:
            extras = (
                " Speed unresolved. Table 3 gives 875 mm/s and Fig. 2 gives 925 mm/s."
            )
        if elong is None:
            extras += (
                " Elongation withheld. The plotted 0% contradicts the text on p. 6."
            )
        c = COOPER.condition(
            "42-" + cell.lower(),
            f"GRCop-42 · {power} W · {cell} · Cooper",
            "GRCop-42",
            "LPBF",
            "hip" if hip else "no_hip",
            "MSFC HIP cycle used for GRCop-84, details unspecified"
            if hip
            else "Accidentally omitted from HIP, remaining thermal history unresolved",
            form="13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining",
            orientation="vertical",
            build_direction="Z",
            surface="machined",
            parameters=tuple(sorted(params.items())),
            steps=((Step("HIP"),) if hip else ()) + (Step("machining"),),
            details="ASTM E8-style bar. Displacement control at 0.635 mm/min. Extensometer for the first 10% strain."
            + extras,
            held=int(elong is None),
            evidence_properties=("elongation",) if elong is None else (),
            compatibility="One bar at this build position. Chamber location and laser settings vary together. No assignment of porosity from other coupons.",
        )
        data = []
        for key, value, unit in (("sigma_uts", uts, "ksi"), ("elongation", elong, "%")):
            if value is not None:
                data.append(
                    COOPER.data(
                        c,
                        key,
                        value,
                        unit,
                        f"Fig. 2, p. 7, position {cell}. See Table 3 and §4.",
                        "uniaxial tension",
                        statistic="individual specimen",
                        n=1,
                        specimen_id="7-1072-3 " + cell,
                    )
                )
        yield c, tuple(data)


def _reuse():
    # Tensile and fatigue summaries are on separate coupons. The historical
    # M2 baseline is not another build and is omitted.
    for build, (uts, ys, elong) in enumerate(
        (
            (53.7, 29.5, 30.0),
            (53.3, 29.3, 30.5),
            (53.5, 29.5, 30.4),
            (53.4, 29.5, 29.7),
            (53.5, 29.5, 29.9),
            (53.3, 29.2, 29.9),
            (53.5, 29.4, 29.9),
            (53.6, 29.2, 30.3),
            (53.5, 29.4, 30.0),
            (53.8, 29.7, 30.5),
            (53.9, 30.3, 30.5),
            (53.7, 29.7, 30.4),
        ),
        1,
    ):
        params = (
            ("build", str(build)),
            ("machine", "M2"),
            (
                "powder",
                "initial charge"
                if build == 1
                else "reused, topped up with virgin powder",
            ),
        )
        c = RECYCLE.condition(
            f"42-tension-{build}",
            f"GRCop-42 · reuse build {build} · tensile · Barnes",
            "GRCop-42",
            "LPBF",
            "unspecified",
            "SLM, treatment unreported",
            variant="SLM",
            parameters=params,
            form="machined tensile coupon",
            surface="machined",
            details="ASTM E8. The powder includes multiple generations. Build number is not a reuse count. Only the comparison baseline explicitly specifies Z.",
            compatibility="One build summary. Tensile group only. No pooling of powder histories or assumption of vertical orientation.",
        )
        yield (
            c,
            tuple(
                RECYCLE.data(
                    c,
                    key,
                    value,
                    unit,
                    f"p. 8, tensile table, build {build}",
                    "ASTM E8",
                    n=4,
                    statistic="build summary",
                    yield_definition="unspecified" if key == "sigma_y" else "",
                )
                for key, value, unit in (
                    ("sigma_uts", uts, "ksi"),
                    ("sigma_y", ys, "ksi"),
                    ("elongation", elong, "%"),
                )
            ),
        )
        if build > 9:
            continue
        count = (2410, 2428, 2360, 1942, 2098, 2638, 2851, 3001, 2389)[build - 1]
        c = RECYCLE.condition(
            f"42-lcf-{build}",
            f"GRCop-42 · reuse build {build} · LCF · Barnes",
            "GRCop-42",
            "LPBF",
            "unspecified",
            "SLM, treatment unreported",
            variant="SLM",
            parameters=params
            + (
                ("total_strain_range", "0.010"),
                ("reported_stress_ratio", "0.1"),
                ("frequency_Hz", "0.5"),
                ("waveform", "triangular"),
            ),
            form="LCF specimen",
            details="ASTM E606 strain control. Reported stress ratio 0.1. Count to 50% stress drop or failure, whichever occurs first. This differs from the test stop at 90% load drop. Temperature unresolved.",
            compatibility="Mean count for four specimens at one setting. Same build number as a tensile group, but different specimens. No life law or conversion to other definitions.",
        )
        yield (
            c,
            (
                RECYCLE.data(
                    c,
                    "fatigue_cycles",
                    count,
                    "1",
                    f"p. 9, LCF table, build {build}",
                    "ASTM E606",
                    statistic="mean cycles to completion",
                    n=4,
                    unlocated="unknown",
                    original_unit="cycles",
                    original_values=(count,),
                ),
            ),
        )


def _fatigue():
    # Source labels retained verbatim as settings. Slide 6 and slide 17
    # call them amplitudes, slide 9 calls them ranges. Do not convert.
    for label, values, spread in (
        ("0.7", (7442, 6758, 6163, 2468, 2290, 1793), (3471, 2882, 1203, 787, 283, 31)),
        ("1.0", (2503, 2644, 3496, 1131, 843, 500), (1900, 1457, 381, 175, 160, 6)),
        ("2.0", (280, 610, 649, 237, 244, 163), (97, 40, 187, 156, 49, 68)),
    ):
        c = LCF.condition(
            "42-lcf-" + label.replace(".", "p"),
            f"GRCop-42 · LCF label {label}% · Demeneghi",
            "GRCop-42",
            "LPBF",
            "hip",
            "Vertical LPBF followed by HIP, cycle unspecified",
            steps=(Step("HIP"),),
            form="axial LCF coupon",
            orientation="vertical",
            build_direction="Z",
            surface="polishing described on slide 6, exact specimen group unresolved",
            parameters=(
                ("strain_label", label + "%"),
                ("strain_convention", "amplitude or range unresolved"),
                ("R", "-1"),
            ),
            details=f"Reported cycles at the {label}% label only. Slides 6 and 17 say amplitude. Slide 9 labels the axis as range and lists 21 °C instead of 20 °C. Use the numerical table and matrix. Geometry, exact finishing group and frequency unresolved.",
            compatibility="One test series at fixed reported strain label. No conversion to amplitude, inference of a second finish, or calibration of a strain-life curve.",
        )
        yield (
            c,
            (
                LCF.data(
                    c,
                    "fatigue_cycles",
                    values,
                    "1",
                    "Slide 17 (PDF p. 14), Nf average, "
                    + label
                    + "%. See slides 6, 9 and 10.",
                    "isothermal low-cycle fatigue",
                    ts=(-195, 20, 200, 400, 600, 800),
                    tu="degC",
                    n=3,
                    statistic="mean cycles to failure",
                    uncertainties=spread,
                    uncertainty_kind="reported ± in cycles, statistic unspecified",
                    original_unit="cycles",
                    original_values=values,
                    notes=c.details,
                ),
            ),
        )


def entries():
    yield from _deposited()
    yield from _trials()
    yield from _reuse()
    yield from _fatigue()
