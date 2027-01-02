"""Selected NASA SNP-HDBK-0008 Rev. 3.1 fits for estimates, in the printed units.

Only fitted thermophysical and elastic properties are used. Never evaluate an
expression from a string. The descriptions below document the fixed evaluators.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from ..validation import DataIntegrityError
from ._series import Series, Source

_URL = "https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf"


@dataclass(frozen=True, slots=True)
class _Fit:
    pages: str
    unit: str
    limits: tuple[float, float]
    coefficients: tuple[float, ...]
    formula: str
    note: str = ""
    breakpoints_K: tuple[float, ...] = ()

    def source(self, grade):
        code = "718" if grade == "IN718" else "84"
        location = "pp." if "," in self.pages else "p."
        return Source(
            f"snp-{code}",
            grade,
            "unspecified",
            "Handbook fit at 100% theoretical density, product and treatment unresolved",
            _URL + "#page=" + self.pages.split(",")[0],
            f"Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF {location} {self.pages}",
            ("No porosity or build correction. " + self.note).strip()
            + "\nT is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. "
            + self.formula,
            "Published engineering fit",
        )


# Closed subsets of the published domains. The source lists E and nu at
# 84 K despite an open lower limit. The 1150 K cp table disagrees with its fit.
_FITS = MappingProxyType(
    {
        ("IN718", "k"): _Fit(
            "81",
            "W/(m*K)",
            (115, 1367),
            (6.290, 16.05, 0.1944, -0.008603),
            "P(x) with the first three coefficients, plus the fourth divided by x².",
            "Only the upper branch is used. ",
        ),
        ("IN718", "cp"): _Fit(
            "87",
            "J/(g*K)",
            (5, 1100),
            (3.356e-5, -3.836e-3, 0.2230, 0.3441, 9.237e-3, -0.1071),
            "P(x) with the first four coefficients divided by (c[4] + c[5] x + x²), indexed from zero.",
            "The 1150 K boundary disagrees with the table. Stop at the last matching point. ",
        ),
        ("IN718", "rho"): _Fit(
            "79, 83",
            "kg/m^3",
            (5, 1500),
            (8220, -0.2477, 0.03602, 3.907, -4.015, -0.2537, 0.5934, 0.9545, -0.1713),
            "The first coefficient divided by (1 + P(x)/100)³. Use the next four coefficients for T ≤ 294 K and the last four above.",
            "Calculated from the expansion fit. The branches differ slightly at 294 K. "
            "Stop at the last tabulated point below the melting onset on PDF page 77. ",
            (294.0,),
        ),
        ("IN718", "E"): _Fit(
            "91",
            "GPa",
            (100, 1367),
            (223.8, -95.22, 98.49, -69.59),
            "P(x).",
            "Young’s modulus compiled from multiple references. Test modes are not resolved. ",
        ),
        ("IN718", "nu"): _Fit(
            "95",
            "1",
            (100, 1367),
            (0.2236, 0.5184, -1.286, 1.197, -0.3448),
            "P(x).",
            "Compiled Poisson ratio. Test modes are not resolved. ",
        ),
        ("GRCop-84", "k"): _Fit(
            "230",
            "W/(m*K)",
            (80, 1173),
            (6893, -3466, 599.5, -34.18),
            "P(ln(T)).",
        ),
        ("GRCop-84", "cp"): _Fit(
            "236",
            "J/(g*K)",
            (293, 1173),
            (0.2539, 0.6563, -0.8903, 0.4292),
            "P(x).",
        ),
        ("GRCop-84", "rho"): _Fit(
            "228, 232",
            "kg/m^3",
            (70, 1273),
            (8620, -0.3287, 2.265e-4, 1.285),
            "c[0] divided by (1 + (c[1] + c[2] T^c[3])/100)³, indexed from zero.",
            "Calculated from the expansion fit. ",
        ),
    }
)


# The 0.8.0 archive keeps its original eight domains above. Current condition
# handles use two nonoverlapping conductivity branches and the printed 1367 K
# point. Both branch inequalities exclude 115 K. The limiting values disagree.
_K_DESCRIPTION = (
    "Two separate fits. P(x) of degree four on 5–100 K. On 150–1350 K, "
    "P(x) with the first three coefficients, plus the fourth divided by x². "
    "The 1367 K value is a separate point from the printed table."
)
_K_NOTE = "Open 115 K boundary, no bridge between the last cold and first warm table entries. "
_COLD = _Fit(
    "81",
    "W/(m*K)",
    (5, 100),
    (-0.4293, 169.9, -1546, 7385, -13900),
    _K_DESCRIPTION,
    _K_NOTE,
)
_WARM = _Fit(
    "81",
    "W/(m*K)",
    (150, 1350),
    (6.29, 16.05, 0.1944, -0.008603),
    _K_DESCRIPTION,
    _K_NOTE,
)
_EXTRA = MappingProxyType(
    {
        ("IN718", "G_unspecified"): _Fit(
            "93",
            "GPa",
            (100, 1367),
            (88.94, -49.19, 56.78, -36.17),
            "P(x).",
            "Compilation of references 2, 4, 7, 8 and 13. Static or dynamic test mode unresolved. ",
        ),
        ("IN718", "electrical_resistivity"): _Fit(
            "89",
            "microohm*m",
            (5, 1500),
            (1.048, 0.4527, -0.1735),
            "P(x).",
            "Stop before the 1533 K melting temperature given in the handbook summary. ",
        ),
        ("GRCop-84", "electrical_resistivity"): _Fit(
            "238",
            "microohm*cm",
            (20, 500),
            (0.442, -12.7, 326, -2610, 11200, -19800, -0.0717, 8.57),
            "P(x) with the first six coefficients through 150 K, then P(x) with the remaining two.",
            "The table is in µΩ·m. The equations use µΩ·cm and have different limits at 150 K. ",
            (150.0,),
        ),
    }
)


def current(grade, original):
    """Extend the same theoretical-density correlation set without changing replay."""
    for s in original:
        if grade != "IN718" or s.key != "k":
            yield s
            continue
        for f in (_COLD, _WARM):
            yield Series(
                f.source(grade),
                "k",
                f.unit,
                f.limits,
                (),
                "handbook",
                coefficients=f.coefficients,
            )
        yield Series(
            _WARM.source(grade),
            "k",
            _WARM.unit,
            (1367,),
            (28.59,),
            "literature_points",
            original_temperatures=((1367, "K"),),
            input_basis=("published_handbook_point",),
        )
    for (g, key), fit in _EXTRA.items():
        if g == grade:
            yield Series(
                fit.source(g),
                key,
                fit.unit,
                fit.limits,
                (),
                "handbook",
                coefficients=fit.coefficients,
                breakpoints_K=fit.breakpoints_K,
            )


def series(grade: str) -> tuple[Series, ...]:
    return tuple(
        Series(
            fit.source(g),
            key,
            fit.unit,
            fit.limits,
            (),
            "handbook",
            coefficients=fit.coefficients,
            breakpoints_K=fit.breakpoints_K,
        )
        for (g, key), fit in _FITS.items()
        if g == grade
    )


def validate(s: Series):
    # Current condition profiles distinguish the unresolved test mode. The
    # archived recipe retains the original E and nu labels and numerical pins.
    key = {"E_unspecified": "E", "nu_unspecified": "nu"}.get(s.key, s.key)
    identity = (s.source.material, key)
    fit = _FITS.get(identity) or _EXTRA.get(identity)
    if identity == ("IN718", "k"):
        if s.temperatures == _COLD.limits:
            fit = _COLD
        elif s.temperatures == _WARM.limits:
            fit = _WARM
    if (
        not fit
        or s.source != fit.source(s.source.material)
        or s.unit != fit.unit
        or s.temperatures != fit.limits
        or s.coefficients != fit.coefficients
        or s.breakpoints_K != fit.breakpoints_K
        or any(isinstance(v, bool) for v in s.coefficients)
        or s.room
        or s.values
        or s.row_ids
        or s.material_ids
    ):
        raise DataIntegrityError("Unrecognized handbook fit or support")


def evaluate(s: Series, kelvin: np.ndarray) -> np.ndarray:
    """Resolve only reviewed fits at valid input temperatures, in native units."""
    if s.method != "handbook" or not np.all(
        (kelvin >= s.temperatures[0]) & (kelvin <= s.temperatures[1])
    ):
        raise DataIntegrityError("Invalid handbook evaluation")
    c = s.coefficients
    x = kelvin / 1000
    poly = np.polynomial.polynomial.polyval
    if s.source.material == "GRCop-84":
        if s.key == "k":
            return poly(np.log(kelvin), c)
        if s.key == "electrical_resistivity":
            return np.where(kelvin <= 150, poly(x, c[:6]), poly(x, c[6:]))
        if s.key == "rho":
            return c[0] / (1 + (c[1] + c[2] * kelvin ** c[3]) / 100) ** 3
        return poly(x, c)
    if s.key == "cp":
        return poly(x, c[:4]) / (c[4] + x * (c[5] + x))
    if s.key == "k" and len(c) == 4:
        return poly(x, c[:3]) + c[3] / x**2
    if s.key == "rho":
        expansion = np.where(kelvin <= 294, poly(x, c[1:5]), poly(x, c[5:]))
        return c[0] / (1 + expansion / 100) ** 3
    return poly(x, c)
