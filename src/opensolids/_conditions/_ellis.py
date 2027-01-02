"""NASA's original GRCop-84 regressions. No transfer between consolidation histories."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

from .._profiles._series import Series, Source
from ..validation import DataIntegrityError
from ._dataset import bind
from ._identity import Step, cycle
from ._publication import Publication

_TERMS = "Public NASA technical report. Selected numerical facts and independently implemented correlations. No permission to redistribute the source document is implied."
THERMAL = Publication(
    "ellis00",
    "D. L. Ellis and D. J. Keller (2000). Thermophysical Properties of GRCop-84. NASA/CR-2000-210055.",
    "https://ntrs.nasa.gov/api/citations/20000064095/downloads/20000064095.pdf",
    "18c750a957cd273e926aec3af49970f0788cb3d37e54b298de07c40fa7d7b456",
    _TERMS,
    "https://ntrs.nasa.gov/citations/20000064095",
)
TENSILE = Publication(
    "ellis12",
    "D. L. Ellis, W. S. Loewenthal and H. M. Yun (2012). Tensile Properties of GRCop-84. NASA/TM-2012-217108.",
    "https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf",
    "28a68c616e3ec6b8f7fb30e2937924ccbb65f63256303c026113aa08a6494741",
    _TERMS,
    "https://ntrs.nasa.gov/citations/20120008551",
)

# Coefficients in the source units, constant first. The last two numbers
# on each tensile line are the degrees of freedom and the standard error.
_KEYS = ("sigma_y", "sigma_uts", "elongation", "reduction_of_area")
_MODELS = {
    "extruded": (
        ((297.4, -0.312, 3.175e-4, -2.506e-7), 31, 10.92),
        ((664.5, -0.987, 3.850e-4), 32, 21.92),
        ((17.16, 0.034, -8.114e-5, 4.907e-8), 31, 2.52),
        ((5.73, 0.239, -4.183e-4, 1.956e-7), 31, 12.32),
    ),
    "hip": (
        ((159.9, 0.0565, -1.62e-4), 19, 9.50),
        ((448.5, -0.405, 2.37e-5), 19, 30.30),
        ((-17.27, 0.206, -3.24e-4, 1.42e-7), 19, 4.57),
        ((-85.19, 0.714, -1.17e-3, 5.61e-7), 19, 11.76),
    ),
    "extruded-935": (
        ((271.6, -0.340, 4.145e-4, -2.929e-7), 31, 12.91),
        ((621.8, -0.939, 3.763e-4), 32, 26.12),
        ((17.71, 0.071, -1.694e-4, 9.882e-8), 31, 5.839),
        ((8.73, 0.255, -4.427e-4, 2.168e-7), 31, 4.90),
    ),
    "hip-935": (
        ((148.7, 0.077, -1.74e-4), 19, 11.19),
        None,  # Printed Eq. 7b goes negative and conflicts with Fig. 19.
        ((-18.49, 0.214, -3.32e-4, 1.43e-7), 19, 4.72),
        ((-103.3, 0.780, -1.21e-3, 5.49e-7), 19, 11.22),
    ),
}
# Upper .95 quantiles for the tensile regressions (one sided). Thermal
# models use the rounded multipliers printed with the individual equations.
_T = {19: 1.729132811521369, 31: 1.695518782545865, 32: 1.693888748383710}
_CYCLE = (
    cycle("ramp", 538, details="RT to 538 °C at 5.6 °C/min"),
    cycle("ramp", 871, details="2.8 °C/min"),
    cycle("ramp", 935, details="1.7 °C/min"),
    cycle("simulated braze", 935, 0.375, details="935 ± 8 °C for 22.5 ± 2.5 min"),
    cycle("cool", 871, cooling="1.7 °C/min"),
    cycle("cool", 538, cooling="2.8 °C/min"),
    Step("cool", cooling="free cool to RT"),
)


@dataclass(frozen=True, slots=True)
class _Fit:
    paper: Publication
    key: str
    unit: str
    span: tuple[float, float]
    coefficients: tuple[float, ...]
    where: str
    method: str
    notes: str
    df: int = 0
    multiplier: float = 0
    constant: float = 0
    error_poly: tuple[float, ...] = ()

    def source(self, info):
        return Source(
            self.paper.code,
            info.alloy,
            info.route,
            info.state,
            self.paper.url,
            self.where,
            self.notes,
            self.method,
        )

    @property
    def reference(self):
        return 293.0 if self.key == "eps_th" else None

    @property
    def basis(self):
        return ("derived" if self.reference else "published_fit",)

    def limit(self):
        if not self.df:
            return None
        return {
            "kind": "One-sided 95% lower regression limit. Negative limits have no physical interpretation. No design allowable.",
            "degrees_of_freedom": self.df,
            "multiplier": self.multiplier,
            "constant": self.constant,
            "polynomial_K": list(self.error_poly),
            "unit": self.unit,
            "formula": "fit - multiplier * hypot(constant, polynomial_K(T))",
        }

    def data(self, info):
        s = Series(
            self.source(info),
            self.key,
            self.unit,
            self.span,
            (),
            "ellis_fit",
            coefficients=self.coefficients,
            reference_K=self.reference,
            revision=self.paper.sha256,
            input_basis=self.basis,
        )
        return bind(
            s,
            info.id,
            self.paper.rights,
            rights_url=self.paper.rights_url,
            citation=self.paper.citation,
            source_sha256=self.paper.sha256,
            source_hash_basis="Original document",
        )


_THERMAL = (
    _Fit(
        THERMAL,
        "k",
        "W/(m*K)",
        (83.0, 1173.0),
        (6893.0, -3466.0, 599.5, -34.18),
        "pp. 7–8, Eqs. 17–18 and Fig. 4",
        "Kohlrausch plus laser flash, DSC and room-temperature bulk density",
        "Unweighted full-range regression in ln(T/K). Approximate constant-error limit. The joint low-temperature measurements start at 83 K. No extension to the single-lot ORNL resistivity tests. The later SNP handbook fit shares this equation.",
        8,
        1.860,
        6.633,
    ),
    _Fit(
        THERMAL,
        "cp",
        "J/(g*K)",
        (180.0, 1173.0),
        (0.2539, 6.563e-4, -8.903e-7, 4.292e-10),
        "pp. 5–6, Eqs. 11–13 and Fig. 2",
        "differential scanning calorimetry against sapphire",
        "Weighted regression. 180 K is inside the coldest plotted points. Powder-lot effects at 296 and 623–1173 K. The SNP handbook correlation shares this equation.",
        8,
        1.860,
        0.003827,
        (0.02108, -9.165e-5, 1.433e-7, -6.392e-11),
    ),
    _Fit(
        THERMAL,
        "diffusivity",
        "cm^2/s",
        (300.0, 1173.0),
        (0.8726, -1.910e-4, 4.153e-7, -3.588e-10),
        "pp. 4–5, Eqs. 8–10 and Fig. 1",
        "laser flash",
        "Weighted regression. 300 K is an interior lower bound. Do not infer density from separately fitted transport curves.",
        11,
        1.796,
        0.002392,
        (0.006654, 2.660e-6),
    ),
    _Fit(
        THERMAL,
        "electrical_resistivity",
        "microohm*cm",
        (83.0, 473.0),
        (-0.07170, 0.008570),
        "pp. 8–9, Eq. 19 and Fig. 5",
        "Kohlrausch, concurrent electrical measurement",
        "Five-lot fit only. Excludes the separate single-lot low-temperature Eq. 20.",
    ),
    _Fit(
        THERMAL,
        "eps_th",
        "1",
        (70.0, 1273.0),
        (-0.3287, 2.265e-4, 1.285),
        "pp. 10–11, Eq. 22 and Fig. 8",
        "linear expansion, weighted modified power law",
        "Derived engineering strain relative to 293 K. For the fitted percent change p(T)=a+b*T^n, use (p(T)-p(293))/(100+p(293)). The raw fit has a residual offset. Its published upper limit cannot be transferred to the rebased result without covariance. Excludes the illustrated extrapolation above 1273 K.",
    ),
)


def _tension(state):
    hip = state.startswith("hip")
    hot = state.endswith("935")
    fig = (19 if hip else 18) if hot else (15 if hip else 14)
    page = "p. 27" if hot else "pp. 21–22"
    for i, (key, row) in enumerate(zip(_KEYS, _MODELS[state], strict=True)):
        if not row:
            continue
        coeff, df, scale = row
        number = f"{(6 if hot else 2) + i}{'b' if hip else 'a'}"
        spans = ((300.0 if hip else 20.15, 1073.0),)
        notes = "Least squares fit for the baseline five powder lots. Use the axis labels and equations. Several panel captions in Figs. 14–15 and 18–19 are interchanged."
        if key == "sigma_y":
            notes += " 0.2% offset."
        if key == "sigma_uts" and not hip:
            # Independently fitted curves cross. Round the two roots out into
            # the physically ordered regions. Retain the original yield model.
            lo, hi = (770.0, 967.0) if hot else (785.0, 937.0)
            spans = ((20.15, lo), (hi, 1073.0))
            notes += f" The independent UTS and yield fits invert. OpenSolids withholds UTS inside ({lo:g}, {hi:g}) K."
        if key == "sigma_uts" and not hot:
            notes += " The corresponding UTS panel is absent or duplicated. Values follow the printed equation."
        for span in spans:
            yield _Fit(
                TENSILE,
                key,
                "MPa" if i < 2 else "%",
                span,
                coeff,
                f"{page}, Eq. {number}, baseline Fig. {fig}",
                "ASTM E8 uniaxial tension, nominal 8.3e-5/s",
                notes,
                df,
                _T[df],
                scale,
            )


def _condition(state):
    hip = state.startswith("hip")
    hot = state.endswith("935")
    material = "HIP compact" if hip else "extruded bar"
    title = material + (" · 935 °C simulated braze" if hot else "")
    detail = "NASA baseline, −150 mesh (<106 µm), five powder lots 3A–3E. Tensile tests in strain control. No qualified design values."
    if hip:
        steps = (
            cycle(
                "HIP", 954, 4, "uncontrolled furnace cool", "207 MPa, 17 °C/min ramp"
            ),
        )
        params = (("HIP_pressure_MPa", "207"), ("powder_mesh", "-150"))
        detail += " Powder consolidation by HIP. No cryogenic HIP tensile tests."
        if hot:
            detail += " Eq. 7b contradicts the plotted UTS axis and goes negative. UTS withheld."
    else:
        steps = (
            Step("hot extrusion", details="857–885 °C, no subsequent stress relief"),
        )
        params = (("bar_diameter_mm", "28"), ("powder_mesh", "-150"))
        detail += " Lower limit from liquid hydrogen at −253 °C. Cryogenic specimens used a different geometry. Upper bound rounded inward from 800 °C."
    compatibility = "Only baseline lots 3A–3E in the indicated consolidation state. Excludes large extrusions, −270 mesh, rolling and other heat treatments."
    if hot:
        compatibility += (
            " Table 1 is a heat exposure of bulk stock. No actual joint is tested."
        )
    if state == "extruded":
        compatibility += (
            " NASA/CR-2000-210055 pp. 1–3 and NASA/TM-2012-217108 pp. 3–4, 12, 19 identify the same early 3A–3E baseline series, 3 extrusions per powder lot, 28 mm finished bars, elevated Fe and no post-extrusion treatment. "
            "The later text pairs 20.3 cm with 6 inches for the can, inconsistent with the earlier 15.2 cm. Can diameter is left unresolved. These are population fits from different specimens."
        )
    c = TENSILE.condition(
        "84-" + state,
        "GRCop-84 · " + title + " · Ellis",
        "GRCop-84",
        "conventional" if hip else "extruded",
        "simulated_braze" if hot else "HIP" if hip else "as_extruded",
        "Baseline −150 mesh, " + title,
        orientation=""
        if hip
        else "tensile axis parallel to extrusion, thermal orientation unspecified",
        composition="Cu–8 at% Cr–4 at% Nb"
        + (
            ". Table 1 bar lot means 6.55–6.68 wt% Cr, 5.68–5.79 wt% Nb, 153–193 ppm Fe."
            if state == "extruded"
            else ""
        ),
        variant="powder HIP" if hip else "small extrusion",
        form="compact" if hip else "28 mm round bar",
        prior_exposure="Table 1 simulated braze, 935 °C" if hot else "",
        manufacturer="Crucible Research (powder)",
        parameters=params,
        steps=steps + (_CYCLE if hot else ()),
        details=detail,
        kind="fit",
        compatibility=compatibility,
    )
    if state == "extruded":
        return replace(c, sources=(TENSILE.code, THERMAL.code))
    return c


@lru_cache(maxsize=1)
def _reviewed():
    return tuple(
        (
            _condition(state),
            tuple(_tension(state)) + (_THERMAL if state == "extruded" else ()),
        )
        for state in _MODELS
    )


def validate(s):
    """Exact whitelist including the exclusions and the process of origin."""
    for info, fits in _reviewed():
        if s.source.condition == info.state:
            for fit in fits:
                if (
                    s.key == fit.key
                    and s.temperatures == fit.span
                    and s.unit == fit.unit
                    and s.coefficients == fit.coefficients
                    and s.source == fit.source(info)
                    and s.revision == fit.paper.sha256
                    and s.reference_K == fit.reference
                    and s.input_basis == fit.basis
                    and not (
                        s.values
                        or s.proxy
                        or s.room
                        or s.row_ids
                        or s.material_ids
                        or s.original_temperatures
                    )
                ):
                    return fit
    raise DataIntegrityError("Unrecognized NASA GRCop-84 fit or support")


def entries():
    for c, fits in _reviewed():
        yield c, tuple(fit.data(c) for fit in fits)
