"""Measured thermal contacts. A different pressure always gets a different ID."""

from dataclasses import replace

from ._publication import CC_BY, CC_URL, Publication

_LIANG = Publication(
    "liang19",
    "X. B. Liang et al. (2019). An experimental study on thermal contact conductance across the SS316L/CuCrZr interface. IOP Conf. Ser. Mater. Sci. Eng. 474, 012030. IOP Publishing.",
    "https://iopscience.iop.org/article/10.1088/1757-899X/474/1/012030",
    "c9abb5f8720e4d02c239c62c4ae999d8f3fcfa97da44d1066a26605a9697b7db",
    "CC BY 3.0. Numerical readings reorganized and converted by OpenSolids. See attribution in NOTICE.md.",
    "https://creativecommons.org/licenses/by/3.0/",
    "10.1088/1757-899X/474/1/012030",
)
_TRAVER = Publication(
    "traver23",
    "O. Traver et al. (2023). ALBA Experimental Set Up for the Evaluation of Thermal Contact Conductance Under Cryogenic and Vacuum Conditions. MEDSI2023, WEPPP034. JACoW Publishing.",
    "https://proceedings.jacow.org/medsi2023/papers/weppp034.pdf",
    "7e9ff9962f22a727ad795d7fc16ec7453ffbb434b7f77b808518cf8460c8f2fa",
    CC_BY,
    CC_URL,
    "10.18429/JACoW-MEDSI2023-WEPPP034",
)
# Actual pressure in hundredths of MPa, TCC and approximate total error in percent.
# Fig. 4 is plotted against nominal loads. Two obscured blue symbols are omitted.
_PRESSED = (
    (
        102.87,
        (
            (106, 2865, 7.9),
            (243, 3424, 6.5),
            (501, 5185, 6.2),
            (755, 6527, 5.2),
            (996, 7689, 4.3),
        ),
    ),
    (
        201.98,
        (
            (101, 6934, 8.9),
            (266, 10044, 7.3),
            (502, 14055, None),
            (743, 17818, None),
            (999, 22532, 3.4),
        ),
    ),
    (
        300.9,
        (
            (104, 14804, 9.7),
            (265, 19954, 7.9),
            (493, 30300, 5.3),
            (740, 37793, 4.2),
            (997, 45018, 2.9),
        ),
    ),
)


def _pressed():
    for t, rows in _PRESSED:
        for p, h, error in rows:
            display = f"{p / 100:.2f} MPa"
            state = f"pressed in vacuum at {display}"
            c = _LIANG.condition(
                f"pressed-{p * 10}kpa",
                f"316L / CuCrZr · {display} · Liang",
                "SS316L / CuCrZr",
                "pressed",
                "pressed_contact",
                state,
                kind="interface",
                parameters=(
                    ("first", "SS316L"),
                    ("second", "CuCrZr"),
                    ("pressure_Pa", str(p * 10000)),
                    ("pressure_original", display),
                    ("environment", "vacuum"),
                ),
                form="cylindrical specimens, 30 mm diameter, 65 mm high",
                details="§§2–3. Brass flux meters and 16 thermocouples. Finish, roughness, surface films, material heat treatments and exact vacuum level unspecified.",
                compatibility="Fixed pair at one tabulated pressure and interface temperature. Nominal targets are not test coordinates. No joining of results at different loads.",
            )
            c = replace(c, family="Interface")
            d = _LIANG.data(
                c,
                "contact_conductance",
                h,
                "W/(m^2*delta_degC)",
                f"Table 1, pp. 3–4, {t} °C, {display}",
                "conductance per area from heat flux and interface temperature drop, Eq. 1",
                ts=(t,),
                tu="degC",
                basis="derived",
                uncertainties=(h * error / 100,) if error else None,
                uncertainty_kind=f"Approximate total measurement error {error}% from Fig. 4, Eq. 7. No confidence level."
                if error
                else "",
                allowance="Error ordinate only, estimated ±0.2 percentage points at the corresponding nominal load in Fig. 4."
                if error
                else "",
                notes="§3.2 reports errors below 10% across the campaign. Occluded error markers not used. The tabulated conductance itself is transcribed directly.",
            )
            yield c, (d,)


def _cryogenic():
    for bar, ts, values in (
        ("0.2", (157,), (1582,)),
        ("0.4", (110, 147, 157, 170), (2422, 2576, 2618, 2674)),
    ):
        kpa = 20 if bar == "0.2" else 40
        c = _TRAVER.condition(
            f"cu-{kpa}kpa",
            f"Cu / Cu · {bar} bar · ALBA",
            "Cu / Cu",
            "pressed",
            "dry_contact",
            f"cleaned copper contact at {bar} bar",
            kind="interface",
            parameters=(
                ("first", "Cu, grade unspecified"),
                ("second", "Cu, grade unspecified"),
                ("pressure_Pa", str(1000 * kpa)),
                ("pressure_original", bar + " bar"),
                ("vacuum_mbar", "1e-5"),
            ),
            surface="isopropanol cleaned, no Apiezon N on the test interface",
            details="pp. 200–201. Three sensor holes per specimen. Temper, grade and roughness unspecified. Reported heater power used for heat flow.",
            compatibility="Same ALBA specimen pair, pressure and vacuum in the pressure sweep and temperature sweep. Measurements only at printed coordinates. No C10100, C11000 or OFHC grade assumed.",
        )
        c = replace(c, family="Interface")
        d = _TRAVER.data(
            c,
            "contact_conductance",
            values,
            "W/(m^2*K)",
            ("Table 1" if kpa == 20 else "Tables 1 and 2") + f", p. 201, {bar} bar",
            "extrapolated interface drop and applied heater power per area, Eq. 3",
            ts=ts,
            basis="derived",
        )
        ev = tuple(
            (
                replace(
                    g[0],
                    locator=f"Table {1 if t == 157 else 2}, p. 201, {bar} bar, {t} K",
                ),
            )
            for t, g in zip(ts, d.evidence, strict=True)
        )
        yield c, (replace(d, evidence=ev),)


def entries():
    yield from _pressed()
    yield from _cryogenic()
