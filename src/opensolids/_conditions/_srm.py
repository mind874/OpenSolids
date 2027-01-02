"""Phase-bounded thermophysical data for NIST SRM 1155a, separate from either 316 grade."""

from .._profiles._series import Series, Source
from ..validation import DataIntegrityError
from ._dataset import bind
from ._identity import Transition
from ._publication import CC_BY, CC_URL, Publication

P = Publication(
    "pichler20",
    "P. Pichler, B. J. Simonds, J. W. Sowards & G. Pottlacher (2020). Measurements of thermophysical properties of solid and liquid NIST SRM 316L stainless steel. J. Mater. Sci. 55.",
    "https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=928362",
    "ae90ec5c55b1e4145ad8f70f3b77d3656ec6cbcc83c0684bc33e4cfef57266ff",
    CC_BY,
    CC_URL,
    "10.1007/s10853-019-04261-6",
)
CERTIFICATE = "https://tsapps.nist.gov/srmext/certificates/1155a.pdf"
_CERT_SHA = "4dcea8ba2cbfb2da02c59c9dc76e7f407ad9a45476d99a71d88384eb81c354e4"
_COMPOSITION = "SRM 1155a wt% Cr 17.803 Ni 12.471 Mo 2.188 Mn 1.593 Si 0.521 C 0.026, Fe balance (Table 5, selected elements)."
_REF = "SRM 1155a only. The NIST certificate and the methods section identify AISI 316. The paper title uses 316L. The certificate covers chemistry, not these thermophysical properties."
_TRANSITION = Transition(
    "solidus to liquidus",
    1675,
    1708,
    P.code,
    "Table 2 and Results, PDF pp. 6, 10",
    "Solidus 1675 ±15 K and apparent liquidus 1708 ±30 K (k=2). Mn and Cr evaporation changes composition. Values are specific to this experiment. No melt-fraction model.",
)
_DSC = "The rounded Table 3 enthalpy fit differs from Table 6 by up to 1.464 kJ/kg at shared coordinates. NETZSCH DSC 404 C Pegasus. Specific enthalpy is relative to 298 K and uses the paper's low-temperature assumption (Eq. 11). No heat capacity extension to 298 K."
_OPA = "Liquid density held. Table 3 predicts 6875.2 kg/m³ at 1800 K versus 6857 kg/m³ in Table 6. Ohmic pulse heating, temperature assignment assisted by separate DSC runs. Solid and liquid fits retain their own ranges. Electrical resistivity uses the expansion-corrected column only. Enthalpy is relative to 298 K."
# Table 3 coefficients in the printed units and increasing powers of T.
# Heat capacity in the two pulse-heated regions is the stated slope of H.
_FITS = {
    "dsc": (("enthalpy", "kJ/kg", (500, 1250), (-139, 0.459, 7.16e-5), None),),
    "pulse": (
        ("rho", "kg/m^3", (500, 1675), (8052, -0.564), 0.025),
        (
            "electrical_resistivity",
            "microohm*m",
            (1350, 1675),
            (0.977, 2.605e-4),
            0.055,
        ),
        (
            "electrical_resistivity",
            "microohm*m",
            (1708, 2900),
            (1.154, 1.893e-4),
            0.045,
        ),
        ("enthalpy", "kJ/kg", (1350, 1675), (-374, 0.714), 0.025),
        ("enthalpy", "kJ/kg", (1708, 2900), (-335, 0.847), 0.029),
        ("cp", "kJ/(kg*K)", (1350, 1675), (0.714, 0.0), None),
        ("cp", "kJ/(kg*K)", (1708, 2900), (0.847, 0.0), None),
    ),
}


def validate_srm(s):
    if (
        s.source.identifier != P.code
        or s.revision != P.sha256
        or s.values
        or s.row_ids
        or s.room
        or s.material_ids
        or not any(
            (s.key, s.unit, s.temperatures, s.coefficients) == data[:4]
            for group in _FITS.values()
            for data in group
        )
    ):
        raise DataIntegrityError("Unrecognized SRM 1155a equation or domain")


def _data(c, part):
    for key, unit, span, coef, unc in _FITS[part]:
        cp = key == "cp"
        where = (
            "Results, PDF p. 10, slopes of Table 3 enthalpy fits"
            if cp
            else "Table 3, PDF p. 8. Method uncertainty where stated in Table 4"
        )
        src = Source(
            P.code,
            c.alloy,
            c.route,
            c.state,
            P.url,
            where,
            _DSC if part == "dsc" else _OPA,
            "differential scanning calorimetry"
            if part == "dsc"
            else "ohmic pulse heating",
        )
        series = Series(
            src,
            key,
            unit,
            span,
            (),
            "srm_fit",
            coefficients=coef,
            revision=P.sha256,
            reference_K=298 if key == "enthalpy" else None,
            input_basis=("derived" if cp else "published_fit",),
        )
        yield bind(
            series,
            c.id,
            P.rights,
            rights_url=P.rights_url,
            doi=P.doi,
            citation=P.citation,
            source_sha256=P.sha256,
            source_hash_basis="Original document",
            relative_uncertainty=unc,
            relative_uncertainty_kind=(
                f"{unc * 100:g}% relative expanded method uncertainty (k=2, Table 4)"
                if unc is not None
                else ""
            ),
        )


def entries():
    def make(suffix, name, form, compatibility, **kwargs):
        return P.condition(
            "srm1155a-" + suffix,
            "SRM 1155a · " + name,
            "SRM 1155a",
            "unspecified",
            "unspecified",
            name,
            form=form,
            composition=_COMPOSITION,
            manufacturer="U.S. Steel (material), NIST SRM 1155a",
            kind="study",
            compatibility=_REF + " " + compatibility,
            **kwargs,
        )

    c = make(
        "dsc",
        "solid · DSC",
        "calorimetry sample",
        "Only the calorimetry results. The fitted enthalpy and the integral of tabulated cp are different approximations.",
        details=_DSC
        + " Table 7 includes the endpoints 473 and 1253 K. A change of slope occurs near 820 K. Interpolate only between reported points.",
        transitions=(_TRANSITION,),
    )
    heat = (
        0.528,
        0.529,
        0.530,
        0.532,
        0.534,
        0.537,
        0.541,
        0.544,
        0.547,
        0.550,
        0.553,
        0.556,
        0.559,
        0.561,
        0.564,
        0.566,
        0.569,
        0.572,
        0.578,
        0.587,
        0.595,
        0.598,
        0.599,
        0.600,
        0.601,
        0.603,
        0.605,
        0.606,
        0.608,
        0.610,
        0.611,
        0.613,
        0.614,
        0.615,
        0.617,
        0.619,
        0.620,
        0.621,
        0.622,
        0.624,
    )
    spread = (
        0.011,
        0.009,
        0.007,
        0.006,
        0.005,
        0.006,
        0.006,
        0.006,
        0.006,
        0.006,
        0.006,
        0.005,
        0.005,
        0.005,
        0.005,
        0.005,
        0.006,
        0.006,
        0.007,
        0.006,
        0.005,
        0.005,
        0.005,
        0.005,
        0.004,
        0.004,
        0.005,
        0.005,
        0.005,
        0.005,
        0.005,
        0.006,
        0.006,
        0.006,
        0.008,
        0.009,
        0.010,
        0.012,
        0.013,
        0.015,
    )
    yield (
        c,
        (
            *_data(c, "dsc"),
            P.data(
                c,
                "cp",
                heat,
                "kJ/(kg*K)",
                "Table 7, PDF p. 12",
                "differential scanning calorimetry",
                ts=tuple(range(473, 1254, 20)),
                linear=True,
                uncertainties=spread,
                uncertainty_kind="expanded uncertainty k=2, Table 7, statistically assessed",
            ),
        ),
    )
    c = make(
        "pulse",
        "pulse heating · solid and liquid",
        "wire Ø0.7 × 60 mm",
        "Only pulse heating. DSC specimens were separate. The 1675–1708 K interior is excluded. Derived cp represents slopes within each phase.",
        surface="P1200 abrasive, acetone cleaned",
        parameters=(("atmosphere", "nitrogen"), ("pressure_bar", "1.3")),
        held=1,
        evidence_properties=("rho",),
        details=_OPA
        + " Microsecond heating. No transfer to a slow ramp or repeated melt cycles.",
        transitions=(_TRANSITION,),
    )
    yield (
        c,
        (
            *_data(c, "pulse"),
            P.data(
                c,
                "latent_heat",
                290,
                "kJ/kg",
                "Results, PDF p. 10, Fig. 5",
                "difference of reported phase-boundary enthalpies",
                basis="derived",
                unlocated="fusion interval, 1675–1708 K",
                statistic="1112 − 822 kJ/kg",
                notes="For this transition only. Use the published boundary levels rather than subtracting rounded polynomial fits. No latent heat at an individual temperature.",
            ),
        ),
    )
    c = make(
        "cylinder",
        "room density",
        "machined cylinder Ø10.98 × 5.19 mm",
        "Gravimetric room density of a separate cylinder. No assigned Kelvin coordinate.",
    )
    yield (
        c,
        (
            P.data(
                c,
                "rho",
                7904,
                "kg/m^3",
                "Results, PDF p. 9",
                "mass and cylinder dimensions",
                uncertainties=(25,),
                uncertainty_kind="reported ±, coverage not specified",
            ),
        ),
    )
