"""Separate the Pintsuk interlaboratory campaign, ARCS extension and Georgia Tech series."""

from ._identity import cycle
from ._publication import Publication

PINTSUK = Publication(
    "pintsuk10",
    "G. Pintsuk et al. (2010), Interlaboratory Test on Thermophysical Properties of the ITER Grade Heat Sink Material Copper-Chromium-Zirconium. Int. J. Thermophys. 31, 2147–2158. Figure order and pages refer to the Max Planck repository manuscript.",
    "https://pure.mpg.de/rest/items/item_2140974/component/file_2140973/content",
    "3008fde45bae0c1a60fc9fc328947d40a5c262edf0d460cc0beff052e33f26a3",
    "Rounded numerical readings by OpenSolids. No right to redistribute the figures or manuscript is asserted.",
    "https://doi.org/10.1007/s10765-010-0857-y",
    "10.1007/s10765-010-0857-y",
)
GT = Publication(
    "gen3csp",
    "Georgia Tech, Thermophysical Properties Database of Gen3 CSP Materials. Inconel 625, Inconel625.xlsx. See also S. A. Brankovic (2024), Thermophysical and Molten Salt Corrosion Behavior of Structural Materials for Next-Generation Clean Energy Systems, pp. 64–65, Fig. 4.13.",
    "https://gen3csp.gatech.edu/inconel-alloy-625/",
    "aa4821bf2845333af590e9b384c781c46df18529e718a66adad65155a4df8b60",
    "Georgia Institute of Technology. Numerical facts in converted form. No open license for the workbook or database has been established.",
    "https://gen3csp.gatech.edu/",
)


def _bar(cold):
    label = "ARCS expansion" if cold else "interlaboratory means"
    return PINTSUK.condition(
        "arcs" if cold else "ic",
        "CuCrZr · Zollern forged bar · " + label,
        "CuCrZr",
        "forged",
        "solution_aged",
        "powder metallurgy, forged, solution annealed, water quenched and aged",
        composition="Cu–0.8Cr–0.08Zr, wt%",
        manufacturer="Zollern/Laucherthal",
        form="35 × 35 × 1000 mm bar",
        work_history="powder consolidation and forging",
        orientation="parallel to the bar deformation direction",
        grain_orientation="texture along z",
        steps=(cycle("solution", 970, 20 / 60, "water quench"), cycle("age", 475, 2)),
        variant=label,
        parameters=(("atmosphere", "inert"), ("dilatometer_heating", "≤ 5 °C/min")),
        details="Report §§2–3, Tables 1–2. Different laboratories and sample geometries. Results reflect a measurement campaign, including thermal cycling. Do not assume a particular batch response after service.",
        compatibility=(
            "Only ARCS measured the cryogenic extension. No join to the higher-temperature laboratory averages."
            if cold
            else "Same bar, orientation and specified interlaboratory protocol. Each author average keeps its own laboratory subset and method. Excludes the second AK campaign, literature inputs and the generic ITER recommendation. Independent rounded plot readings need not satisfy the transport relation exactly."
        ),
    )


def _expansion(c, ts, values, spread, where):
    # Technical CTE relative to 20 °C (manuscript §2.2). The dimensional
    # change is a direct product, not an integral of the interval mean.
    options = {
        "ts": ts,
        "tu": "degC",
        "reference_K": 293.15,
        "linear": True,
        "allowance": "Chart reading about ±2 °C and ±0.1 µm/(m·K)",
    }
    note = (
        "Technical coefficient relative to 20 °C per §2.2. Use only the plotted interval. "
        + (
            "ARCS cold measurements, no multi-laboratory average."
            if not spread
            else "Only 100–450 °C are described as reliably determined in §3.1. The 500 °C mark is excluded."
        )
    )
    yield PINTSUK.data(
        c,
        "alpha_mean",
        values,
        "micrometer/(m*K)",
        where,
        "push-rod dilatometry",
        basis="digitized",
        statistic="interlaboratory average" if spread else "ARCS measurement series",
        uncertainties=spread,
        uncertainty_kind="approximate interlaboratory standard deviation from chart"
        if spread
        else "",
        notes=note,
        **options,
    )
    strain = tuple(round(v * (t - 20), 6) for t, v in zip(ts, values, strict=True))
    yield PINTSUK.data(
        c,
        "eps_th",
        strain,
        "micrometer/m",
        where + ", §2.2",
        "secant_to_strain",
        basis="derived",
        statistic="mean expansion coefficient × (T − 293.15 K)",
        original_values=values,
        original_unit="micrometer/(m*K)",
        notes="Derived from digitized technical CTE. " + note,
        **options,
    )


def _copper():
    c = _bar(True)
    yield (
        c,
        tuple(
            _expansion(
                c,
                (-180, -150, -100, -50, 0),
                (14.1, 14.9, 15.4, 15.9, 16.4),
                None,
                "Fig. 3b, p. 15, ARCS diamonds below 20 °C, checked against Fig. 3a",
            )
        ),
    )
    c = _bar(False)
    data = list(
        _expansion(
            c,
            tuple(range(100, 451, 50)),
            (16.6, 17.1, 17.5, 17.7, 17.9, 18.1, 18.3, 18.5),
            (0.9, 0.6, 0.55, 0.55, 0.52, 0.57, 0.56, 0.57),
            "Fig. 3b, p. 15, average squares",
        )
    )
    series = (
        (
            "rho",
            "g/cm^3",
            "Fig. 4, p. 16",
            "RT density corrected for volumetric expansion",
            (8.877, 8.856, 8.830, 8.807, 8.784, 8.758, 8.733, 8.707, 8.682, 8.652),
            (0.035, 0.037, 0.038, 0.038, 0.041, 0.043, 0.044, 0.045, 0.047, 0.046),
            "±0.004 g/cm³",
            "Calculated at elevated temperature. The figure does not specify a confidence level for the bars.",
        ),
        (
            "cp",
            "J/(kg*K)",
            "Fig. 5, p. 17",
            "differential scanning calorimetry",
            (397, 403, 409, 415, 419, 423, 427, 431, 437, 441),
            (6.5, 7, 6.1, 6.1, 6.5, 6.6, 7.9, 8.3, 9.8, 9.9),
            "±1 J/(kg·K)",
            "Heating results, 50–500 °C per §3.2. Excludes the cycle-sensitive 5 mm LFA specimens.",
        ),
        (
            "diffusivity",
            "mm^2/s",
            "Fig. 8, p. 20, IC squares",
            "laser flash analysis",
            (102.0, 100.3, 98.3, 96.5, 92.4),
            (5.5, 5.7, 5.2, 6.4, 6.1),
            "±0.4 mm²/s",
            "IC campaign, first and second cycles. Sandblasted uncoated samples. Excludes AK and cycle-sensitive Plansee 5 mm specimens.",
        ),
        (
            "k",
            "W/(m*K)",
            "Fig. 9a, p. 21, IC squares",
            "diffusivity × density × specific heat, Eq. 1",
            (362, 365, 362, 361, 350),
            (15, 13, 14, 15, 16),
            "±2 W/(m·K)",
            "Author calculation, IC only. The paper reports about 7% difference between campaigns. Do not use the AK or ITER curves as an extension.",
        ),
    )
    for key, unit, where, method, v, u, precision, notes in series:
        kind = (
            "approximate standard deviation across laboratories from chart"
            if key in ("cp", "diffusivity")
            else "approximate plotted error bar half-width, confidence level unspecified"
        )
        step = 50 if len(v) == 10 else 100
        data.append(
            PINTSUK.data(
                c,
                key,
                v,
                unit,
                where,
                method,
                ts=tuple(range(step, 501, step)),
                tu="degC",
                linear=True,
                basis="digitized",
                statistic="interlaboratory campaign curve",
                uncertainties=u,
                uncertainty_kind=kind,
                allowance="Chart reading about ±2 °C and " + precision,
                notes=notes
                + " RT point omitted. Interpolation follows the same plotted series.",
            )
        )
    yield c, tuple(data)


# Sheet1 A2:G21. Temperatures in °C, then each value and its reported 95% uncertainty.
_GT = (
    (
        260,
        15.6090599650322,
        1.05109850983307,
        0.452253347195962,
        0.0276964726249057,
        4.08933333333333,
        0.150583436352687,
    ),
    (
        300,
        16.2125709594412,
        1.14580179042197,
        0.454907024737514,
        0.0297981451719431,
        4.22266666666667,
        0.166674630696992,
    ),
    (
        340,
        16.9412416346233,
        1.25799923620032,
        0.458347416162209,
        0.0321821825244782,
        4.37933333333333,
        0.179291607678435,
    ),
    (
        380,
        17.6544994265812,
        1.35310897180239,
        0.460944322367338,
        0.0340575673149031,
        4.538,
        0.182292539309614,
    ),
    (
        420,
        18.266383872999,
        1.46678649549389,
        0.463572074552653,
        0.0371994485155928,
        4.66866666666667,
        0.158637900242412,
    ),
    (
        460,
        18.8759704566054,
        1.59305085550658,
        0.46651843775408,
        0.0396849123657158,
        4.794,
        0.180040010876915,
    ),
    (
        500,
        19.5889581166845,
        1.72119307079571,
        0.469356238928798,
        0.0420879686657138,
        4.945,
        0.183120751141938,
    ),
    (
        540,
        20.0930937967557,
        1.91593059343704,
        0.468149905050699,
        0.046454877960248,
        5.08533333333333,
        0.184888662406496,
    ),
    (
        580,
        21.243176553741,
        2.12628777354917,
        0.485244659080736,
        0.0510092789202793,
        5.187,
        0.201994182204695,
    ),
    (
        620,
        24.4599616544626,
        2.19140782410634,
        0.544619090846791,
        0.0499682106589475,
        5.32133333333333,
        0.205232548070486,
    ),
    (
        660,
        25.8012285392685,
        2.51050143381879,
        0.554242629982364,
        0.0563016720605147,
        5.51566666666667,
        0.219639166351446,
    ),
    (
        700,
        26.4215859514762,
        2.69413878864522,
        0.549760521424314,
        0.0590788040700376,
        5.69433333333333,
        0.224551741268163,
    ),
    (
        740,
        26.5116503332711,
        2.87048089243243,
        0.550249468255449,
        0.0631645361625401,
        5.70866666666667,
        0.194681333238246,
    ),
    (
        780,
        25.9865360251452,
        2.63765466782028,
        0.562335345676658,
        0.0600929978610283,
        5.47533333333333,
        0.206744638345152,
    ),
    (
        820,
        25.6691412677424,
        2.30018302224362,
        0.559863922584152,
        0.0511043835802371,
        5.43233333333333,
        0.229643447157345,
    ),
    (
        860,
        26.2678877234933,
        3.05481291792005,
        0.557528328413067,
        0.0694536256480193,
        5.58233333333333,
        0.203561279816029,
    ),
    (
        900,
        27.0634216935638,
        3.3636488951141,
        0.55792249472859,
        0.0748891959752748,
        5.74733333333333,
        0.219296195189895,
    ),
    (
        940,
        27.3591605034492,
        3.68865647876181,
        0.556977095312968,
        0.0818546238188714,
        5.82,
        0.24598934911371,
    ),
    (
        980,
        27.7696502036539,
        4.05420484928064,
        0.551683922723821,
        0.088264136315578,
        5.964,
        0.262785275639415,
    ),
    (
        1000,
        28.0484737350894,
        4.20203925681142,
        0.549696015641797,
        0.0907309447428271,
        6.04566666666667,
        0.286807565773934,
    ),
)


def entries():
    yield from _copper()
    c = GT.condition(
        "in625",
        "IN625 · Georgia Tech · Gen3 CSP",
        "IN625",
        "unspecified",
        "unspecified",
        "specimen production and heat treatment unspecified",
        details="Measured under argon. Diffusivity uses 10 mm discs 2.44–2.49 mm thick. Heat capacity uses 117–118 mg samples. Features near 600 and 700 °C discussed in Brankovic Fig. 4.13. Do not assume a reversible thermal history.",
        compatibility="One published material-specific workbook. Authors combine LFA and calorimetry at the same setpoints. Their assumed constant density of 8440 kg/m³ is not a measurement. No extension to a specific manufacturing route.",
    )
    data = []
    temperatures, *columns = zip(*_GT, strict=True)
    for i, (key, unit, method, stat) in enumerate(
        (
            (
                "k",
                "W/(m*K)",
                "calculated using constant density 8.44 g/cm³",
                "calculated from reported means",
            ),
            (
                "cp",
                "J/(g*K)",
                "NETZSCH STA 449 F3 Jupiter, argon",
                "calorimetry average, at least three measurements, sampled on LFA grid",
            ),
            (
                "diffusivity",
                "mm^2/s",
                "NETZSCH LFA 467 HT HyperFlash, argon",
                "average of at least three measurements",
            ),
        )
    ):
        letters = ("B2:C21", "D2:E21", "F2:G21")[i]
        data.append(
            GT.data(
                c,
                key,
                columns[2 * i],
                unit,
                "Inconel625.xlsx, Sheet1!A2:A21 and " + letters,
                method,
                ts=temperatures,
                tu="degC",
                basis=("derived", "resampled", "measured")[i],
                statistic=stat,
                uncertainties=columns[2 * i + 1],
                uncertainty_kind="reported measurement uncertainty at 95% confidence, in property units",
                notes="Only workbook setpoints. " + c.details + " " + c.compatibility,
            )
        )
    yield c, tuple(data)
