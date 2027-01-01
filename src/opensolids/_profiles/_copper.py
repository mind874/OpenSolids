"""Copper recipes. No crossover between the two UNS grades or the two GRCop chemistries."""

from dataclasses import replace

from .. import observations
from . import _cryo, _handbook
from ._series import Source, celsius, nominal, observed, panel, proxy, reference, table

_AURUBIS = Source(
    "aurubis-c18150",
    "CuCrZr",
    "stock",
    "PNA 372 / C18150, rolled stock",
    "https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1",
    "Aurubis, PNA 372, EN 2026 01, p. 1, physical properties",
    "Specific heat listed at 20 °C. No numerical temperature for modulus, density or conductivity. "
    "Conductivity applies to soft material. Expansion is an interval mean.",
)
_VELO = Source(
    "velo3d-42",
    "GRCop-42",
    "LPBF",
    "Sapphire system, 50 µm layers",
    "https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf#page=2",
    "Velo3D GRCop-42 Copper, p. 2, density",
    "Nominal printed density. The supplier leaves the density method, temperature and HIP state unspecified.",
)


_LINER = Source(
    "ferraiuolo-c18150",
    "CuCrZr",
    "simulation",
    "Precipitation-hardened C18150 liner model",
    "https://doi.org/10.3390/met13030470",
    "Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5",
    "Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. "
    "The thermal expansion definition and reference temperature are unspecified.",
)


def _liner_inputs():
    thermal = (300.0, 600.0, 900.0)
    elastic = (300.0, 500.0, 700.0, 900.0)
    return (
        table(_LINER, "k", "W/(m*K)", thermal, (320, 290, 255), origin="model"),
        table(_LINER, "cp", "J/(kg*K)", thermal, (390, 390, 400), origin="model"),
        table(
            _LINER,
            "rho",
            "kg/m^3",
            thermal,
            (8933, 8933, 8933),
            origin="constant_model",
        ),
        table(
            _LINER, "alpha_model", "ppm/K", thermal, (15.7, 17.9, 18.7), origin="model"
        ),
        table(_LINER, "E", "GPa", elastic, (130, 106, 87, 44), origin="model"),
        table(
            _LINER,
            "nu",
            "1",
            elastic,
            (0.30, 0.30, 0.30, 0.30),
            origin="constant_model",
        ),
    )


def _rolled_cucrzr():
    return (
        nominal(_AURUBIS, "k", "W/(m*K)", 323),
        table(
            _AURUBIS,
            "cp",
            "kJ/(kg*K)",
            celsius(20),
            (0.383,),
            origin="typical",
            room=True,
        ),
        nominal(_AURUBIS, "rho", "g/cm^3", 8.94),
        nominal(_AURUBIS, "E", "GPa", 117),
        table(
            _AURUBIS,
            "alpha_mean",
            "ppm/K",
            celsius(300),
            (17.1,),
            origin="typical",
            reference_K=293.15,
        ),
    )


def stock_cucrzr():
    return (
        *_rolled_cucrzr(),
        *_cryo.copper_conductivity(),
        *_cryo.copper_mechanical(),
        *proxy("C18150 model input with unspecified product form.", *_liner_inputs()),
    )


def lpbf_cucrzr(code):
    return _cryo.printed_copper(code)


def cucrzr():
    def aged(key, temps):
        return observed(
            observations.cucrzr,
            ("lc-xie-thermal",),
            key,
            celsius(*temps),
            "Direct aged at 500 °C for 1 h under nitrogen, furnace cooled",
            "Xie et al., Fig. 2. XOY discs, heat-flow direction unreported. "
            "Interior points include digitized readings. This is a separate treatment from the conductivity series.",
            room=key == "diffusivity",
        )

    return (
        reference(
            "cucrzr-lpbf-bhandari",
            "k",
            room=True,
            note="C18150, general solution treatment, calculated conductivity. "
            "Other aging schedules have separate reference points.",
        ),
        *lpbf_cucrzr("da"),
        *proxy(
            "Conventional rolled CuCrZr. No matching printed microstructure or process.",
            *_cryo.copper_conductivity(),
        ),
        aged("cp", (100, 300, 500, 700, 900)),
        aged("diffusivity", (25, 100, 300, 500, 700, 900)),
        *proxy(
            "Stock CuCrZr. Printing and aging history unresolved.",
            *(s for s in _rolled_cucrzr() if s.key != "k"),
        ),
        *proxy(
            "C18150 model input. The source does not specify a printed condition.",
            *(s for s in _liner_inputs() if s.key != "k"),
        ),
    )


def grcop(grade: int):
    small = grade == 42
    count = 7 if small else 2
    alloy = f"GRCop-{grade}"
    numbers = (1, 4, 5, 7) if small else (1, 2)
    specific = Source(
        f"chen-{grade}",
        alloy,
        "calculated",
        "Alloy composition mixture rule",
        "https://doi.org/10.1016/j.mtcomm.2023.106665",
        "Chen et al. (2023), p. 6, §3.3, Eq. 6 and Table 3",
        "Mass-fraction mixture of elemental heat capacities. Independent of build and HIP condition. "
        "The authors report contamination concerns with the experimental heat capacity.",
    )
    cp = (
        (0.384, 0.394, 0.406, 0.416, 0.424, 0.431, 0.439, 0.449)
        if small
        else (0.383, 0.393, 0.405, 0.415, 0.423, 0.431, 0.439, 0.449)
    )
    return (
        panel(
            tuple(f"grcop-{grade}-{i}-lpbf-bhandari" for i in range(1, count + 1)),
            f"LPBF series 1–{count}, general HIP procedure",
            f"Equal-weight mean across {count} numbered Bhandari conductivity series at each shared temperature. "
            "Individual treatments and statistical independence are unconfirmed.",
        ),
        *proxy(
            "Calculated alloy heat capacity with no print-specific correction.",
            table(
                specific,
                "cp",
                "J/(g*K)",
                celsius(25, 100, 200, 300, 400, 500, 600, 700),
                cp,
                origin="calculated",
                room=True,
            ),
        ),
        observed(
            observations.expansion,
            tuple(f"sx-{grade}-{i}" for i in numbers),
            "alpha_mean",
            celsius(*range(100, 851, 50)),
            f"Thermally cycled LPBF, labels {', '.join(map(str, numbers))}",
            "Chen et al., Appendix A. Mean across selected specimens after cycle 1 was excluded. "
            "Secant from 20 °C, prior treatment unknown. Local slopes stay held.",
        ),
        *(
            _grcop42_only()
            if small
            else proxy(
                "GRCop-84 at theoretical density. Actual porosity, thermal history and orientation unresolved.",
                *_handbook.series("GRCop-84"),
            )
        ),
        observed(
            observations.thermomechanical,
            tuple(f"tm-lpbf-{grade}-{i}" for i in ((6, 7, 8) if small else (1, 2))),
            "diffusivity",
            celsius(25, 100, 200, 300, 400, 500, 600, 700),
            f"LPBF after HIP, blocks {'6, 7, 8' if small else '1, 2'}",
            "Chen et al., Fig. 3. Equal mean of selected resolvable xenon-flash series. "
            "Digitized to 0.1 mm²/s with a ±0.4 mm²/s reading allowance per marker. "
            "The conductivity panel uses a different selection."
            if small
            else "Chen et al., Fig. 3b. Equal mean of both xenon-flash series. "
            "Digitized to 0.1 mm²/s with a ±0.4 mm²/s reading allowance per marker.",
            room=True,
        ),
        observed(
            observations.thermomechanical,
            tuple(f"sx-{grade}-{i}" for i in numbers),
            "eps_th",
            celsius(*range(100, 851, 50)),
            f"Thermally cycled LPBF, labels {', '.join(map(str, numbers))}",
            "Chen et al., Appendix A. Derived from the mean expansion coefficients for cycles 2 and 3. "
            "Interpolate the secant then multiply by the interval from 20 °C. Prior treatment unknown.",
        ),
    )


def _grcop42_only():
    return (
        nominal(_VELO, "rho", "g/cm^3", 8.79),
        reference("grcop-42-lpbf-ht-k", "k"),
        *(reference("grcop-42-lpbf-ht-elastic", key, room=True) for key in ("E", "nu")),
        *(
            reference("grcop-42-lpbf-ht-tensile", key)
            for key in ("sigma_y", "sigma_uts")
        ),
    )


def _etp_inputs():
    # Su et al., §2.2. This describes a numerical material card for Cu-ETP.
    # No yield values are transferred. No specific UNS heat is established.
    src = Source(
        "su-etp",
        "Cu-ETP",
        "simulation",
        "Electrolytic tough pitch copper model for ultrasonic welding",
        "https://doi.org/10.3390/met11010061",
        "Su et al. (2021), §2.2 and Table 4, p. 5, after Li et al. [23]",
        "The experiment used 0.3 mm sheet. These parameters are finite-element inputs. "
        "Density and Poisson ratio are constant in the model. Expansion convention unspecified. "
        "The simulated strength column is excluded.",
    )
    t = celsius(20, 100, 200, 300, 400, 500, 600)
    return proxy(
        "Cu-ETP welding model. The source does not verify a specific C11000 composition, heat or temper.",
        table(
            src, "k", "W/(m*K)", t, (390, 382, 371, 352, 348, 343, 339), origin="model"
        ),
        table(
            src,
            "cp",
            "J/(kg*K)",
            t,
            (385.2, 406, 406, 410, 412, 416, 418),
            origin="model",
        ),
        table(
            src, "rho", "kg/m^3", (t[0], t[-1]), (8969, 8969), origin="constant_model"
        ),
        table(src, "E", "GPa", t, (109, 105, 102, 98, 92, 90, 87), origin="model"),
        table(src, "nu", "1", (t[0], t[-1]), (0.35, 0.35), origin="constant_model"),
        table(
            src,
            "alpha_model",
            "ppm/K",
            t,
            (16.4, 16.8, 17.2, 17.5, 17.9, 17.9, 18.1),
            origin="model",
        ),
    )


def copper(grade: str):
    pure = grade == "C10100"
    source = Source(
        "cda-" + grade.lower(),
        grade,
        "wrought",
        ("Oxygen-free electronic (OFE)" if pure else "Electrolytic tough pitch (ETP)")
        + " copper, temper unspecified",
        "https://alloys.copper.org/alloy/" + grade,
        f"Copper Development Association, {grade}, physical properties",
        "Thermal and density rows at 68 °F. Modulus has no stated temperature. "
        "International Table Btu assumed. Expansion intervals start at 68 °F."
        + ("" if pure else " Density uses the midpoint of 0.321–0.323 lb/in³."),
    )
    return (
        table(
            source,
            "k",
            "Btu_it/(ft*h*delta_degF)",
            celsius(20),
            (226,),
            origin="typical",
            room=True,
        ),
        table(
            source,
            "cp",
            "Btu_it/(lb*delta_degF)",
            celsius(20),
            (0.092,),
            origin="typical",
            room=True,
        ),
        table(
            source,
            "rho",
            "lb/in^3",
            celsius(20),
            (0.323 if pure else 0.322,),
            origin="typical",
            room=True,
        ),
        nominal(source, "E", "ksi", 17000),
        *(
            (
                *proxy(
                    "Calculated from typical moduli. Isotropy and compatible test conditions are assumptions.",
                    nominal(
                        replace(
                            source,
                            notes="E = 17,000 ksi, G = 6,400 ksi. The estimate E/(2G) − 1 is rounded to two decimals. No test temperature supplied.",
                        ),
                        "nu",
                        "1",
                        round(17000 / (2 * 6400) - 1, 2),
                        origin="calculated",
                    ),
                ),
                reference(
                    "c101-annealed-krishna",
                    "k",
                    note="Annealed C10100 comparison discs. A coarse linear estimate uses only two endpoints, 300 and 873 K. The paper’s alloy regression belongs to a different material.",
                ),
                *_srm736(),
                *proxy(
                    "The NIST OFHC fit covers both C10100 and C10200. No temper, route or individual heat is identified.",
                    reference(
                        "ofhc",
                        "cp",
                        note="Specific heat only. The listed fit errors relative to data are 10% below 15 K and 5% at and above 15 K. "
                        "The separate conductivity fits require an explicit residual resistivity ratio.",
                    ),
                ),
            )
            if pure
            else _etp_inputs()
        ),
        table(
            source,
            "alpha_mean",
            "ppm/delta_degF",
            celsius(100, 200, 300),
            (9.4, 9.6, 9.8),
            origin="typical",
            reference_K=293.15,
        ),
    )


def _srm736():
    # Independently tabulated fits. Do not differentiate the rounded strain column.
    src = Source(
        "nist-srm736",
        "SRM 736",
        "wrought",
        "Copper rod annealed at 811 K, R273/R4 = 62.53",
        "https://tsapps.nist.gov/srmext/certificates/archives/736.pdf",
        "R. K. Kirby and T. A. Hahn, NIST SRM 736 certificate, 7 October 1990, pp. 1–2",
        "Revised curve fit for five specimens by Fizeau interferometry. Both strain and slope are "
        "normalized by length at 293 K. The two printed columns are interpolated independently. "
        "The compilation estimates composition from the resistance ratio.",
    )
    T = (
        20.0,
        30.0,
        40.0,
        50.0,
        60.0,
        70.0,
        80.0,
        90.0,
        100.0,
        110.0,
        120.0,
        130.0,
        140.0,
        150.0,
        160.0,
        180.0,
        200.0,
        220.0,
        240.0,
        260.0,
        280.0,
        293.0,
        300.0,
        *map(float, range(320, 801, 20)),
    )
    strain = (
        -3250,
        -3245,
        -3229,
        -3198,
        -3151,
        -3089,
        -3012,
        -2923,
        -2823,
        -2714,
        -2597,
        -2474,
        -2344,
        -2210,
        -2072,
        -1785,
        -1487,
        -1180,
        -865,
        -543,
        -215,
        0,
        117,
        453,
        793,
        1135,
        1481,
        1831,
        2183,
        2538,
        2896,
        3256,
        3620,
        3986,
        4356,
        4728,
        5102,
        5480,
        5860,
        6244,
        6630,
        7019,
        7411,
        7807,
        8205,
        8607,
        9012,
        9420,
    )
    slope = (
        0.27,
        0.98,
        2.29,
        3.87,
        5.48,
        6.98,
        8.30,
        9.46,
        10.46,
        11.32,
        12.05,
        12.67,
        13.20,
        13.64,
        14.01,
        14.63,
        15.14,
        15.57,
        15.94,
        16.24,
        16.50,
        16.64,
        16.71,
        16.90,
        17.07,
        17.22,
        17.38,
        17.53,
        17.68,
        17.82,
        17.97,
        18.11,
        18.25,
        18.39,
        18.53,
        18.67,
        18.81,
        18.95,
        19.09,
        19.24,
        19.38,
        19.53,
        19.69,
        19.84,
        20.00,
        20.16,
        20.33,
        20.51,
    )
    return proxy(
        "NIST Monograph 177, Table 7.8, ref. 71 assigns C10100. The SRM certificate itself gives no UNS grade.",
        table(
            src, "eps_th", "ppm", T, strain, origin="tabulated_fit", reference_K=293.0
        ),
        table(
            src, "alpha", "ppm/K", T, slope, origin="tabulated_fit", reference_K=293.0
        ),
    )
