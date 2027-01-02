"""Direction and laser specific LPBF studies and supplier results without numeric setpoints."""

from ._identity import Step, cycle
from ._publication import CC_BY, CC_URL, Publication

_P = Publication(
    "pepato23",
    "A. Pepato, G. Favero, M. Bonesso, M. Romanato, P. Rebesan, R. Dima, V. Candela, S. Candela, F. Veronese and P. Agostinetti. Implementation of the additive manufacturing for metals approach: the production of the acceleration grids for DTT NBI project. IPAC 2023, TUPM018, 2230–2233. JACoW Publishing.",
    "https://proceedings.jacow.org/ipac2023/pdf/TUPM018.pdf",
    "c63376805815be863af09479733987b0a0faa92507c719e928f961073e5281a8",
    CC_BY,
    CC_URL,
    "10.18429/JACoW-IPAC2023-TUPM018",
)
_A = Publication(
    "aconity20",
    "Aconity3D GmbH. CuCr1Zr/K150 data sheet, 03.20, pp. 1–2.",
    "https://aconity3d.com/documents/materials/Data%20Sheet_CuCr1Zr_0320.pdf",
    "d715d195380014ed8a841ffb67de2ffd4b25601ffb67137784acc0796e982c85",
    "Selected numeric supplier facts. Aconity3D GmbH. Redistribution rights to the sheet are not established.",
    "https://aconity3d.com/documents/materials/Data%20Sheet_CuCr1Zr_0320.pdf",
)

# Table 1. Optical and apparent (Archimedes) porosity, then H and V rows
# grouped by the authors' material, nominal process and print direction.
_COLUMNS = {
    "cu-ir": (
        "Cu (ungraded)",
        "infrared",
        0.18,
        0.38,
        ((375, 19), (159.3, 0.6), (225.9, 0.1), (117.1, 7.02)),
        ((376, 19), (161.7, 1.2), (224.9, 0.6), (126.6, 4.16)),
    ),
    "cucrzr-ir": (
        "CuCrZr",
        "infrared",
        0.29,
        0.63,
        ((300, 15), (199.3, 4.7), (340.9, 3), (128.2, 0.6)),
        ((323, 16), (169.3, 27), (283.3, 20.5), (106.3, 3.5)),
    ),
    "cu-green": (
        "Cu (ungraded)",
        "green",
        0.29,
        1.02,
        ((370, 19), (140.3, 1.5), (211.6, 4.1), (112.8, 4.5)),
        ((374, 19), (142.3, 3.8), (192.7, 4.8), (112.1, 5.9)),
    ),
}
_TESTS = (
    (
        "k",
        "W/(m*K)",
        "Fourier heat flow through cylinders. The printed standard number E12225-20 is unresolved.",
    ),
    ("sigma_y", "MPa", "Cylindrical dog bone, ASTM E8/E8M-16a"),
    ("sigma_uts", "MPa", "Cylindrical dog bone, ASTM E8/E8M-16a"),
    (
        "E_unspecified",
        "GPa",
        "Reported with tensile tests. No explicit modulus determination method.",
    ),
)
_U = "reported ±, interpretation unspecified"
_UNKNOWN = "test temperature unspecified"


def _pepato():
    for suffix, (grade, laser, optical, arch, h, v) in _COLUMNS.items():
        alloy = grade == "CuCrZr"
        schedule = (
            (
                cycle(
                    "solution",
                    980,
                    0.5,
                    "water to room temperature",
                    "approximate temperature",
                ),
                cycle("age", 430, 3, "slow cooling"),
            )
            if alloy
            else ()
        )
        label = "1 kW " + laser
        caution = (
            "Nominal cycle. Actual vertical treatment may have been hotter or longer. A difference between directions cannot be assigned to orientation alone."
            if alloy
            else "Reported as pure copper. Purity, grade and thermal history unspecified. No C10100, C11000 or OFHC equivalence."
        )
        options = {
            "alloy": grade,
            "route": "LPBF",
            "treatment": "solution_aged" if alloy else "unspecified",
            "state": "solution treated and aged"
            if alloy
            else "unreported post-processing",
            "steps": schedule,
            "variant": label,
            "parameters": (("laser", laser), ("power_W", "1000")),
            "details": "Material characterization, p. 2230 and results, p. 2231. "
            + caution,
        }
        prefix = grade + " · LPBF · " + label + " · "
        loc = f"Table 1, p. 2231, {label}, " + ("CuCrZr" if alloy else "pure copper")
        for d, axis, plane, cells in (
            ("h", "horizontal", "XY", h),
            ("v", "vertical", "XZ", v),
        ):
            c = _P.condition(
                suffix + "-" + d,
                prefix + axis + " · Pepato",
                **options,
                orientation=axis,
                build_direction=axis,
                form="cylinder and cylindrical dog bone",
                compatibility=f"Table 1, same column and {d.upper()} grouping. Tensile plane {plane}. Distinct thermal and tensile specimens. No common test temperature or matched coupon inferred. "
                + caution,
            )
            results = []
            for (key, unit, method), (value, spread) in zip(_TESTS, cells, strict=True):
                results.append(
                    _P.data(
                        c,
                        key,
                        value,
                        unit,
                        loc + ", " + d.upper(),
                        method,
                        uncertainties=(spread,),
                        uncertainty_kind=_U,
                        unlocated=_UNKNOWN,
                        yield_definition="yield stress, offset unspecified"
                        if key == "sigma_y"
                        else "",
                        statistic="published central value",
                        notes=caution + " Sample count unreported.",
                    )
                )
            yield c, tuple(results)
        # The two porosity methods have no orientation label. Bulk pure
        # copper is the density reference even for the alloy (p. 2230).
        c = _P.condition(
            suffix + "-porosity",
            prefix + "cross-section · Pepato",
            **options,
            form="porosity coupon",
            porosity=round(optical / 100, 6),
            compatibility="Direction unspecified. Optical cross-section only. Archimedes comparison uses bulk pure copper as reference. Never transfer either estimate to a directional test.",
        )
        yield (
            c,
            (
                _P.data(
                    c,
                    "porosity",
                    optical,
                    "%",
                    loc + ", optical porosity",
                    "Optical cross-section",
                    unlocated=_UNKNOWN,
                    statistic="reported area fraction",
                    notes=f"Alternative Archimedes estimate {arch}% (ASTM B311-17), bulk copper reference. No mean across methods. "
                    + caution,
                ),
            ),
        )


def _aconity():
    for suffix, state, values in (
        ("ab", "as_built", ((230, 8), (200, 4), (15, 2), (95, 18), (105, 5))),
        ("ht", "heat_treated", ((230, 10), (191, 8), (17, 1.5), (110, 10), (85, 4))),
    ):
        label = state.replace("_", " ")
        c = _A.condition(
            "cucrzr-" + suffix,
            "CuCr1Zr / K150 · " + label + " · Aconity3D",
            "CuCrZr",
            "LPBF",
            state,
            label,
            manufacturer="Aconity3D",
            variant="CuCr1Zr/K150",
            kind="typical",
            parameters=(
                ("layer_um", "30"),
                ("power_W", "400"),
                ("powder_size_um", "20–63"),
            ),
            steps=()
            if suffix == "ab"
            else (Step("heat treatment", details="cycle unspecified"),),
            composition="p. 1 powder, mass% Cr 0.5–1.2, Zr 0.03–0.3, Si <0.1, Fe <0.08, others <0.2, Cu balance",
            details="Supplier reports layer thickness and laser power. Specimen direction, temperature, count and treatment schedule absent.",
            compatibility="Separate columns on p. 2. Physical properties under powder material on p. 1 and pooled surface ranges on p. 2 do not establish the properties of a specific print.",
        )
        data = []
        for (key, unit, method), (x, u) in zip(
            (
                ("sigma_uts", "MPa", "Rm"),
                ("sigma_y", "MPa", "Rp0.2"),
                ("elongation", "%", "A at fracture"),
                ("E_unspecified", "GPa", "Modulus method unspecified"),
                ("vickers_hardness", "kgf/mm^2", "Vickers HV0.1"),
            ),
            values,
            strict=True,
        ):
            hard = key == "vickers_hardness"
            data.append(
                _A.data(
                    c,
                    key,
                    x,
                    unit,
                    "p. 2, mechanical data, " + label,
                    method,
                    uncertainties=(u,),
                    uncertainty_kind=_U,
                    unlocated=_UNKNOWN,
                    original_unit="HV0.1" if hard else "",
                    original_values=(x,) if hard else (),
                    basis="manufacturer_typical",
                    statistic="supplier typical value",
                    yield_definition="0.2% proof strength" if key == "sigma_y" else "",
                    notes="Subject to powder, process and environmental variation. "
                    + c.details,
                )
            )
        yield c, tuple(data)


def entries():
    yield from _pepato()
    yield from _aconity()
