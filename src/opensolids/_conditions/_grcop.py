"""Gradl and colleagues, NASA NTRS 20190033311 and 20190030433."""

from ._identity import Step
from ._publication import Publication

IAC = Publication(
    "gradl-iac19",
    "Gradl, Protz, Ellis & Greene (2019). Progress in Additively Manufactured Copper-Alloy GRCop-84, GRCop-42, and Bimetallic Combustion Chambers for Liquid Rocket Engines. IAC-19-C4.3.5x52514.",
    "https://ntrs.nasa.gov/api/citations/20190033311/downloads/20190033311.pdf",
    "6856b55ef8928d9bed7f5e3c8dce2c22409556d9caafd483ffbcf392713ec33a",
    "NASA NTRS, US Government work. Public use permitted. Plot readings by OpenSolids.",
    "https://ntrs.nasa.gov/citations/20190033311",
)

AIAA = Publication(
    "gradl-aiaa19",
    "Gradl, Protz, Cooper, Garcia, Ellis & Evans (2019). GRCop-42 Development and Hot-fire Testing Using Additive Manufacturing Powder Bed Fusion for Channel-Cooled Combustion Chambers. AIAA 2019-4228.",
    "https://ntrs.nasa.gov/api/citations/20190030433/downloads/20190030433.pdf",
    "fd6bf02e9f1637a695a6738fc8d7ea3b3448776e15fe61311d04486c962b0569",
    "NASA NTRS, public use permitted. Numerical facts and unit conversions.",
    "https://ntrs.nasa.gov/citations/20190030433",
    "10.2514/6.2019-4228",
)

# Only joints of the plotted cubic paths. Figs 8–11 in order, then Fig. 12.
_IAC = {
    42: (
        (360, 254, 195, 112, 61),
        (178, 166, 141, 105, 51),
        (32, 28, 21, 33, 21),
        (60, 63, 44, 48, 24),
        (275, 276, 278, 280, 281, 279, 272, 258),
    ),
    84: (
        (390, 262, 203, 115, 52),
        (209, 192, 164, 110, 45),
        (31, 39, 15, 12, 4),
        (28, 36, 14, 16, 20),
        (253, 263, 265, 263, 261, 261, 253, 175),
    ),
}


def _plots():
    for code, curves in _IAC.items():
        alloy = f"GRCop-{code}"
        color = "orange" if code == 42 else "blue"
        for scope in ("tensile", "thermal"):
            thermal = scope == "thermal"
            c = IAC.condition(
                f"{code}-{scope}",
                f"{alloy} SLM · {scope} · Gradl IAC 2019",
                alloy,
                "LPBF",
                "unspecified",
                "SLM, heat treatment and HIP status unresolved",
                variant="SLM",
                form=scope + " specimens",
                orientation="unknown",
                details="MSFC thermal samples"
                if thermal
                else "Test standard and machine unspecified for these figures",
                compatibility="Only the plotted series for this alloy and test group. Figures 8–11 do not identify the coupons with the Figure 12 thermal build, Figure 7 HIP groups or AIAA Table 3.",
            )
            rows = []
            for fig, (key, unit, reading) in enumerate(
                (
                    ("sigma_uts", "MPa", "3 MPa"),
                    ("sigma_y", "MPa", "2 MPa"),
                    ("elongation", "%", "1 percentage point"),
                    ("reduction_of_area", "%", "1 percentage point"),
                    ("k", "W/(m*delta_degC)", "3 W/(m·K)"),
                ),
                8,
            ):
                if (fig == 12) != thermal:
                    continue
                notes = "Approximate PDF path junctions verified against a raster calibration. Raw test coordinates, dispersion and sample sizes unavailable."
                if thermal:
                    notes += " The last point near 705 °C, especially the GRCop-84 drop, needs confirmation from raw tests."
                rows.append(
                    IAC.data(
                        c,
                        key,
                        curves[fig - 8],
                        unit,
                        f"Fig. {fig}, p. {7 if fig <= 9 else 8}, {color}",
                        "thermal conductivity plot"
                        if thermal
                        else "uniaxial tensile plot",
                        ts=(25, 100, 200, 300, 400, 500, 600, 705)
                        if thermal
                        else (20, 200, 400, 600, 800),
                        tu="degC",
                        basis="digitized",
                        statistic="approximate plot vertex",
                        allowance=f"±3 °C and ±{reading} estimated reading tolerance only",
                        notes=notes,
                        yield_definition="0.2% offset" if fig == 9 else "",
                    )
                )
            yield c, tuple(rows)


def _table():
    for grade, machine, uts, ys, elong in (
        (84, "extruded", 53.4, 28.5, 27),
        (84, "m2", 56.6, 30.2, 30),
        (42, "extruded", 51.3, 29, 30),
        (42, "m2", 52, 25.1, 32.2),
        (42, "m400", 51.5, 25, 33.6),
    ):
        printed = machine != "extruded"
        product = {"extruded": "extruded", "m2": "Concept M2", "m400": "EOS M400"}[
            machine
        ]
        alloy = f"GRCop-{grade}"
        c = AIAA.condition(
            f"{grade}-{machine}",
            f"{alloy} · {product} · Gradl AIAA 2019",
            alloy,
            "LPBF" if printed else "extruded",
            "hip" if printed else "unspecified",
            "SLM + HIP, cycle unspecified"
            if printed
            else "Extruded, treatment unreported",
            variant="SLM" if printed else "",
            form="round tensile bar" if printed else "extrusion",
            steps=(Step("HIP"),) if printed else (),
            parameters=(("machine", product),) if printed else (),
            details=(
                "MSFC in air, ASTM E8, 0.25 in gauge diameter and 1 in reduced length. "
                "Displacement rate 0.02 in/min to 2% strain, then 0.05 in/min."
                if printed
                else "Extrusion comparison. No numerical test temperature assigned."
            ),
            compatibility="One machine or extruded row in Table 3. Possible overlap with IAC 2019. Do not count as additional independent specimens.",
        )
        yield (
            c,
            tuple(
                AIAA.data(
                    c,
                    key,
                    value,
                    unit,
                    f"Table 3, p. 14, {alloy}, {product}",
                    "ASTM E8" if printed else "comparison tensile summary",
                    ts=(70,) if printed else (),
                    tu="degF",
                    statistic="summary",
                    basis="measured" if printed else "secondary",
                    unlocated="unknown",
                    yield_definition="unspecified" if key == "sigma_y" else "",
                )
                for key, value, unit in (
                    ("sigma_uts", uts, "ksi"),
                    ("sigma_y", ys, "ksi"),
                    ("elongation", elong, "%"),
                )
            ),
        )


def entries():
    yield from _plots()
    yield from _table()
