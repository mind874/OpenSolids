"""Supplier specifications, typical values and individual test certificates."""

from ._identity import Limit, Step, Transition
from ._publication import Publication

_RIGHTS = "Selected numerical facts only. No license for redistribution of the original document is asserted."
_HYDRO = "https://www.hydro.com/globalassets/01-products--services/extruded-profiles/americas/ena-resources/alloy-data-sheets/hydro_2019_data_sheet_6061.pdf"
_KAISER = "https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1015/Kaiser_Aluminum_6061_Sheet_Coil_and_Plate.pdf"
_SAPA = "https://data.wsdot.wa.gov/accountability/ssb5806/Repository/7_Project%20Delivery/C-8078%20-%20Temp%20Test%20Pile/2-0%20Materials/RAM-0009-3.pdf"
_ALCOA = "https://shepherd.caltech.edu/EDL/publications/reprints/galcit_fm2003-003.pdf"
HYDRO = Publication(
    "hydro19",
    "Hydro Extrusion North America. Alloy 6061, rev. 2019/01, pp. 1–2.",
    _HYDRO,
    "cc3cc79ef34d7ccd2a69fe5216f726be23d23d0b07e12c2ea1091adbba7fd009",
    _RIGHTS,
    _HYDRO,
)
KAISER = Publication(
    "kaiser-sheet",
    "Kaiser Aluminum. Sheet Coil & Plate Alloy 6061 Technical Data, rev. 05/06.",
    _KAISER,
    "93bf49f80542098953171c9fb72e4af72505aa8204ae39a4afb97102a69eec05",
    _RIGHTS,
    _KAISER,
)
SAPA = Publication(
    "sapa",
    "Sapa Profiles. Extrusion tests in WSDOT RAM-0009-3, PDF pp. 10 and 12.",
    _SAPA,
    "444243280726d077b4610c7d499de7eaff641cb8e7d8741fa03be4de0ca65ae4",
    _RIGHTS,
    _SAPA,
)
ALCOA = Publication(
    "alcoa",
    "Alcoa inspection report, June 2000. Grunthaner & Austin, GALCIT FM2003-003, Fig. 61.",
    _ALCOA,
    "7fb9efb1b6ef8478e9d52e4561f2a35b3060279d295fff1d267f199926855e65",
    _RIGHTS,
    _ALCOA,
)


def _hydro():
    for temper, shared, k, uts, ys, elong in (
        ("O", "O", 180, 150, 110, 16),
        ("T4", "T4, T4511", 155, 180, 110, 16),
        ("T4511", "T4, T4511", 155, 180, 110, 16),
        ("T6", "T6, T6511", 167, 260, 240, None),
        ("T6511", "T6, T6511", 167, 260, 240, None),
    ):
        strength = "maximum" if temper == "O" else "minimum"
        location = f"p. 2, standard extrusion tempers, {shared}"
        bounds = (
            Limit(
                "sigma_y",
                strength,
                ys,
                "MPa",
                "0.2% offset, standard extrusion",
                location,
            ),
            Limit("sigma_uts", strength, uts, "MPa", "standard extrusion", location),
        )
        for limit, scope in (
            [(elong, "all thicknesses")]
            if elong is not None
            else [(8, "thickness ≤6.30 mm"), (10, "thickness >6.30 mm")]
        ):
            bounds += (
                Limit(
                    "elongation",
                    "minimum",
                    limit,
                    "%",
                    scope + ", 2 in or 4D, specimen exemptions in note 3",
                    location,
                ),
            )
        stretch = temper.endswith("511")
        steps = (
            (Step("anneal"),)
            if temper == "O"
            else (
                Step("solution treatment"),
                *((Step("stress relief by stretching"),) if stretch else ()),
                Step("natural age" if temper.startswith("T4") else "artificial age"),
            )
        )
        c = HYDRO.condition(
            "6061-" + temper.lower(),
            f"6061-{temper} · extrusion · Hydro",
            "Al6061",
            "extruded",
            temper,
            f"6061-{temper}, standard extrusions",
            temper=temper,
            work_history="stress relieved by stretching" if stretch else "",
            steps=steps,
            form="extrusion",
            manufacturer="Hydro",
            limits=bounds,
            kind="typical",
            composition="6061 limits on p. 2, Si 0.40–0.8, Mg 0.8–1.2, Cu 0.15–0.40 wt%, other elements listed",
            details="Supplier typical conductivity at 25 °C. Mechanical limits in the metric columns apply to acceptance, with no numerical test temperature. See p. 1 note C.",
            compatibility=f"The supplier explicitly lists {shared} on the same row. Each named temper has a separate selection. Shared typicals and limits are not independent tests.",
        )
        yield (
            c,
            (
                HYDRO.data(
                    c,
                    "k",
                    k,
                    "W/(m*K)",
                    location,
                    "supplier data sheet",
                    ts=(25,),
                    tu="degC",
                    statistic="typical",
                    basis="typical",
                    notes=c.compatibility,
                ),
            ),
        )


def _kaiser():
    c = KAISER.condition(
        "6061",
        "6061 · sheet, coil and plate · Kaiser",
        "Al6061",
        "rolled",
        "unspecified",
        "rolled products, temper not specified for these values",
        form="sheet, coil and plate",
        manufacturer="Kaiser Aluminum",
        kind="typical",
        transitions=(
            Transition(
                "melting range",
                855.15,
                925.15,
                KAISER.code,
                "p. 2, physical properties",
                "582–652 °C, supplier typical. No latent heat or liquid fraction implied.",
            ),
        ),
        compatibility="One product-family scope only. Values not assigned to specific tempers.",
    )
    yield (
        c,
        (
            KAISER.data(
                c,
                "rho",
                2.70,
                "Mg/m^3",
                "p. 2, nominal density",
                "supplier data sheet",
                ts=(20,),
                tu="degC",
                statistic="nominal",
                basis="typical",
            ),
            KAISER.data(
                c,
                "cp",
                896,
                "J/(kg*K)",
                "p. 2, specific heat",
                "supplier data sheet",
                ts=(100,),
                tu="degC",
                statistic="typical",
                basis="typical",
            ),
            KAISER.data(
                c,
                "alpha_mean",
                23.6,
                "micrometer/(m*K)",
                "p. 2, linear expansion",
                "interval mean from 20 to 100 °C",
                ts=(100,),
                tu="degC",
                basis="typical",
                reference_K=293.15,
            ),
        ),
    )
    for temper, label, k, tensile in (
        ("O", "O", 180, None),
        ("T451", "T451", 154, (241, 145, 25, 65, 165, 68.3)),
        ("T6", "T6, T651", 167, (310, 276, 17, 95, 207, 68.3)),
        ("T651", "T6, T651", 167, (310, 276, 17, 95, 207, 68.3)),
    ):
        c = KAISER.condition(
            "6061-" + temper.lower(),
            f"6061-{temper} · rolled · Kaiser",
            "Al6061",
            "rolled",
            temper,
            "6061-" + temper,
            temper=temper,
            form="sheet, coil and plate",
            manufacturer="Kaiser Aluminum",
            kind="typical",
            details="Metric typicals. Strength specimen Ø0.500 in, elongation 4D. Mechanical test temperature unspecified. The paired rounded unit columns are not exact conversions.",
            compatibility=f"Only Kaiser values explicitly labelled {label}. Shared T6 and T651 typicals do not imply identical treatment or independent tests.",
        )
        data = [
            KAISER.data(
                c,
                "k",
                k,
                "W/(m*K)",
                f"p. 2, thermal conductivity, {label}",
                "supplier data sheet",
                ts=(20,),
                tu="degC",
                statistic="typical",
                basis="typical",
                notes=c.compatibility,
            )
        ]
        if tensile:
            for key, value, unit in zip(
                (
                    "sigma_uts",
                    "sigma_y",
                    "elongation",
                    "brinell_hardness",
                    "shear_strength",
                    "E",
                ),
                tensile,
                ("MPa", "MPa", "%", "1", "MPa", "GPa"),
                strict=True,
            ):
                data.append(
                    KAISER.data(
                        c,
                        key,
                        value,
                        unit,
                        f"p. 1, typical mechanical properties, {label}",
                        "Brinell, 500 kg, 10 mm"
                        if key == "brinell_hardness"
                        else "supplier mechanical table",
                        unlocated="unknown",
                        statistic="typical",
                        basis="typical",
                        yield_definition="unspecified" if key == "sigma_y" else "",
                    )
                )
        yield c, tuple(data)


def _certificates():
    for doc, ident, manufacturer, shape, locator, values in (
        (
            SAPA,
            "62780",
            "Sapa",
            "1.5 in square bar",
            "PDF p. 10, test 62780, actual",
            (43.0, 40.0, 11.7),
        ),
        (
            SAPA,
            "68163",
            "Sapa",
            "0.375 × 2 in rectangular bar",
            "PDF p. 12, test 68163, actual",
            (43.5, 40.6, 16.6),
        ),
        (
            ALCOA,
            "69051",
            "Alcoa",
            "4 × 6 in rectangular bar",
            "PDF p. 76, Fig. 61, lot ending 69051-001",
            (59.1, 54.8, 10.5),
        ),
    ):
        c = doc.condition(
            "6061-t6511-" + ident,
            f"6061-T6511 · {manufacturer} · {shape}",
            "Al6061",
            "extruded",
            "T6511",
            "6061-T6511 extrusion",
            temper="T6511",
            form=shape,
            manufacturer=manufacturer,
            details="One report. Test temperature and axis unreported. Chemistry specifications do not establish lot chemistry.",
            compatibility="One certificate and one product dimension. No inference about population, typical or limiting values.",
        )
        yield (
            c,
            tuple(
                doc.data(
                    c,
                    key,
                    value,
                    unit,
                    locator,
                    "ASTM B221-08 and B557-06 certificate"
                    if doc == SAPA
                    else "ASTM B221-96 certificate",
                    unlocated="unknown",
                    n=1,
                    statistic="individual reported test",
                    specimen_id=ident,
                    yield_definition="unspecified" if key == "sigma_y" else "",
                )
                for key, value, unit in zip(
                    ("sigma_uts", "sigma_y", "elongation"),
                    values,
                    ("ksi", "ksi", "%"),
                    strict=True,
                )
            ),
        )


def entries():
    yield from _hydro()
    yield from _kaiser()
    yield from _certificates()
