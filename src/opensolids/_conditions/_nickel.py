"""Manufacturer data for nickel alloys. Footnotes apply only to their cited columns."""

from dataclasses import replace

from .._temperature import coordinate
from ._identity import Step, Transition, cycle
from ._publication import Publication

_TERMS = "Selected numerical facts from a manufacturer bulletin. No grant to redistribute the document. Typical data only, subject to revision."
_PREFIX = (
    "https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-"
)
SM625 = Publication(
    "special-metals-625",
    "Special Metals Corporation (August 2013). INCONEL alloy 625. Tables 1–4 and 6.",
    _PREFIX + "625.pdf",
    "f5379cccfe1fe760ebdc20e3f590e709e5acd1c0063d212d4ae5fd6568496d98",
    _TERMS,
    _PREFIX + "625.pdf#page=1",
)
SM718 = Publication(
    "special-metals-718",
    "Special Metals Corporation (September 2007). INCONEL alloy 718. SMC-045.",
    _PREFIX + "718.pdf",
    "6c9c60dc272cb4f7275091e02779879760afcb1801fc9bd04fbfca239907da90",
    _TERMS,
    _PREFIX + "718.pdf#page=1",
)
_COMPOSITION_625 = "Table 1 grade limits in wt%, Ni ≥58, Cr 20–23, Mo 8–10, Nb+Ta 3.15–4.15, Fe ≤5, C ≤0.10. No heat analysis."
_COMPOSITION_718 = "Table 1 grade limits in wt%, Ni+Co 50–55, Cr 17–21, Nb+Ta 4.75–5.50, Mo 2.80–3.30, Ti 0.65–1.15, Al 0.20–0.80, Fe balance. No heat analysis."


def _condition(
    pub, slug, label, route, treatment, state, compatibility, *, existing="", **kwargs
):
    alloy = "IN625" if pub is SM625 else "IN718"
    c = pub.condition(
        slug,
        f"{alloy} · {label} · Special Metals",
        alloy,
        route,
        treatment,
        state,
        compatibility=compatibility,
        manufacturer="Special Metals (bulletin)",
        composition=_COMPOSITION_625 if pub is SM625 else _COMPOSITION_718,
        kind="typical",
        **kwargs,
    )
    return replace(c, id="table:" + existing, aliases=(existing,)) if existing else c


def _step(operation, deg_f, hours=None, cooling="", details=""):
    return Step(
        operation,
        coordinate(None, "kelvin", deg_f, "degF"),
        None if hours is None else hours * 3600,
        cooling,
        f"{deg_f} °F" + (". " + details if details else ""),
    )


def _expansion(pub, c, where, temperatures, means):
    # Select the Fahrenheit column because the length reference is precisely
    # 70 °F. A paired rounded Celsius label is not a second coordinate.
    args = {
        "ts": temperatures,
        "tu": "degF",
        "reference_K": coordinate(None, "kelvin", 70, "degF"),
        "linear": True,
    }
    yield pub.data(
        c,
        "alpha_mean",
        means,
        "ppm/delta_degF",
        where,
        "technical expansion from 70 °F",
        basis="manufacturer",
        **args,
    )
    yield pub.data(
        c,
        "eps_th",
        tuple(round(a * (t - 70), 7) for a, t in zip(means, temperatures, strict=True)),
        "micrometer/m",
        where,
        "secant_to_strain",
        basis="derived",
        statistic="technical coefficient × (T − 70 °F)",
        original_unit="ppm/delta_degF",
        original_values=means,
        **args,
    )


def _alloy625():
    c = _condition(
        SM625,
        "typical",
        "grade-level physical properties",
        "unspecified",
        "unspecified",
        "product and treatment unspecified",
        "General constants and calculated specific heat only. No assignment to an annealing schedule or product.",
        existing="special-metals-625-nominal",
        transitions=(
            Transition(
                "melting range",
                1563.15,
                1623.15,
                SM625.code,
                "Table 2, p. 2",
                "Printed 1290–1350 °C range. No phase fraction or transformation kinetics.",
            ),
        ),
    )
    yield (
        c,
        (
            SM625.data(
                c,
                "rho",
                8.44,
                "g/cm^3",
                "Table 2, p. 2",
                "supplier typical",
                basis="manufacturer",
                unlocated="unspecified",
            ),
            SM625.data(
                c,
                "cp",
                (402, 410, 427, 456, 481, 511, 536, 565, 590, 620, 645, 670),
                "J/(kg*K)",
                "Table 2, p. 2, note a",
                "manufacturer calculation",
                ts=(-18, 21, 93, 204, 316, 427, 538, 649, 760, 871, 982, 1093),
                tu="degC",
                linear=True,
                basis="calculated",
                notes="Calculated values. The table does not identify the product or heat treatment.",
            ),
        ),
    )
    c = _condition(
        SM625,
        "expansion",
        "mean expansion from 70 °F",
        "unspecified",
        "unspecified",
        "unspecified material for expansion",
        "Table 3 note a identifies the length reference. Note c applies to the transport columns only.",
    )
    yield (
        c,
        tuple(
            _expansion(
                SM625,
                c,
                "Table 3, p. 2, note a",
                (200, 400, 600, 800, 1000, 1200, 1400, 1600, 1700),
                (7.1, 7.3, 7.4, 7.6, 7.8, 8.2, 8.5, 8.8, 9.0),
            )
        ),
    )
    c = _condition(
        SM625,
        "anneal2100",
        "annealed at 2100 °F for 1 h",
        "unspecified",
        "annealed",
        "annealed at 2100 °F for 1 h, cooling unspecified",
        "Table 3 note c covers conductivity and resistivity. Both columns have a blank at 927 °C. The gap is preserved.",
        steps=(_step("anneal", 2100, 1),),
    )
    datasets = []
    for k, unit, ts, ys, method in (
        (
            "k",
            "W/(m*K)",
            (-157, -129, -73, -18, 21, 38, 93, 204, 316, 427, 538, 649, 760, 871, 982),
            (
                7.2,
                7.5,
                8.4,
                9.2,
                9.8,
                10.1,
                10.8,
                12.5,
                14.1,
                15.7,
                17.5,
                19.0,
                20.8,
                22.8,
                25.2,
            ),
            "Battelle Memorial Institute measurements, note b",
        ),
        (
            "electrical_resistivity",
            "microohm*cm",
            (21, 38, 93, 204, 316, 427, 538, 649, 760, 871, 982, 1093),
            (129, 130, 132, 134, 135, 136, 138, 138, 137, 136, 135, 134),
            "manufacturer table, test method unspecified",
        ),
    ):
        j = ts.index(982)
        for part in (slice(j), slice(j, None)):
            datasets.append(
                SM625.data(
                    c,
                    k,
                    ys[part],
                    unit,
                    "Table 3, p. 2, note c",
                    method,
                    basis="measured" if k == "k" else "manufacturer",
                    ts=ts[part],
                    tu="degC",
                    linear=len(ts[part]) > 1,
                )
            )
    yield c, tuple(datasets)

    for i, (code, treatment, state) in enumerate(
        (
            ("rod-annealed", "annealed", "annealed"),
            ("rod-solution", "solution_treated", "solution treated"),
        )
    ):
        c = _condition(
            SM625,
            code,
            f"¾ in hot-rolled rod · {state}",
            "wrought",
            treatment,
            state,
            "One dynamic test series per rod treatment. No static modulus or particular heat schedule inferred.",
            existing="special-metals-625" if i else "",
            form="¾ in rod",
            work_history="hot rolled",
            steps=(Step(state),),
            details="Table 4, note a. Dynamic testing. Exact frequencies and heat treatment cycle unavailable.",
        )
        yield (
            c,
            tuple(
                SM625.data(
                    c,
                    k,
                    pair[i],
                    u,
                    f"Table 4, p. 3, {state}, note a",
                    "dynamic elasticity",
                    ts=(21, 93, 204, 316, 427, 538, 649, 760, 871),
                    tu="degC",
                    linear=True,
                    basis="manufacturer",
                )
                for k, u, pair in (
                    (
                        "E_dynamic",
                        "GPa",
                        (
                            (
                                207.5,
                                204.1,
                                197.9,
                                191.7,
                                185.5,
                                178.6,
                                170.3,
                                160.6,
                                147.5,
                            ),
                            (
                                204.8,
                                200.6,
                                193.7,
                                187.5,
                                180.6,
                                173.1,
                                165.5,
                                157.2,
                                148.2,
                            ),
                        ),
                    ),
                    (
                        "G_dynamic",
                        "GPa",
                        (
                            (81.4, 80, 76.5, 74.5, 71.7, 68.3, 64.8, 60, 55.2),
                            (78, 76.5, 74.5, 71.7, 68.9, 66.2, 63.4, 60.7, 57.2),
                        ),
                    ),
                    (
                        "nu_dynamic",
                        "1",
                        (
                            (
                                0.278,
                                0.280,
                                0.286,
                                0.290,
                                0.295,
                                0.305,
                                0.321,
                                0.340,
                                0.336,
                            ),
                            (
                                0.312,
                                0.311,
                                0.303,
                                0.300,
                                0.302,
                                0.312,
                                0.314,
                                0.305,
                                0.289,
                            ),
                        ),
                    ),
                )
            ),
        )
    for suffix, exposure, room, hot in (
        ("baseline", None, (965.3, 479.2, 54), None),
        ("1200", 649, (1213.5, 872.2, 30), (1010.1, 734.3, 54)),
        ("1400", 760, (1123.8, 737.7, 26), (584.7, 544.7, 62)),
        ("1600", 871, (992.8, 528.8, 34), (284.1, 275.8, 80)),
    ):
        history = f"2000 h at {suffix} °F" if exposure else "no exposure"
        c = _condition(
            SM625,
            "bar-" + suffix,
            f"annealed bar · {history}",
            "rolled",
            "annealed_exposed" if exposure else "annealed",
            f"annealed, {history}",
            "Room and exposure-temperature test groups after the indicated history. No strength versus temperature curve or aging law.",
            form="bar",
            work_history="hot rolled",
            prior_exposure=history,
            steps=(Step("anneal"),)
            + (
                (cycle("thermal exposure", exposure, 2000, details=history),)
                if exposure
                else ()
            ),
            details="Table 6. Exposure and test points use the same printed Celsius coordinates. Initial anneal unspecified.",
        )
        yield (
            c,
            _tensile(
                SM625,
                c,
                "Table 6, p. 4, " + history,
                ((exposure, *hot),) if hot else (),
                room,
                offset=True,
                metric=True,
            ),
        )


def _tensile(pub, c, where, rows, room=None, *, offset=False, metric=False):
    """Do not assign a Kelvin temperature to 'room', even if the same row has hot tests."""
    fields = (
        ("sigma_uts", "MPa" if metric else "ksi"),
        ("sigma_y", "MPa" if metric else "ksi"),
        ("elongation", "%"),
        ("reduction_of_area", "%"),
    )
    n = len(room) if room else len(rows[0]) - 1
    datasets = []
    for i, (k, u) in enumerate(fields[:n]):
        args = {
            "basis": "manufacturer",
            "yield_definition": (
                "0.2% offset" if offset else "yield strength, offset unspecified"
            )
            if k == "sigma_y"
            else "",
        }
        if room:
            datasets.append(
                pub.data(c, k, room[i], u, where + ", room", "tension", **args)
            )
        if rows:
            datasets.append(
                pub.data(
                    c,
                    k,
                    tuple(row[i + 1] for row in rows),
                    u,
                    where,
                    "tension",
                    ts=tuple(row[0] for row in rows),
                    tu="degC" if metric else "degF",
                    **args,
                )
            )
    return tuple(datasets)


def _aged(solution, minutes=60, cooling="", ramp="", final_hours=None):
    """Specific 718 two-stage cycles. Total aging time is never the second dwell."""
    high = solution == 1950
    return (
        _step("anneal", solution, minutes / 60, cooling),
        _step("age", 1400 if high else 1325, 10 if high else 8, ramp or "furnace cool"),
        _step(
            "second stage",
            1200 if high else 1150,
            final_hours,
            details=""
            if final_hours
            else ("20 h total aging" if high else "18 h total aging"),
        ),
    )


def _alloy718():
    c = _condition(
        SM718,
        "typical",
        "grade-level physical properties",
        "unspecified",
        "unspecified",
        "unspecified product and heat treatment",
        "Table 2 heat capacity only. Densities are specified by heat treatment in the same table.",
        transitions=(
            Transition(
                "melting range",
                1533.15,
                1609.15,
                SM718.code,
                "Table 2, p. 1",
                "1260–1336 °C manufacturer range. No kinetics, liquid fraction or latent heat implied.",
            ),
        ),
    )
    yield (
        c,
        (
            SM718.data(
                c,
                "cp",
                435,
                "J/(kg*K)",
                "Table 2, p. 1",
                "manufacturer typical",
                ts=(21,),
                tu="degC",
                basis="manufacturer",
            ),
        ),
    )
    # The bulletin explicitly specifies dynamic testing in Table 4. That
    # footnote does not cover Table 3 on the preceding page.
    c = _condition(
        SM718,
        "sheet",
        "cold-rolled sheet · AMS 5596B",
        "rolled",
        "heat_treated",
        "AMS 5596B, cycle not given",
        "Table 3 does not specify static or dynamic testing. Do not infer one modulus from another. At 70 °F the printed E, G and ν do not satisfy isotropic closure.",
        form="sheet",
        work_history="cold rolled",
        steps=(Step("AMS 5596B"),),
    )
    yield (
        c,
        tuple(
            SM718.data(
                c,
                k,
                values,
                u,
                "Table 3, p. 1, note a",
                "elasticity, test method unspecified",
                ts=(-308, -86, 70, 100, 200, 300, 400, 500),
                tu="degF",
                basis="manufacturer",
                notes=c.compatibility,
            )
            for k, u, values in (
                (
                    "E_unspecified",
                    "Mpsi",
                    (31.3, 30.6, 29.0, 29.8, 29.4, 28.8, 28.5, 28.0),
                ),
                (
                    "G_unspecified",
                    "Mpsi",
                    (12.5, 11.8, 11.6, 11.5, 11.3, 11.1, 10.9, 10.6),
                ),
                (
                    "nu_unspecified",
                    "1",
                    (0.25, 0.30, 0.29, 0.30, 0.31, 0.30, 0.31, 0.32),
                ),
            )
        ),
    )
    c = _condition(
        SM718,
        "flat",
        "hot-rolled flat · dynamic moduli",
        "rolled",
        "annealed_double_aged",
        "1800 °F anneal and two-stage aging",
        "Table 4 flat only. The unspecified product in Table 5 cannot establish transport for this flat.",
        form="flat",
        work_history="hot rolled",
        steps=_aged(1800, cooling="air", ramp="furnace cool 20 °F/h"),
        details="Dynamic bending 813 to 571 Hz and torsion 3110 to 2097 Hz. Poisson ratio calculated by the publisher from E and G. Retain their precision.",
    )
    yield (
        c,
        tuple(
            SM718.data(
                c,
                k,
                values,
                u,
                "Table 4, p. 2, notes a and b",
                "dynamic bending and torsion",
                ts=(70, *range(100, 2001, 100)),
                tu="degF",
                basis="calculated" if k == "nu_dynamic" else "measured",
                linear=True,
            )
            for k, u, values in (
                (
                    "E_dynamic",
                    "Mpsi",
                    (
                        29,
                        28.8,
                        28.4,
                        28,
                        27.6,
                        27.1,
                        26.7,
                        26.2,
                        25.8,
                        25.3,
                        24.8,
                        24.2,
                        23.7,
                        23,
                        22.3,
                        21.3,
                        20.2,
                        18.8,
                        17.4,
                        15.9,
                        14.3,
                    ),
                ),
                (
                    "G_dynamic",
                    "Mpsi",
                    (
                        11.2,
                        11.2,
                        11,
                        10.9,
                        10.8,
                        10.6,
                        10.5,
                        10.3,
                        10.1,
                        9.9,
                        9.7,
                        9.5,
                        9.2,
                        8.9,
                        8.5,
                        8.1,
                        7.6,
                        7.1,
                        6.5,
                        5.8,
                        5.1,
                    ),
                ),
                (
                    "nu_dynamic",
                    "1",
                    (
                        0.294,
                        0.291,
                        0.288,
                        0.280,
                        0.280,
                        0.275,
                        0.272,
                        0.273,
                        0.271,
                        0.272,
                        0.271,
                        0.276,
                        0.283,
                        0.292,
                        0.306,
                        0.321,
                        0.331,
                        0.334,
                        0.341,
                        0.366,
                        0.402,
                    ),
                ),
            )
        ),
    )
    for suffix, treatment, steps, conductivity, resistivity in (
        (
            "ann1800",
            "annealed",
            (_step("anneal", 1800, 1),),
            (77, 86, 98, 111, 123, 135, 147, 160, 173, 185, 196),
            (753, 762, 772, 775, 784, 798, 805, 802, 799, 801, 811),
        ),
        (
            "aged1800",
            "annealed_double_aged",
            _aged(1800, ramp="furnace cool 20 °F/h"),
            (79, 87, 100, 112, 124, 136, 148, 161, 173, 186, 199),
            (725, 733, 755, 768, 775, 788, 794, 797, 796, 800, 796),
        ),
    ):
        state = "1800 °F for 1 h" + (
            " and two-stage aging" if len(steps) > 1 else " anneal"
        )
        c = _condition(
            SM718,
            suffix,
            state,
            "unspecified",
            treatment,
            state,
            "Table 5 note a only. The expansion column has its own history. Conductivity is calculated from resistivity. No change-of-state or exposure-time model.",
            steps=steps,
            details="Supplier conductivity from resistivity. Btu uses Pint’s ISO convention, 1055.056 J. No product form or cooling from solution temperature is specified.",
        )
        temps = (70, *range(200, 2001, 200))
        yield (
            c,
            (
                SM718.data(
                    c,
                    "k",
                    conductivity,
                    "Btu*inch/(ft^2*hr*delta_degF)",
                    "Table 5, p. 2, note a",
                    "calculated from electrical resistivity",
                    ts=temps,
                    tu="degF",
                    linear=True,
                    basis="calculated",
                ),
                SM718.data(
                    c,
                    "electrical_resistivity",
                    resistivity,
                    "ohm*circular_mil/ft",
                    "Table 5, p. 2, note a",
                    "supplier tabulation",
                    ts=temps,
                    tu="degF",
                    linear=True,
                    basis="manufacturer",
                ),
            ),
        )
    c = _condition(
        SM718,
        "expansion",
        "1750 °F anneal · mean expansion",
        "unspecified",
        "annealed_double_aged",
        "1750 °F for 1 h then 1325 °F and 1150 °F for 8 h each",
        "Table 5 notes b and c only. The −320 °F entry (note d) covers two other conditions and remains unassigned.",
        steps=(
            _step("anneal", 1750, 1),
            _step("age", 1325, 8, "furnace cool"),
            _step("second stage", 1150, 8, "air"),
        ),
    )
    yield (
        c,
        tuple(
            _expansion(
                SM718,
                c,
                "Table 5, p. 2, notes b and c",
                (200, 400, 600, 800, 1000, 1200, 1400),
                (7.31, 7.53, 7.74, 7.97, 8.09, 8.39, 8.91),
            )
        ),
    )


def _rounds():
    c = _condition(
        SM718,
        "round-4",
        "4 in round · single heat",
        "rolled",
        "annealed_double_aged",
        "1950 °F anneal, 1400 and 1200 °F aging",
        "Table 19, one heat of hot-rolled round. No interpolation or assignment of a temperature to the room result.",
        form="4 in round",
        work_history="hot rolled",
        steps=_aged(1950, ramp="furnace cool 100 °F/h", final_hours=8),
    )
    yield (
        c,
        _tensile(
            SM718,
            c,
            "Table 19, p. 10",
            (
                (600, 183.5, 156, 16, 34),
                (1000, 173, 148, 16, 30),
                (1200, 160, 140, 15, 25),
                (1300, 146, 135, 8, 10),
                (1400, 123.5, 116, 5, 10),
                (1500, 105, 100, 15, 20),
            ),
            (198, 163, 21, 30),
            offset=True,
        ),
    )
    c = _condition(
        SM718,
        "round-5-8",
        "⅝ in round · 1800 °F anneal",
        "rolled",
        "annealed_double_aged",
        "1800 °F anneal, 1325 and 1150 °F aging",
        "Table 20 only. Table 22 repeats hot values but its room result differs. No proof offset assumed.",
        form="⅝ in round",
        work_history="hot rolled",
        steps=_aged(1800),
    )
    yield (
        c,
        _tensile(
            SM718,
            c,
            "Table 20, p. 10",
            (
                (-320, 237, 173.5, 26, 27),
                (-60, 201.5, 158, 23, 33.5),
                (80, 190.5, 153.5, 22, 32.5),
                (1200, 164.5, 145, 28, 59.2),
                (1300, 145.5, 133, 22, 34),
            ),
        ),
    )
    for anneal, room, points in (
        (
            1800,
            (187, 165.9, 17, 23),
            (
                (-423, 237.2, 194.9, 13.5, 11.5),
                (-320, 229, 186.8, 14, 14),
                (-110, 198.9, 174.4, 17.2, 20),
            ),
        ),
        (
            1950,
            (181.5, 147.7, 19, 24.5),
            (
                (-423, 244.2, 186.8, 16.5, 18),
                (-320, 228.7, 176.7, 17.5, 19.5),
                (-110, 195.9, 158.1, 15, 18.5),
            ),
        ),
    ):
        c = _condition(
            SM718,
            f"forging-{anneal}",
            f"forging · {anneal} °F anneal · short transverse",
            "forged",
            "annealed_double_aged",
            f"{anneal} °F for 45 min, air cooled then two-stage aging",
            "Table 21. One short-transverse processing group with a 4D elongation gauge. Room has no assigned temperature.",
            form="4 × 9 × 15 in forging",
            orientation="short transverse",
            steps=_aged(anneal, 45, "air"),
        )
        yield (
            c,
            _tensile(
                SM718,
                c,
                f"Table 21, p. 10, {anneal} °F anneal",
                points,
                room,
                offset=True,
            ),
        )


def _sheet_tension():
    for annealed, exposed, rows in (
        (
            True,
            False,
            (
                (-110, 212, 168.5, 25),
                (85, 196, 163, 21),
                (350, 191, 153, 20),
                (650, 171.5, 141.5, 20),
                (800, 188, 141, 23),
                (1000, 169, 135, 24),
            ),
        ),
        (True, True, ((85, 197, 162.5, 21), (650, 172, 137.5, 23))),
        (
            False,
            False,
            (
                (-320, 260.5, 229, 13),
                (-110, 232, 206.5, 17),
                (85, 221, 198.5, 12),
                (350, 205, 188.5, 12),
                (650, 193.5, 179, 12),
                (1000, 180.5, 165.3, 10),
            ),
        ),
        (False, True, ((85, 212, 195.5, 13), (650, 198.5, 182, 13))),
    ):
        history = "1000 h at 650 °F under 40 ksi" if exposed else ""
        treatment = "annealed and aged" if annealed else "aged"
        c = _condition(
            SM718,
            "reduced-" + ("aa" if annealed else "a") + ("-exposed" if exposed else ""),
            f"0.027 in · {treatment}" + (" · prior load" if exposed else ""),
            "rolled",
            treatment.replace(" and ", "_") + ("_exposed" if exposed else ""),
            f"20% cold reduction, {treatment} per AMS 5596"
            + (f", {history}" if history else ""),
            "Table 27, transverse only. Superscript b distinguishes prior stress and thermal exposure. Notch tests cannot fill missing uniaxial cells.",
            form="0.027 in sheet",
            orientation="transverse",
            work_history="cold rolled, 20% reduction",
            prior_exposure=history,
            steps=(Step("cold roll", details="20% reduction"),)
            + ((Step("anneal"),) if annealed else ())
            + (Step("age", details="AMS 5596"),)
            + (
                (_step("prior exposure", 650, 1000, details="under 40 ksi"),)
                if exposed
                else ()
            ),
        )
        yield (
            c,
            _tensile(
                SM718,
                c,
                "Table 27, p. 13, "
                + treatment
                + (", note b" if exposed else ", unmarked"),
                rows,
                offset=True,
            ),
        )
    # Table 28 in printed order per heat. Each row is temperature [°F]
    # followed by UTS, YS [ksi] and elongation [%] for L and (where given) T.
    for heat, gauge, code, rows in (
        (
            1,
            "0.010",
            "ann",
            (
                (75, 114, 47.3, 43, 116, 47, 49),
                (-320, 152, 70.7, 50, 157, 75.8, 43),
                (-423, 187, 97.3, 49, 176, 91.8, 40),
            ),
        ),
        (
            1,
            "0.010",
            "aa",
            (
                (75, 192, 155, 21, 189, 154, 20),
                (-320, 243, 186, 26, 239, 181, 22),
                (-423, 267, 200, 21, 262, 195, 21),
            ),
        ),
        (
            2,
            "0.031",
            "aa",
            (
                (75, 195, 157, 20, 194, 157, 20),
                (-100, 214, 171, 23, 213, 170, 23),
                (-320, 232, 185, 33, 247, 192, 26),
                (-423, 278, 205, 28, 276, 204, 27),
            ),
        ),
        (
            2,
            "0.031",
            "20",
            (
                (75, 214, 197, 15, 204, 183, 13),
                (-320, 268, 227, 25, 254, 214, 21),
                (-423, 286, 239, 28, 281, 228, 22),
            ),
        ),
        (
            3,
            "0.018–0.025",
            "30",
            (
                (75, 230, 218, 7, 223, 206, 7),
                (-100, 249, 230, 11, 242, 218, 8),
                (-320, 292, 259, 16, 273, 238, 13),
                (-423, 309, 269, 15, 295, 251, 16),
            ),
        ),
        (
            3,
            "0.018–0.025",
            "50",
            ((75, 240, 231, 6), (-320, 297, 274, 9), (-423, 337, 287, 12)),
        ),
    ):
        cold = code.isnumeric()
        state = {"ann": "annealed", "aa": "annealed and aged"}.get(
            code, f"{code}% cold rolled and aged"
        )
        for start, direction in ((1, "longitudinal"), (4, "transverse")):
            if start >= len(rows[0]):
                continue
            c = _condition(
                SM718,
                f"h{heat}-{code}-{direction[0]}",
                f"heat {heat} · {state} · {direction}",
                "rolled" if cold else "wrought",
                "aged" if cold else "annealed" if code == "ann" else "annealed_aged",
                state,
                "Table 28. Each grade, heat, reduction, treatment and test direction is separate. Yield offset unspecified. No notch data used.",
                variant=f"Heat {heat}",
                form=f"{gauge} in sheet",
                orientation=direction,
                parameters=(("heat_id", str(heat)),)
                + ((("cold_reduction_pct", code),) if cold else ()),
                work_history=f"{code}% cold rolled" if cold else "",
                details="Heat treatment to 5596 per heading. Exact cycle unavailable.",
                steps=(
                    (Step("cold roll", details=f"{code}% reduction"),)
                    if cold
                    else (Step("anneal"),)
                )
                + (() if code == "ann" else (Step("age"),)),
            )
            points = tuple((r[0], *r[start : start + 3]) for r in reversed(rows))
            yield (
                c,
                _tensile(
                    SM718,
                    c,
                    f"Table 28, p. 14, heat {heat}, {state}, {direction}",
                    points,
                ),
            )


def entries():
    yield from _alloy625()
    yield from _alloy718()
    yield from _rounds()
    yield from _sheet_tension()
