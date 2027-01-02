"""Keep each ORNL survey curve separate from experiments and from other reductions."""

from dataclasses import replace

from ._identity import Step
from ._publication import Publication

_P = Publication(
    "pawel85",
    "R. E. Pawel and R. K. Williams. Survey of Physical Property Data for Several Alloys. Oak Ridge National Laboratory, ORNL/TM-9616, August 1985.",
    "https://www.osti.gov/servlets/purl/5337885",
    "5fccd291fa51eeed58a9dd4b72335ab91fa0db9f527094dca198d9ff18af567b",
    "Public US DOE technical report, unrestricted distribution. Numerical survey data only. No rights asserted in underlying publications.",
    "https://www.osti.gov/biblio/5337885",
    "10.2172/5337885",
)
_GRID = (4, 10, 20, 30, 50, 70, 100, 150, 200, 250, 300, 400, 500)
_AGED = (Step("solution anneal"), Step("age"), Step("age"))
_LIMIT = (
    "The nominal 718 state is solution annealed and aged in two steps (p. 18). "
    "No common specimen, heat, product form, dwell or exact temperatures are established. "
)
_CAUTION = (
    "Model estimates only. The authors estimate the electronic and lattice contributions using other alloys. "
    "These numbers do not establish calorimetry on a particular grade, heat treatment or printed build."
)
_RANGES = (14, 14, 20, 14, 16, 13, 10, 8, 4, 4, 3, 3, 4)
_KOPP = (None, None, -29, -30, -14, -7, -30, -10, -5, 0, -5, -4, 2)


def _identity(grade, suffix, label, notes, *, method="model", condition="unspecified"):
    aged = grade == "718" and condition == "solution_double_aged"
    return _P.condition(
        grade + "-" + suffix,
        "IN" + grade + " · " + label + " · ORNL survey",
        "IN" + grade,
        "unspecified",
        condition,
        label,
        kind=method,
        variant="ORNL/TM-9616",
        steps=_AGED if aged else (),
        composition=(
            "p. 17, nominal wt% Ni+Co 50–55, Cr 17–21, Nb+Ta 4.75–5.50, Mo 2.8–3.3, Ti 0.65–1.15, Al 0.2–0.8, Fe balance"
            if grade == "718"
            else "p. 12, nominal wt% Ni ≥58, Cr 20–23, Mo 8–10, Nb+Ta 3.15–4.15, Fe ≤5"
        ),
        details=notes,
        assumptions=(notes,) if method == "model" else (),
        compatibility="Single published property only. Keep author estimates, supplier reductions, measured evidence and other publications separate. "
        + notes,
    )


def _estimated_cp(grade):
    full = grade == "625"
    values = (
        (1.2, 3, 7, 20, 70, 140, 270, 350, 390, 410, 440, 470, 490)
        if full
        else (1.2, 3, 7, 20, 70, 140, 270, 360, 400, 420)
    )
    notes = _CAUTION + (
        " See pp. 12–15. The authors warn of possible errors up to about 30%. The first parenthetical number in Table 4 describes model spread. The second is a comparison with Kopp–Neumann."
        if full
        else " See p. 19 and Fig. 10. The low-temperature model uses a different mean atomic mass from the 625 calculation. It may miss electronic effects."
    )
    c = _identity(grade, "cp-model", "heat capacity model", notes)
    d = _P.data(
        c,
        "cp",
        values,
        "J/(kg*K)",
        "Table 4, p. 17, footnotes a–b" if full else "Table 5, p. 22, footnote a",
        "author estimates, no experimental setpoints",
        ts=_GRID[: len(values)],
        basis="author_model",
        uncertainties=tuple(x * p / 100 for x, p in zip(values, _RANGES, strict=True))
        if full
        else None,
        uncertainty_kind="reported model spread, first ± percentage" if full else "",
        notes=notes,
    )
    if full:
        ev = []
        for group, p, delta in zip(d.evidence, _RANGES, _KOPP, strict=True):
            extra = f"Table 4 gives ±{p}%. Kopp–Neumann difference " + (
                "not given." if delta is None else f"{delta:+d}%."
            )
            ev.append((replace(group[0], notes=extra),))
        d = replace(d, evidence=tuple(ev))
    return c, (replace(d, origin="survey_model", points_only=True),)


def entries():
    yield _annealed_718()
    yield _estimated_cp("625")
    yield _estimated_cp("718")

    note = (
        "Survey estimate from the Lorenz number and an inferred phonon term using IN718, X-750 and Hastelloy X. "
        "The text identifies potentially ±40% at 4 K. The 100 K estimate and an experimental value differ by about 4%. "
        "No extrapolation or join to the higher-temperature table."
    )
    c = _identity("625", "k-model", "cold conductivity model", note)
    d = _P.data(
        c,
        "k",
        (0.3, 1.1, 2.5, 3.8, 5.4, 6.4, 7.3),
        "W/(m*K)",
        "Table 4, p. 17, footnote b and pp. 15–16",
        "author estimate",
        ts=_GRID[:7],
        basis="author_model",
        notes=note,
    )
    yield c, (replace(d, origin="survey_model", points_only=True),)

    note = (
        "Attributed to BMI via Huntington Alloys (ref. 22). The report gives the underlying range as 117–1144 K. "
        "Only unflagged tabulated points are retained. Treatment and sample geometry unspecified."
    )
    c = _identity("625", "k", "conductivity table", note, method="study")
    yield (
        c,
        (
            _P.data(
                c,
                "k",
                (7.6, 8.7, 9.1, 9.8, 11.3, 12.8),
                "W/(m*K)",
                "Table 4, p. 17 and p. 15",
                "secondary tabulation of supplier data",
                ts=_GRID[7:],
                basis="compiled",
                notes=note,
            ),
        ),
    )

    note = _LIMIT + (
        "Fig. 12 is a representative curve for aged material compiled across laboratories. "
        "The reported ±5% is a descriptive band. Thermal history affects the cold end, especially 6–20 K. "
        "Linear interpolation follows this curve between Table 5 coordinates only."
    )
    c = _identity(
        "718",
        "aged-k",
        "aged conductivity model",
        note,
        condition="solution_double_aged",
    )
    d = _P.data(
        c,
        "k",
        (0.4, 1.1, 2.4, 3.5, 5, 6.1, 7, 8, 9, 10, 10.9, 12.7, 14.2),
        "W/(m*K)",
        "Table 5, p. 22 and Fig. 12, pp. 20–21",
        "author curve for aged alloy",
        ts=_GRID,
        linear=True,
        basis="author_model",
        notes=note,
    )
    yield (
        c,
        (
            replace(
                d,
                origin="survey_model",
                relative_uncertainty=0.05,
                relative_uncertainty_kind="approximate survey curve band (p. 21), no confidence level or individual guarantee",
            ),
        ),
    )

    note = _LIMIT + (
        "Based on Brooks et al., ref. 25, range 313–1053 K. The survey lists 436 J/(kg K) at 300 K "
        "outside that range. Withhold that point and do not join to the low-temperature model."
    )
    c = _identity(
        "718",
        "aged-cp",
        "aged heat capacity table",
        note,
        method="study",
        condition="solution_double_aged",
    )
    yield (
        c,
        (
            _P.data(
                c,
                "cp",
                (456, 479),
                "J/(kg*K)",
                "Table 5, p. 22 and p. 19, Fig. 10",
                "experimental data reduced by the survey authors",
                ts=(400, 500),
                basis="compiled",
                notes=note,
            ),
        ),
    )

    note = (
        _LIMIT
        + "Table 5 states 293 K explicitly. No derived density curve from the ambiguous expansion reference in Fig. 9."
    )
    c = _identity(
        "718",
        "aged-rho",
        "aged density",
        note,
        method="study",
        condition="solution_double_aged",
    )
    yield (
        c,
        (
            _P.data(
                c,
                "rho",
                8.24,
                "Mg/m^3",
                "Table 5 heading, p. 22",
                "compiled density",
                ts=(293,),
                basis="compiled",
                notes=note,
            ),
        ),
    )


# NBS Report 9775 concerns a new state of a previously tested specimen.
# Keep it separate from both lt-hust and the NIST grade-level cryogenic fit.
_NBS = Publication(
    "hust70",
    "J. G. Hust and L. L. Sparks (1970). Thermal Conductivity, Electrical Resistivity, and Thermopower of Aerospace Alloys from 4 to 300 K, III. Annealed Inconel 718. NBS Report 9775.",
    "https://ntrs.nasa.gov/api/citations/19710024976/downloads/19710024976.pdf#page=31",
    "90eea1ed969b10409c0c6e12dee01a20221accf1ca64a554e6e5767ac946fa75",
    "US National Bureau of Standards report, public NASA record. Transcribed numerical facts only. No endorsement.",
    "https://ntrs.nasa.gov/citations/19710024976",
    hash_basis="Normalized numerical cells, Table 7 including Lorenz diagnostic, tests/fixtures/nbs9775-table7.csv",
)
_NBS_SPECIMEN = replace(
    _NBS,
    url=_NBS.url.replace("page=31", "page=6"),
    sha256="87c609f0959bd05728cf2fa384ba816530ace4168f22c63053b677c38dcef5f5",
    hash_basis="Normalized numerical cells, §3, tests/fixtures/nbs9775-specimen.csv",
)
_NBS_GRID = (
    6,
    7,
    8,
    9,
    10,
    12,
    14,
    16,
    18,
    20,
    25,
    30,
    35,
    40,
    45,
    50,
    55,
    60,
    65,
    70,
    75,
    80,
    85,
    90,
    95,
    100,
    110,
    120,
    130,
    140,
    150,
    160,
    170,
    180,
    190,
    200,
    220,
    240,
    260,
    280,
)
_NBS_K = (
    0.852,
    1.01,
    1.17,
    1.34,
    1.50,
    1.82,
    2.12,
    2.41,
    2.67,
    2.93,
    3.49,
    3.98,
    4.40,
    4.77,
    5.09,
    5.37,
    5.62,
    5.84,
    6.03,
    6.21,
    6.36,
    6.50,
    6.62,
    6.74,
    6.85,
    6.94,
    7.12,
    7.29,
    7.45,
    7.60,
    7.74,
    7.89,
    8.04,
    8.20,
    8.35,
    8.51,
    8.82,
    9.14,
    9.46,
    9.75,
)
_NBS_R = (
    1217,
    1216,
    1216,
    1215,
    1215,
    1214,
    1213,
    1213,
    1212,
    1212,
    1211,
    1210,
    1210,
    1210,
    1210,
    1211,
    1211,
    1212,
    1213,
    1213,
    1214,
    1215,
    1216,
    1217,
    1218,
    1218,
    1220,
    1223,
    1225,
    1227,
    1229,
    1231,
    1233,
    1235,
    1237,
    1240,
    1244,
    1248,
    1252,
    1256,
)


def _annealed_718():
    c = _NBS.condition(
        "718-annealed",
        "IN718 · vacuum annealed · Hust and Sparks",
        "IN718",
        "unspecified",
        "annealed",
        "Vacuum annealed at 1035 °C for 1 h and air cooled",
        steps=(Step("anneal", 1308.15, 3600, "air", "vacuum"),),
        reported_designation="Inconel 718",
        composition="§3, specimen, wt% Ni 54.57, Cr 18.06, Fe 17.08, Nb+Ta 5.12, Mo 3.18, Ti 0.85, Al 0.44, Mn 0.29, Si 0.24, Cu, C and S each below 0.1",
        parameters=(("grain_size_mm", "0.0433"), ("hardness_as_reported", "B85")),
        prior_exposure="Previously tested before annealing, §5 and reference 1. Prior service time unknown.",
        details="Single specimen after vacuum annealing. Historical temperature scales IPTS-68 above 20 K and NBS P2-20 (1965) below. No temperature scale adjustment.",
        compatibility="§3 and Table 7 describe the same annealed specimen. Do not combine with pre-anneal results, the age-hardened state, or the generic NIST curve.",
    )
    note = "Author fit evaluated at published temperatures. Linear interpolation between table entries. No extrapolation to the temperatures in the report title. "
    label = "95% measurement uncertainty from §4, excludes fitting and interpolation"
    return c, (
        _NBS.data(
            c,
            "k",
            _NBS_K,
            "W/(m*K)",
            "Table 7, p. 26, column 2",
            "steady-state temperature gradients, §4, Table 7 values calculated from fit",
            basis="published_fit",
            ts=_NBS_GRID,
            linear=True,
            uncertainties=tuple(
                v * 0.007 if 50 <= t <= 200 else None
                for t, v in zip(_NBS_GRID, _NBS_K, strict=True)
            ),
            uncertainty_kind=label,
            notes=note
            + "Authors report 0.70% measurement uncertainty from 50 to 200 K, increasing toward 1.5% at 4 K and 2.5% at 300 K. Only the constant interval is quantified here.",
        ),
        _NBS.data(
            c,
            "electrical_resistivity",
            _NBS_R,
            "nanoohm*m",
            "Table 7, p. 26, column 3",
            "simultaneous electrical and thermal characterization, §4, Table 7 values calculated from fit",
            basis="published_fit",
            ts=_NBS_GRID,
            linear=True,
            uncertainties=tuple(v * 0.0025 for v in _NBS_R),
            uncertainty_kind=label,
            notes=note + "Authors report 0.25% measurement uncertainty.",
        ),
        _NBS_SPECIMEN.data(
            c,
            "rho",
            8.2608,
            "g/cm^3",
            "§3, p. 3",
            "specimen density, method unspecified",
            ts=(20,),
            tu="degC",
            notes="Same annealed specimen. No temperature correction reported.",
        ),
    )
