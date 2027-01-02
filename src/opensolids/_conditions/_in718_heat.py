"""Mechanical evidence tied to one LPBF process, inclination and full treatment sequence."""

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

KASP = Publication(
    "kasperovich25",
    "G. Kasperovich, J. Gussone, G. Requena, N. Schell, A. Stark & J. Haubrich (2025). Tailoring the strength of inconel 718: Insights into LPBF parameters and heat treatment synergy. Materials & Design 250, 113627.",
    "https://elib.dlr.de/212193/1/Kas25_M%26D_Tailoring%20the%20strength%20of%20IN718%2BSupplementaryMaterials.pdf",
    "9fefcfd5edfe84720088aecaab7202e8ab6d7769d0f74978531f78458ab35d5a",
    CC_BY,
    CC_URL,
    "10.1016/j.matdes.2025.113627",
)
# Supplement S4. Strengths in MPa, static modulus in GPa, elongation in %.
# Each value is followed by the printed ±. No across-orientation averages.
_AGE = (
    cycle("age", 720, 8, "ramp to 620 °C over 2 h"),
    cycle("age", 620, 8, "furnace to room temperature"),
)
_H = (cycle("solution and homogenize", 1155, 4, "furnace ≤2 K/s", "argon"),)
_HIP = (cycle("HIP", 1155, 4, "furnace", "100 MPa argon, Bodycote Belgium"),)
_MATERIAL = (
    (
        "AB",
        "as_built",
        (),
        (
            (855, 4, 1119, 2, 217, 5, 29.7, 1.3),
            (787, 4, 1090, 2, 211, 12, 31.5, 1.3),
            (625, 8, 1006, 3, 195, 6, 38.1, 0.4),
        ),
    ),
    (
        "DA",
        "double_aged",
        _AGE,
        (
            (1445, 1, 1573, 1, 211, 3, 11.8, 1),
            (1415, 4, 1547, 3, 189, 7, 10.7, 1.5),
            (1293, 9, 1454, 3, 181, 8, 12.8, 1.1),
        ),
    ),
    (
        "H",
        "solution_homogenized",
        _H,
        (
            (923, 8, 1284, 7, 196, 1, 32.9, 0.4),
            (915, 5, 1263, 3, 211, 10, 29.8, 1.4),
            (898, 6, 1238, 6, 195, 6, 30.6, 1.7),
        ),
    ),
    (
        "H+DA",
        "homogenized_double_aged",
        _H + _AGE,
        (
            (1194, 5, 1421, 2, 193, 16, 24.9, 0.2),
            (1173, 2, 1394, 2, 184, 3, 20.9, 2.5),
            (1147, 0, 1365, 4, 193, 8, 22, 2.6),
        ),
    ),
    (
        "HIP",
        "hip",
        _HIP,
        (
            (798, 4, 1198, 3, 203, 9, 42, 0.4),
            (771, 2, 1169, 1, 192, 2, 41.8, 0.4),
            (762, 4, 1142, 3, 192, 7, 44.8, 0.8),
        ),
    ),
    (
        "HIP+DA",
        "hip_double_aged",
        _HIP + _AGE,
        (
            (1212, 4, 1419, 4, 194, 3, 23.1, 2.7),
            (1188, 9, 1401, 5, 187, 10, 28.5, 1.1),
            (1167, 4, 1374, 1, 179, 3, 30.2, 1.4),
        ),
    ),
)


def entries():
    fields = (
        ("sigma_y", "MPa"),
        ("sigma_uts", "MPa"),
        ("E", "GPa"),
        ("elongation", "%"),
    )
    for label, condition, steps, orientations in _MATERIAL:
        for degrees, values, orientation in zip(
            (0, 45, 90),
            orientations,
            ("horizontal", "diagonal", "vertical"),
            strict=True,
        ):
            state = condition.replace("_", " ")
            suffix = label.lower().replace("+", "-") + f"-{degrees}"
            c = KASP.condition(
                "718-" + suffix,
                f"IN718 · {state} · {degrees}° · Kasperovich",
                "IN718",
                "LPBF",
                condition,
                state + f" ({label}) · {degrees}° to platform",
                steps=steps,
                orientation=orientation,
                build_direction=f"{degrees}° to platform",
                manufacturer="AP&C (plasma-atomized powder)",
                form="Ø16 × 80 mm cylinders machined to custom tensile specimens",
                surface="machined and polished after treatment",
                composition="Table 1 XRF wt% Ni balance, Cr 18.70, Fe 18.49, Nb 5.30, Mo 2.93, Ti 0.95, Al 0.42, Co 0.03, Mn 0.07, C 0.042",
                parameters=(
                    ("machine", "Concept Laser M2"),
                    ("power_W", "180"),
                    ("hatch_um", "100"),
                    ("speed_mm_s", "1000"),
                    ("layer_um", "30"),
                    ("energy_density_J_mm3", "60"),
                    ("scan", "5 × 5 mm islands, 90° layer rotation"),
                    ("inclination_deg", str(degrees)),
                    ("powder_D50_um", "33"),
                ),
                details="§§2.1–2.5 and 3.1. RT, Instron 4500 at 0.1 mm/s, laser extensometer. Custom gauge geometry affects elongation. DA means double aging. "
                "The paper’s Table 3 swaps angle labels. Table S1 and §3 use 0° horizontal and 90° vertical relative to the platform. The zero ± entry is printed precision only.",
                compatibility="Three tests per Table S1 treatment and platform angle. No pooling across angles. No comparison cylinders made at 95.2 J/mm³. Porosity coupons do not establish density of the tensile cylinders.",
            )
            yield (
                c,
                tuple(
                    KASP.data(
                        c,
                        key,
                        values[2 * i],
                        unit,
                        f"Supplement §S4 Table S1, p. 8 (PDF p. 28), {label} {degrees}°",
                        "uniaxial tension with laser extensometry",
                        statistic="reported three-test result",
                        n=3,
                        uncertainties=(values[2 * i + 1],),
                        uncertainty_kind="reported ±, meaning unspecified, subject to rounding",
                        yield_definition="yield strength, offset unspecified"
                        if key == "sigma_y"
                        else "",
                    )
                    for i, (key, unit) in enumerate(fields)
                ),
            )
