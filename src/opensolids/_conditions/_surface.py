"""Surface-specific radiative data. Integrated and camera-band values stay distinct."""

from ._publication import CC_BY, CC_URL, Publication

GABIRONDO = Publication(
    "gabirondo25",
    "J. Gabirondo-López, T. Echániz, I. López-Ferreño, J. Lambarri & G. A. López (2025). Experimental Analysis of Emissivity in Inconel 718 for Directed Energy Deposition Temperature Monitoring with Thermal Imaging. Int. J. Thermophys. 46, 104.",
    "https://link.springer.com/article/10.1007/s10765-025-03577-7",
    "0c86cf5a75ecb573dc59d76286448c2515fe533d24402835adc091a660fafec6",
    CC_BY,
    CC_URL,
    "10.1007/s10765-025-03577-7",
)
# Table 3, µm. Fig. 9 centres and visible expanded uncertainty, read
# independently of the separate angular and wavelength-specific data.
_SURFACES = (
    (
        "LMD1",
        (8.43, 15.16, 277.90),
        (0.53, 0.55, 0.58, 0.60, 0.63, 0.66, 0.69, 0.725, 0.745),
        (0.085, 0.045, 0.030, 0.015, 0.015, 0.015, 0.015, 0.020, 0.020),
    ),
    (
        "LMD2",
        (6.48, 12.76, 194.4),
        (0.575, 0.62, 0.67, 0.69, 0.715, 0.745, 0.77, 0.795, 0.81),
        (0.085, 0.045, 0.030, 0.020, 0.020, 0.020, 0.020, 0.020, 0.020),
    ),
    (
        "AR",
        (3.48, 4.40, 69.31),
        (0.295, 0.305, 0.31, 0.365, 0.415, 0.475, 0.58, 0.66),
        (0.045, 0.030, 0.010, 0.010, 0.015, 0.015, 0.015, 0.025),
    ),
    (
        "MAC",
        (1.11, 1.42, 14.00),
        (0.18, 0.195, 0.195, 0.21, 0.23, 0.255, 0.345, 0.60),
        (0.015, 0.015, None, 0.010, 0.015, 0.025, 0.025, 0.030),
    ),
)
_LMD = (
    ("power_W", "1100"),
    ("speed_mm_s", "900"),
    ("powder_feed_g_min", "6.5"),
    ("gas_pressure_bar", "1"),
    ("spot_mm", "2"),
    ("powder_preheat_C", "75"),
    ("layer_um", "350"),
    ("layers", "200"),
    ("tracks_per_layer", "20"),
    ("overlap_pct", "35"),
    ("scan", "alternating rectilinear"),
    ("gas", "argon"),
)
_METHOD = (
    "Total hemispherical emissivity, a surface property. High vacuum (5 × 10⁻⁵ hPa) with Zr getter. "
    "FTIR radiometry integrated over angle and wavelength with a Planck weighting and spectral-tail correction. "
    "Oxidation during the experiment can change the surface. Do not transfer to another finish, atmosphere, "
    "thermal history or camera band. The source does not establish a reversible law."
)


def entries():
    for label, texture, values, spread in _SURFACES:
        deposited = label.startswith("LMD")
        surface = "as received" if label != "MAC" else "machined"
        params = tuple(
            (k + "_um", str(v))
            for k, v in zip(("Sa", "Sq", "Sz"), texture, strict=True)
        )
        params = (*params, ("specimen", label), ("test_vacuum_hPa", "0.00005"))
        if deposited:
            params = (*params, *_LMD)
        extra = (
            " §§2.1–2.2 and Tables 2–3. Same batch, selected for different surface textures. "
            "Table 2 prints 900 mm/s. Verify that speed before process use."
            if deposited
            else " Casting process (§2.1). Fig. 9 starts at 200 °C for the two cast samples."
        )
        name = "laser DED" if deposited else "cast"
        c = GABIRONDO.condition(
            "718-" + label.lower(),
            f"IN718 · {name} · {surface} · {label}",
            "IN718",
            "LP-DED" if deposited else "cast",
            "unspecified",
            f"{label} · {name} · heat treatment unreported",
            form="20 × 40 × 3 mm, cut by wire EDM",
            surface=surface,
            build_direction="+Z" if deposited else "",
            parameters=params,
            details=_METHOD + extra,
            compatibility="Single identified specimen. The reported surface is separate from the metallurgical treatment. No pooling across surface roughness or process.",
        )
        yield (
            c,
            (
                GABIRONDO.data(
                    c,
                    "emissivity",
                    values,
                    "1",
                    f"Fig. 9, p. 15, {label}. Roughness in Table 3",
                    "spectral directional radiometry, numerical hemispherical integration",
                    ts=tuple(range(100 if deposited else 200, 901, 100)),
                    tu="degC",
                    basis="digitized",
                    specimen_id=label,
                    uncertainties=spread,
                    uncertainty_kind="Expanded uncertainty, k=2, from Fig. 9 where resolved. LMD1 at 100 and 200 °C uses the visible lower arm.",
                    allowance="±0.006 on digitized centre and bar half-width. MAC at 400 °C has no resolvable bar.",
                    statistic="one surface, integrated result",
                    notes=_METHOD,
                ),
            ),
        )
