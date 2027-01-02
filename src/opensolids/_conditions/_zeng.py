"""LPBF Cu–1.5Cr–0.5Zr heating paths. Each run is specific to its initial state."""

from ._identity import cycle
from ._publication import Publication

_ZENG = Publication(
    "zeng21",
    "C. Zeng et al. (2021). Effect of temperature history on thermal properties of additively manufactured C-18150 alloy samples. Manufacturing Letters 28, 25–29. See also NASA NTRS 20210010991.",
    "https://par.nsf.gov/servlets/purl/10319325",
    "72069fa65225d0b75ab38c28f819e7cc72c6e9ced94f25484423defd3104ef6e",
    "Selected numeric readings by OpenSolids. Society of Manufacturing Engineers, Elsevier. No redistribution license assumed for the article or figures.",
    "https://doi.org/10.1016/j.mfglet.2021.02.002",
    "10.1016/j.mfglet.2021.02.002",
)
_MANUSCRIPT_SHA = "daa24bf64e1070e85a030f106a5c05224866623d6e31b2ce96fd935ff64fb7ff"
# Temperatures are read from the axes, including the approximately 25 °C
# first mark. Blank cells deliberately omit obscured or uncertain markers.
_T = (25, 50, 100, 200, 300, 350, 400, 450, 500, 600, 700, 800, 900, 1000)
_HISTORIES = {
    ("vertical", 1): {
        "k": (
            None,
            None,
            None,
            None,
            176,
            228,
            264,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
        ),
        "diffusivity": (
            None,
            None,
            None,
            None,
            None,
            63.5,
            74,
            None,
            None,
            80,
            76,
            None,
            63,
            53,
        ),
        "cp": (None,) * 12 + (0.441, 0.450),
    },
    ("angled", 1): {
        "k": (
            None,
            None,
            None,
            None,
            169,
            205,
            250,
            287,
            304,
            None,
            None,
            None,
            263,
            229,
        ),
        "cp": (
            0.375,
            0.376,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            0.461,
            0.472,
        ),
    },
    ("horizontal", 1): {
        "k": (102, 106, 116, 136, 158, 191, 241, 269, None, None, 290, None, None, 214),
        "cp": (
            0.354,
            0.355,
            None,
            0.372,
            0.376,
            0.368,
            0.383,
            0.380,
            0.392,
            0.402,
            0.410,
            0.425,
            0.423,
            0.431,
        ),
        "diffusivity": (
            None,
            None,
            36.5,
            41,
            47,
            57,
            None,
            79,
            None,
            None,
            None,
            None,
            66,
            55.5,
        ),
    },
    ("vertical", 2): {
        "k": (
            None,
            None,
            269,
            None,
            None,
            None,
            292,
            296,
            None,
            311,
            298,
            None,
            None,
            None,
        ),
    },
    ("angled", 2): {
        "k": (248, 249, 254, 271, 277, 275, 276, 278, 293, 297, 284, 270, None, None),
        "cp": (
            0.371,
            0.365,
            0.369,
            0.386,
            0.391,
            None,
            0.393,
            0.395,
            0.408,
            0.418,
            0.426,
            0.437,
            None,
            None,
        ),
    },
    ("horizontal", 2): {
        "k": (269, 268, 279, 289, 293, 297, 300, 304, 316, 320, 308, 289, None, None),
        "cp": (
            0.392,
            0.384,
            0.394,
            0.402,
            0.406,
            0.410,
            0.415,
            0.419,
            0.424,
            0.439,
            0.448,
            0.450,
            None,
            None,
        ),
        "diffusivity": (77.5, 78.5, 80, 81, 81.5, 81, 81, 81.5) + (None,) * 6,
    },
}
# Fig. 3 uses new vertical samples. Do not use its control to fill gaps in Fig. 1.
_AGED = {
    (420, 1): (69.5, 70, 72, 74.5, 76, 76, 77.5, 80.5) + (None,) * 6,
    (500, 1): (89, 88.5, 88.5, 88, 87, 86, 85, 84, 83) + (None,) * 5,
    # The teal markers overlap the 650 °C series in the smaller NTRS image.
    (575, 1): (95.5, 95, 94, 91.5) + (None,) * 10,
    (650, 1): (96.5, 96.5, 95, 93, 91, 90, 89, 87.5, 86, 83, 78.5, 72.5, 66, 58),
    (420, 2): (82, 82, 83.5, 85, 85, 84.5, 84.5, 84, None, 85.5, 81, 75, 68.5, 58.5),
}
_DENSITY = {
    "vertical": (8.87, 0.13),
    "angled": (8.63, 0.08),
    "horizontal": (8.94, 0.08),
}
_PROPS = {
    "k": (
        "c",
        "W/(m*K)",
        "published product of diffusivity, comparative specific heat and density",
        "±5 W/(m·K)",
    ),
    "diffusivity": ("b", "mm^2/s", "NETZSCH LFA 467", "±1.5 mm²/s"),
    "cp": (
        "a",
        "J/(g*K)",
        "NETZSCH LFA 467 comparison against pure Cu",
        "±0.007 J/(g·K)",
    ),
}


def _path(axis, run, age=None):
    suffix = str(age) if age else axis
    initial = f"aged at {age} °C for 2 h" if age else "as-fabricated"
    label = f"{axis} · {initial} · heating {run}"
    steps = (cycle("age", age, 2),) if age else ()
    if run == 2:
        steps += (
            cycle(
                "first measurement cycle",
                1000,
                details="Peak of the first ramp. Cooling schedule unspecified.",
            ),
        )
    return _ZENG.condition(
        f"{suffix}-run{run}",
        f"LPBF C-18150 · {label}",
        "CuCrZr (Zeng)",
        "LPBF",
        "first_heating" if run == 1 else "repeat_heating",
        label,
        steps=steps,
        composition="Cu–1.5Cr–0.5Zr wt% as reported in the abstract. No batch assay stated.",
        variant="C-18150 as designated by Zeng et al.",
        form="disks cut from printed cylinders",
        orientation=axis,
        build_direction={
            "vertical": "parallel",
            "horizontal": "perpendicular",
            "angled": "45°",
        }[axis],
        prior_exposure="First heating cycle to 1000 °C" if run == 2 else initial,
        parameters=(
            ("run", str(run)),
            ("initial_state", initial),
            ("ramp_K_min", "25"),
            ("dwell_min", "≈30 per setpoint except RT"),
        ),
        details="§§2–3. Cylindrical axis relative to build direction in Fig. 1a. The rising-temperature test can itself change precipitation. No laser settings supplied.",
        compatibility="Only the specified starting history, direction and LFA cycle. Individual points on a changing thermal path. No reversible temperature law or transfer to other C18150 formulations.",
    )


def _markers(c, k, values, figure):
    panel, unit, method, bound = _PROPS[k]
    ts, v = zip(
        *((t, x) for t, x in zip(_T, values, strict=True) if x is not None), strict=True
    )
    if figure == 1:
        where = f"Fig. 1{panel}, p. 26, {c.state}"
    else:
        letter = "a" if dict(c.parameters)["run"] == "1" else "b"
        where = f"Fig. 3{letter}, p. 27, {c.state}"
    return _ZENG.data(
        c,
        k,
        v,
        unit,
        where,
        method,
        ts=ts,
        tu="degC",
        basis="digitized_derived" if k == "k" else "digitized",
        statistic="selected marker centres",
        allowance=f"Estimated chart reading tolerance ±3 K and {bound}",
        notes="Temperature coordinates read from axes. The first plotted setpoint is approximately 25 °C. Overlapping marks omitted where unresolved. Error bars not assigned a statistical meaning. Point use on the stated heating path only.",
    )


def entries():
    for (axis, run), data in _HISTORIES.items():
        c = _path(axis, run)
        ds = [_markers(c, k, v, 1) for k, v in data.items()]
        if run == 1:
            rho, u = _DENSITY[axis]
            ds.append(
                _ZENG.data(
                    c,
                    "rho",
                    rho,
                    "g/cm^3",
                    f"§3.1, p. 26, {axis}",
                    "Archimedes principle",
                    uncertainties=(u,),
                    uncertainty_kind="reported ±, interpretation unspecified",
                    unlocated="test temperature unspecified",
                    notes="Sample density by fabrication orientation. Measurement temperature and timing unspecified. No thermal expansion correction or density curve.",
                )
            )
        yield c, tuple(ds)
    for (age, run), values in _AGED.items():
        c = _path("vertical", run, age)
        yield c, (_markers(c, "diffusivity", values, 3),)
