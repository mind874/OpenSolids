"""Separate property groups from published processing experiments with no stated test T."""

from dataclasses import replace

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

_Y = Publication(
    "yilmaz-6061",
    "B. Yilmaz, H. Li, F. Hosseini, M. Yakout and J. D. Hogan. Mechanical behavior of Al6061 produced by laser powder bed fusion. Materials Science and Engineering A, 149574.",
    "https://doi.org/10.1016/j.msea.2025.149574",
    "ddf2ee3665a5806bd4a3fa24fdbf1860db528c485c4b3bfe4789fdacca61f350",
    CC_BY,
    CC_URL,
    "10.1016/j.msea.2025.149574",
    "Normalized numerical cells from Table 2, tests/fixtures/yilmaz-6061.csv (UTF-8, LF). PDF bytes not pinned.",
)
_H = Publication(
    "hayward-316l",
    "M. D. Hayward et al. Variability in elastic and corrosion properties with laser scan speed in selective-laser-melted 316L SS. Materials Today Communications, 114583.",
    "https://doi.org/10.1016/j.mtcomm.2025.114583",
    "cd8c50a552fb430f6a492ca4107950c294642c530393e193f5e3e7f9c28a69aa",
    CC_BY,
    CC_URL,
    "10.1016/j.mtcomm.2025.114583",
    "Normalized numerical cells from Tables 2–3, tests/fixtures/hayward-316l.csv (UTF-8, LF). PDF bytes not pinned.",
)
# Porosity (XRM, %), density (Archimedes, g/cm³) and relative density
# (nominal reference = 2.70 g/cm³, %) with their distinct ± terms.
_Y_ROWS = {
    "as_built": (3.66, 0.64, 2.54, 0.05, 94.1, 1.9),
    "direct_aged": (4.92, 0.42, 2.54, 0.07, 94.1, 2.6),
    "annealed": (3.74, 0.75, 2.60, 0.03, 96.3, 1.1),
    "T6": (4.35, 0.87, 2.60, 0.07, 96.3, 2.6),
    "hip": (5.16, 0.68, 2.57, 0.08, 95.2, 3.0),
}
_AGE = cycle("age", 170, 6, "air")
_Y_STEPS = {
    "as_built": ("ab", ()),
    "direct_aged": ("da", (_AGE,)),
    "annealed": ("annealed", (cycle("anneal", 300, 2, "air"),)),
    "T6": ("t6", (cycle("solution", 530, 1, "water quench", "argon"), _AGE)),
    "hip": (
        "hip",
        (cycle("HIP", 515, 3, details="103 MPa argon, Quintus compact HIP system"),),
    ),
}


def _yilmaz(treatment, original=None):
    short, steps = _Y_STEPS[treatment]
    state = "HIP" if treatment == "hip" else treatment.replace("_", " ")
    void, uv, den, ud, rel, ur = _Y_ROWS[treatment]
    note = "XRM at 8 µm resolution and Archimedes results have different denominators. Table 2 calls the reference as-cast, the discussion of Fig. 11 calls it wrought. The methods give 2.70 g/cm³."
    c = _Y.condition(
        short,
        f"Al6061 · LPBF · {state} · Yilmaz",
        "Al6061",
        "LPBF",
        treatment,
        state,
        temper="T6" if treatment == "T6" else "",
        steps=steps,
        manufacturer="Valimet (gas-atomized powder)",
        form="wire EDM coupon",
        porosity=round(void / 100, 5),
        relative_density=round(rel / 100, 5),
        parameters=(
            ("machine", "EOS M290"),
            ("power_W", "150"),
            ("speed_mm_s", "600"),
            ("layer_um", "40"),
            ("hatch_um", "140"),
            ("preheat_degC", "180"),
            ("beam_um", "100"),
            ("nominal_powder_um", "16–60"),
            ("reported_energy_density_J_mm3", "44.64"),
            ("XRM_resolution_um", "8"),
            ("density_repeats_per_specimen", "5"),
        )
        + ((("HIP_pressure_MPa", "103"),) if treatment == "hip" else ()),
        details=note,
        compatibility="One nominal 6061 build recipe per treatment. Wire EDM separation. Porosity and relative density cannot be substituted for each other. No assignment to RAM2.",
    )
    if original is not None:
        c = replace(c, id=original.id, aliases=original.aliases)
    data = []
    for key, v, u, unit, method, n, basis in (
        (
            "rho",
            den,
            ud,
            "g/cm^3",
            "Archimedes, five determinations per specimen",
            5,
            "measured",
        ),
        (
            "porosity",
            void,
            uv,
            "%",
            "Zeiss Xradia 620 Versa and Dragonfly reconstruction",
            None,
            "measured",
        ),
        (
            "relative_density",
            rel,
            ur,
            "%",
            "reported ratio to nominal 2.70 g/cm³",
            5,
            "derived",
        ),
    ):
        data.append(
            _Y.data(
                c,
                key,
                v,
                unit,
                f"Table 2, {state}, §§2.1–2.3",
                method,
                basis=basis,
                n=n,
                uncertainties=(u,),
                uncertainty_kind="reported ±, interpretation unspecified",
                unlocated="test temperature unspecified",
                notes=note,
            )
        )
    return c, tuple(data)


# Resonant ultrasound fits at one location per speed, transversely
# isotropic. Build = axis 3. Values and reported errors in GPa.
_TRANSVERSE = {
    800: ((241.85, 14.43), (80.77, 4.44), (257.94, 5.16), (67.78, 0.10), (74.23, 0.33)),
    1000: (
        (270.09, 5.14),
        (116.07, 8.47),
        (259.07, 8.47),
        (74.42, 0.07),
        (74.78, 0.22),
    ),
    1200: ((222.4, 5.97), (81.41, 4.48), (224.31, 4.49), (69.00, 0.10), (77.05, 0.35)),
}
# Table 3 reports a different inversion. For each of M, G, E, K and nu,
# retain the published average followed by the two sample-specific values.
_ISOTROPIC = {
    800: (
        ((289.27, 22.70), (305.04, 29.45), (273.49, 15.94)),
        ((73.76, 0.33), (72.30, 0.46), (75.22, 0.19)),
        ((195.77, 30.49), (194.43, 36.88), (197.11, 24.10)),
        ((190.92, 22.70), (208.64, 29.46), (173.2, 15.94)),
        ((0.328, 0.062), (0.345, 0.077), (0.310, 0.047)),
    ),
    1000: (
        ((258.67, 11.47), (272.46, 12.13), (244.87, 10.81)),
        ((74.55, 0.34), (74.48, 0.33), (74.62, 0.35)),
        ((193.29, 18.48), (195.42, 18.22), (191.16, 18.73)),
        ((159.26, 11.48), (173.15, 12.14), (145.37, 10.82)),
        ((0.295, 0.036), (0.312, 0.036), (0.281, 0.036)),
    ),
    1200: (
        ((223.69, 8.53), (222.09, 8.28), (225.29, 8.77)),
        ((72.49, 0.36), (72.08, 0.36), (72.89, 0.35)),
        ((182.71, 16.06), (181.61, 15.64), (183.80, 16.48)),
        ((127.05, 8.53), (125.98, 8.28), (128.11, 8.78)),
        ((0.261, 0.032), (0.260, 0.031), (0.261, 0.033)),
    ),
}


def _hayward(speed, transverse=False, original=None):
    label = "transverse" if transverse else "isotropic"
    group = f"{speed} mm/s · {label} RUS"
    rms = {800: "0.66", 1000: "0.68", 1200: "0.57"}[speed]
    caution = (
        "Separate dynamic inversion of one sample's resonance spectrum. Axis 3 is the build axis."
        if transverse
        else "Table 3 average of two adjacent specimens per disc. Sample errors and the authors’ average errors are retained. They do not represent batch scatter."
    )
    if speed == 800 and not transverse:
        caution += " The volumetric fit for the example in Table 2 is rated marginal."
    if speed == 1000 and not transverse:
        caution += " Table 2 gives ±12.10 GPa against Table 3's ±12.13 GPa for 272.46 GPa. Table 3 is used for this series. Its Poisson ratios 0.312 and 0.281 give 0.2965. The reported 0.295 average is withheld."
    c = _H.condition(
        f"{speed}-{label}",
        f"SS316L · LPBF · {group} · Hayward",
        "SS316L",
        "LPBF",
        "unspecified",
        group,
        form="rectangular parallelepiped cut from a disc",
        manufacturer="AP&C powder",
        build_direction="Z",
        surface="polished on six sides",
        parameters=(
            ("machine", "GE Concept MLab Cusing R"),
            ("powder_um", "15–45"),
            ("gas", "UHP Ar"),
            ("beam_um", "50"),
            ("layer_um", "25"),
            ("estimated_hatch_um", "60"),
            ("power_W", "100"),
            ("speed_mm_s", str(speed)),
            ("rotation_deg", "90"),
            ("passes", "1"),
            ("nominal_disk_diameter_mm", "15"),
            ("nominal_disk_thickness_mm", "2.5"),
            (
                "reported_energy_density_J_mm3",
                {800: "83", 1000: "67", 1200: "56"}[speed],
            ),
            ("RUS_symmetry", label),
        )
        + (
            (
                ("fit_rms_percent", rms),
                ("reported_fit", "satisfactory" if speed == 1200 else "acceptable"),
            )
            if transverse
            else ()
        ),
        details=caution,
        compatibility="One disc per speed. Tables 2 and 3 are alternative fits and overlap in specimens. Neither can provide static elastic constants. The pulse-echo data use the full disc.",
        assumptions=(
            (
                "Transverse isotropy about the build direction."
                if transverse
                else "Volumetric isotropy, strongest approximation at 800 mm/s."
            ),
        ),
    )
    if original is not None:
        c = replace(c, id=original.id, aliases=original.aliases)

    def result(key, cell, sample="", basis="measured"):
        val, unc = cell
        return _H.data(
            c,
            key,
            val,
            "1" if key == "nu_dynamic" else "GPa",
            f"Table {2 if transverse else 3}, {speed} mm/s, {sample or ('example' if transverse else 'average')}",
            "resonant ultrasound spectroscopy, " + label + " inversion",
            unlocated="test temperature unspecified",
            specimen_id=sample,
            n=1 if sample or transverse else 2,
            statistic="sample fit" if sample or transverse else "published average",
            basis=basis,
            uncertainties=(unc,),
            uncertainty_kind="reported fit or propagated error, no confidence level assigned",
            notes=caution,
        )

    if transverse:
        return c, tuple(
            result(f"C{ij}_dynamic", pair)
            for ij, pair in zip((11, 13, 33, 44, 66), _TRANSVERSE[speed], strict=True)
        )
    data = []
    for key, row in zip(
        ("M_dynamic", "G_dynamic", "E_dynamic", "K_dynamic", "nu_dynamic"),
        _ISOTROPIC[speed],
        strict=True,
    ):
        if key == "nu_dynamic" and speed == 1000:
            # Retain the two specimen ratios for inspection. Do not silently
            # replace an inconsistent reported mean by a new calculation.
            c = replace(
                c,
                parameters=c.parameters
                + tuple(
                    ("Table_3_nu_" + label, f"{v} ± {u}")
                    for label, (v, u) in zip(
                        ("withheld_average", "S1", "S2"), row, strict=True
                    )
                ),
            )
            continue
        basis = "measured" if key in ("M_dynamic", "G_dynamic") else "derived"
        avg, s1, s2 = (
            result(key, pair, tag, basis)
            for tag, pair in zip(("", "S1", "S2"), row, strict=True)
        )
        data.append(
            replace(
                avg,
                evidence=((avg.evidence[0][0], s1.evidence[0][0], s2.evidence[0][0]),),
            )
        )
    return c, tuple(data)


def legacy(info):
    if info.sources == (_Y.code,):
        return _yilmaz("T6", info)
    if info.sources == (_H.code,):
        return _hayward(1200, original=info)
    raise ValueError("Unexpected process study")


def entries():
    for label in _Y_ROWS:
        if label != "T6":
            yield _yilmaz(label)
    for speed in _TRANSVERSE:
        yield _hayward(speed, True)
        if speed != 1200:
            yield _hayward(speed)
