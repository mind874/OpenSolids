"""Aluminum profile recipes. Unmodified 6061 and particulate-modified RAM2 never share a fit."""

from dataclasses import replace

from .. import observations
from ._series import (
    Source,
    celsius,
    nominal,
    observed,
    proxy,
    reference,
    table,
    tensile_mean,
)

# These are finite-element model inputs. The k column in Hu et al. has no unit.
_HU = Source(
    "hu-6061-t6",
    "6061-T6",
    "conventional",
    "T6 aluminum frame model",
    "https://doi.org/10.3390/ma17051039",
    "Hu et al. (2024), Table 2",
    "Inputs to a welding model. No uncertainty or temper retention model. "
    "The expansion input has no stated tangent or interval definition.",
)
_RONG = Source(
    "rong-6061",
    "6061",
    "conventional",
    "6061 plate model, temper unspecified",
    "https://doi.org/10.3390/cryst11020205",
    "Rong, Huang and Wang (2021), §2, Table 2",
    "Published inputs to a laser welding simulation. Temperature here means model temperature. "
    "These are generic 6061 values without a service exposure history.",
)
_DAO = Source(
    "dao-t6511",
    "6061-T6511",
    "conventional",
    "6061-T6511 compression and indentation study",
    "https://web.mit.edu/durint/PDF/Dao_et_alFR.pdf#page=11",
    "Dao et al., Acta Materialia 49 (2001), p. 3909, Table 3",
    "Compression-based elastic modulus. Poisson ratio is a forward model parameter. "
    "Assumed near room temperature for estimates because no test setpoint is given.",
)
_KAISER = Source(
    "kaiser-6061",
    "6061",
    "stock",
    "6061 rod and bar, temper unspecified for expansion",
    "https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1025/Kaiser_Aluminum_6061_Rod_and_Bar.pdf#page=2",
    "Kaiser Aluminum, Alloy 6061 rod and bar, p. 2, typical physical properties",
    "Interval coefficient from 20 to 100 °C across the alloy. No instantaneous slope.",
)
_YILMAZ = Source(
    "yilmaz-6061",
    "6061-T6",
    "LPBF",
    "T6, 530 °C for 1 h, water quench, 170 °C for 6 h, air cooled",
    "https://doi.org/10.1016/j.msea.2025.149574",
    "Yilmaz et al. (2026), §§2.1–2.3, Tables 1–2",
    "Archimedes density, five porous coupons, five repeats each. Reported ±0.07 g/cm³, type unspecified. "
    "Valimet powder, EOS M290, 150 W, 600 mm/s, 40 µm layers. "
    "Ambient use is an assumption. The test temperature was unspecified.",
)
_RAM = Source(
    "wsu-ram2-t62",
    "A6061-RAM2",
    "LPBF",
    "EOS M290, HIP + T62, one specimen",
    "https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21",
    "Washington State University, HuLC 2025, Appendix B, p. 21, Table 1 reproducing Elementum 3D Table 11.1",
    "Supplier data reported through a secondary source. DSC heat capacity, laser-flash diffusivity "
    "and calculated conductivity. Direction, density and uncertainty are unavailable. "
    "Keep the reported conductivity independent of any assumed density.",
)
_ROSITO = Source(
    "rosito-ram2",
    "A6061-RAM2",
    "LPBF",
    "As built, horizontal, Concept Laser Mlab Cusing R",
    "https://doi.org/10.3390/met13061128",
    "Rosito et al. (2023), §§2.2–2.3, 3.3, Tables 1 and 3, Fig. 4",
    "Tensile test on six horizontal bars at 0.008/s. Reported ±6 GPa, type unspecified. "
    "Ambient temperature assumed. Reaction of the powder additions was incomplete. "
    "Table 1 lists 635 mm/s. The stated 90 W, 15 µm layers and 100 µm hatch at "
    "90 J/mm³ imply about 667 mm/s via Eq. 1. Scan speed needs confirmation.",
)
_ROSITO_CUBE = replace(
    _ROSITO,
    condition="As built, polished cubes, Concept Laser Mlab Cusing R, 90 W and 90 J/mm³",
    test_method="pycnometry",
    notes="Digitized Fig. 4, blue triangle at 90 J/mm³. Approx. 2.707 g/cm³. "
    "Reading tolerance 0.001 g/cm³ describes chart precision only. The authors cross-checked "
    "with Archimedes measurements but could not establish effective bulk density or porosity. "
    "Temperature unstated. The listed scan speed conflicts with Eq. 1.",
)
_RAM_T6 = Source(
    "e3d-ram2-t6",
    "A6061-RAM2",
    "LPBF",
    "Elementum 3D A6061-RAM2, T6",
    "https://www.elementum3d.com/wp-content/uploads/2024/10/MKT-EXT-00466-A6061-RAM2-Web-Data-Sheet.pdf",
    "Elementum 3D, MKT-EXT-00466 Rev A, pp. 1–2, properties and notes 4–6",
    "Modified alloy with 2% RAM additions. Supplier typicals without a stated test temperature. "
    "Ultrasonic modulus per ASTM E494-15 with ±0.70 GPa of unspecified type. "
    "Conductivity by transient plane source. The ASTM E228 expansion interval is unspecified. "
    "The 2.74 g/cm³ maximum is theoretical. No measured bulk density is assigned to this T6 profile.",
)
_WU = Source(
    "wu-alsi10mg",
    "AlSi10Mg",
    "simulation",
    "AlSi10Mg model for selective laser melting",
    "https://doi.org/10.3390/cryst12091309",
    "Wu et al. (2022), Tables 2–3",
    "Finite-element inputs. The static model uses one Poisson ratio throughout the table. "
    "No direction or test specimen is established. Expansion convention unspecified.",
)
_EOS = Source(
    "eos-alsi10mg",
    "AlSi10Mg",
    "LPBF",
    "EOS AlSi10Mg product data",
    "https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf",
    "EOS Aluminium AlSi10Mg, thermal conductivity and coefficient of thermal expansion tables",
    "Conductivity is the vertical as-manufactured typical without a test temperature. "
    "Expansion uses ASTM E228 intervals starting at 25 °C. Treatment for expansion is unspecified.",
)


def _generic():
    t = celsius(20, 93.3, 204.4, 260, 371, 482.2)
    return (
        table(_RONG, "k", "W/(m*K)", t, (162, 177, 192, 201, 217, 226), origin="model"),
        table(
            _RONG,
            "rho",
            "kg/m^3",
            t,
            (2700, 2685, 2657, 2657, 2630, 2602),
            origin="model",
        ),
        table(
            _KAISER,
            "alpha_mean",
            "ppm/K",
            celsius(100),
            (23.6,),
            origin="typical",
            reference_K=293.15,
        ),
    )


def _t6():
    t = celsius(20, 100, 200, 300, 400, 500)
    return (
        *(
            reference(
                "al-6061-t6",
                key,
                note="NIST T6 fit, manufacturing route unspecified. "
                "Thermal strain is relative to 293 K.",
            )
            for key in ("k", "cp", "E", "eps_th")
        ),
        table(
            _HU,
            "E",
            "MPa",
            t,
            (66700, 60800, 54400, 43100, 36000, 30000),
            origin="model",
        ),
        table(
            _HU, "cp", "J/(kg*K)", t, (900, 921, 1010, 1050, 1090, 1130), origin="model"
        ),
        table(
            _HU,
            "nu",
            "1",
            t,
            (0.334, 0.339, 0.344, 0.349, 0.356, 0.363),
            origin="model",
        ),
        table(
            _HU,
            "alpha_model",
            "ppm/K",
            t,
            (22.3, 22.8, 24.7, 25.5, 26.7, 27.0),
            origin="model",
        ),
    )


def t6():
    return (
        *_t6(),
        *proxy(
            "Generic rod, bar or plate data without a verified temper.", *_generic()
        ),
    )


def t6511():
    t = celsius(20, 93.3, 204.4, 260, 371, 482.2)
    return (
        nominal(_DAO, "E", "GPa", 66.8, origin="compression"),
        nominal(_DAO, "nu", "1", 0.33, origin="model"),
        *proxy(
            "Temper unspecified. These generic 6061 data do not establish T6511 behavior.",
            *_generic(),
            table(
                _RONG,
                "cp",
                "J/(kg*K)",
                t,
                (945, 978, 1028, 1052, 1104, 1136),
                origin="model",
            ),
            table(
                _RONG,
                "E",
                "GPa",
                t,
                (68.54, 66.19, 59.16, 53.99, 40.34, 20.2),
                origin="model",
            ),
            table(
                _RONG,
                "alpha_model",
                "ppm/K",
                t,
                (23.45, 24.61, 26.60, 27.56, 29.57, 31.71),
                origin="model",
            ),
        ),
    )


def printed_6061():
    return (
        nominal(_YILMAZ, "rho", "g/cm^3", 2.60, origin="study"),
        *proxy(
            "T6 reference or model. Printing, porosity, direction and temper changes are unresolved.",
            *_t6(),
        ),
        *proxy(
            "Generic conventional 6061 without AM process or temper control.",
            *_generic(),
        ),
    )


def ram2_t6():
    return (
        nominal(_RAM_T6, "k", "W/(m*K)", 162),
        nominal(_RAM_T6, "E_dynamic", "GPa", 76),
        *proxy(
            "T6 supplier expansion input only. No reference temperature, interval or tangent is specified.",
            nominal(_RAM_T6, "alpha_model", "ppm/K", 22.4),
        ),
    )


def ram2_hip():
    t = celsius(25, 40, 60, 80, 100, 120, 140, 160, 180)
    return (
        table(
            _RAM,
            "k",
            "W/(m*K)",
            t,
            (188, 204, 204, 200, 208, 206, 218, 217, 218),
            origin="secondary",
        ),
        table(
            _RAM,
            "cp",
            "J/(g*K)",
            t,
            (1.05, 1.14, 1.15, 1.13, 1.17, 1.17, 1.22, 1.22, 1.23),
            origin="secondary",
        ),
        table(
            _RAM,
            "diffusivity",
            "mm^2/s",
            t,
            (66.2, 66.5, 66.8, 67.3, 67.4, 67.6, 67.7, 67.8, 67.8),
            origin="secondary",
        ),
    )


def _cryogenic(code):
    """Point estimates from two independent studies. Their direction labels remain separate."""
    return proxy(
        "An in-layer or xy result from printed metal with unspecified process and treatment.",
        tensile_mean(
            observations.cryogenic,
            f"aa-adams-{code}-xy",
            20,
            count=5,
            label="Printed, XY in layer, liquid hydrogen at 20 K",
            locator="Adams, Rinauro and Leachman (2024), Tables 1 and 4, XY",
            note="Mean of five tensile slopes. The authors used a modified ASTM D638 type V geometry. "
            "No interpolation to warmer tests or transfer to the perpendicular direction.",
        ),
        observed(
            observations.cryogenic,
            (f"aa-shenton-{code}-xy",),
            "eps_th",
            (77.0,),
            "Printed, xy, liquid nitrogen at 77 K",
            "Shenton, Reising and Leachman (2024), Table 2. Axial contraction relative to 293 K. "
            "The z result has its own record. The related conductivity fits remain on hold.",
        ),
    )


def ram2_as_built():
    return (
        nominal(_ROSITO, "E", "GPa", 73, origin="study"),
        *proxy(
            "Room estimate from cube pycnometry. Effective bulk density and porosity remain unresolved.",
            nominal(_ROSITO_CUBE, "rho", "g/cm^3", 2.707, origin="digitized"),
        ),
    )


def ram2():
    return (*ram2_hip(), *ram2_t6(), *ram2_as_built(), *_cryogenic("ram"))


def alsi():
    def flash(key):
        return observed(
            observations.thermal,
            ("lc-akwaboa-7",),
            key,
            celsius(100, 200, 300, 400),
            "As fabricated, 100 W, 0.2 m/s, 30 µm layers, direction unknown",
            "Akwaboa et al., Fig. 2, setting 7. Digitized heat capacity, diffusivity and derived "
            "conductivity using room-temperature density. Reading tolerances are not specimen scatter.",
        )

    t = celsius(20, 100, 200, 300, 400)
    return (
        flash("k"),
        flash("cp"),
        flash("diffusivity"),
        *_cryogenic("si"),
        nominal(_EOS, "k", "W/(m*K)", 100),
        observed(
            observations.thermal,
            ("lc-akwaboa-7",),
            "rho",
            (),
            "100 W, 0.2 m/s, 30 µm layers",
            "Akwaboa et al., Table 3, setting 7. RT helium pycnometry. "
            "Open porosity may affect the result.",
            room=True,
            rt=True,
        ),
        table(
            _EOS,
            "alpha_mean",
            "ppm/K",
            celsius(100, 200, 300),
            (20, 22, 27),
            origin="typical",
            reference_K=298.15,
        ),
        observed(
            observations.experimental,
            ("lc-lehmhus-0",),
            "E",
            (),
            "Stress relieved, 0° polar from Z",
            "Reported room-temperature tensile modulus. "
            "The test label supplies no absolute temperature.",
            room=True,
            rt=True,
        ),
        *(
            reference("alsi10mg-lpbf-sr-0deg", key)
            for key in ("E", "sigma_y", "sigma_uts")
        ),
        *proxy(
            "Numerical input for an SLM model. The selected printed condition has no matching value.",
            table(_WU, "k", "W/(m*K)", t, (147, 155, 159, 159, 155), origin="model"),
            table(_WU, "cp", "J/(kg*K)", t, (739, 755, 797, 838, 922), origin="model"),
            table(_WU, "E", "GPa", t, (69, 67, 62, 53, 41), origin="model"),
            table(_WU, "nu", "1", (t[0], t[-1]), (0.33, 0.33), origin="constant_model"),
            table(
                _WU,
                "alpha_model",
                "ppm/K",
                t,
                (21.7, 22.5, 23.5, 23.3, 25.5),
                origin="model",
            ),
        ),
    )
