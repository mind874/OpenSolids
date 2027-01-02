"""Wire-arc 718. Rate, orientation, block geometry and aging stay separate."""

from ._identity import cycle
from ._publication import CC_BY, CC_URL, Publication

_ARC = Publication(
    "song25-waam",
    "R.-H. Song et al. (2025). High-Temperature Mechanical Properties and the Portevin-Le Chatelier Effect for Wire Arc Additively Manufactured Inconel 718 Superalloy. Metals 15, 949.",
    "https://www.mdpi.com/2075-4701/15/9/949",
    "86347fdd0882b90b6d6c7871566980b4b20790fe6813cf64fa93ab8412775faf",
    CC_BY,
    CC_URL,
    "10.3390/met15090949",
)

_WALL = Publication(
    "song23-arc",
    "J. Song, X. A. Jimenez, C. Russell, A. C. To & Y. Fu (2023). Unusually high room and elevated-temperature tensile properties observed in direct aged wire-arc directed energy deposited Inconel 718. Scientific Reports 13, 19235.",
    "https://www.nature.com/articles/s41598-023-46674-z",
    "0723718088cf1ff143ee0a2d1eca8913ec17312433e72a80f0d196142c00a1c4",
    CC_BY,
    CC_URL,
    "10.1038/s41598-023-46674-z",
)

# Table 2 transposed. Each row is E (GPa), YS and UTS (MPa), elongation (%)
# with the associated ±. Strain rates are the three actual tests, in 1/s.
_UNITS = (("E", "GPa"), ("sigma_y", "MPa"), ("sigma_uts", "MPa"), ("elongation", "%"))
_RATES = {
    "TD": (
        (152, 5, 359, 12, 707, 7, 32, 2),
        (162, 6, 370, 9, 694, 3, 22, 2),
        (145, 18, 367, 1, 695, 11, 32, 3),
    ),
    "ID": (
        (159, 7, 350, 6, 667, 19, 25, 4),
        (161, 17, 357, 0, 637, 27, 18, 6),
        (142, 1, 359, 3, 633, 13, 17, 3),
    ),
    "GD": (
        (131, 6, 340, 5, 683, 12, 26, 3),
        (142, 10, 344, 6, 695, 4, 34, 3),
        (137, 5, 352, 1, 706, 2, 37, 2),
    ),
    "wrought": (
        (174, 1, 282, 5, 675, 7, 52, 1),
        (167, 4, 308, 18, 755, 20, 50, 1),
        (163, 1, 335, 6, 823, 14, 50, 1),
    ),
}


def _rates():
    for direction, series in _RATES.items():
        wrought = direction == "wrought"
        block = "plate" if direction == "ID" else "wall"
        for exponent, values in enumerate(series, 2):
            rate = f"1e-{exponent}"
            params = (("strain_rate_per_s", rate),)
            if not wrought:
                params += (
                    ("layers", "7" if block == "plate" else "41"),
                    (
                        "block_TD_ID_GD_mm",
                        "190 × 100 × 25" if block == "plate" else "190 × 27 × 150",
                    ),
                    ("substrate", "304 stainless, 20 mm thick"),
                    ("wire_diameter_mm", "1.2"),
                    ("current_A", "120"),
                    ("voltage_V", "13.6"),
                    ("wire_feed_m_min", "4.2"),
                    ("shielding", "98% Ar, 2% O2, 15 L/min reported Ar flow"),
                    ("pattern", "stripe, 4 mm zigzag, 2.5 mm lap"),
                    ("robot", "Yaskawa AR2010"),
                )
            form = "wrought product" if wrought else "deposited " + block
            state = (
                "solution treated without aging"
                if wrought
                else f"as deposited, {block}, {direction}"
            )
            group = direction if wrought else f"{block}-{direction.lower()}"
            desc = f"{state} · {rate} /s"
            c = _ARC.condition(
                f"718-{group}-{rate}",
                f"IN718 · {desc} · Song 2025",
                "IN718",
                "wrought" if wrought else "WAAM",
                "solution_treated" if wrought else "as_deposited",
                desc,
                orientation="" if wrought else direction,
                build_direction="" if wrought else "GD (growth)",
                form=form,
                parameters=params,
                composition=(
                    "Table 1 wt% Ni balance, Cr 18.05, Fe 18.00, Nb 5.42, Mo 2.90, Ti 0.91, Al 0.48, C 0.023"
                    if wrought
                    else "Table 1 wire wt% Ni balance, Cr 18.56, Fe 17.80, Nb 5.01, Mo 2.87, Ti 0.97, Al 0.60, C 0.04"
                ),
                details=(
                    "Wrought comparison column, §3.2. Solution schedule and orientation unspecified."
                    if wrought
                    else "Fig. 1, §§2.1–2.2. TD follows the stripe, ID is transverse to stripe advance and GD is the stacking axis. Gauge Ø5 × 30 mm. No subsequent aging applied to Table 2 WAAM tests."
                ),
                compatibility=(
                    "Single wrought comparison at one rate. Do not infer a WAAM axis."
                    if wrought
                    else "TD and GD from the 41-layer wall. ID from the 7-layer plate. The comparison includes a geometry change. No mixing of axes, build dimensions, or strain rates."
                ),
            )
            yield (
                c,
                tuple(
                    _ARC.data(
                        c,
                        key,
                        values[i * 2],
                        unit,
                        f"p. 6, Table 2, {direction} at {rate} /s, §§2.2 and 3.2",
                        "uniaxial tensile test, high-temperature extensometer, strain control"
                        if not wrought
                        else "wrought tensile comparison reported in Table 2",
                        ts=(500,),
                        tu="degC",
                        statistic="reported tensile result",
                        n=None if wrought else 3,
                        uncertainties=(values[2 * i + 1],),
                        uncertainty_kind="reported ±, error definition unspecified, subject to rounding",
                        yield_definition="0.2% offset" if key == "sigma_y" else "",
                        notes=f"Strain rate {rate} /s. A printed zero spread indicates limited precision. Figure 3 curves include horizontal shifts and are excluded.",
                    )
                    for i, (key, unit) in enumerate(_UNITS)
                ),
            )


# J. Song et al., Fig. 5. RT values by aging schedule in the units above.
# Only explicitly stated results have more precision than a chart reading.
_RT = {
    "AF": ((105.2, 427.7, 787.4, 36.2),),
    "DA": (
        (110, 625, 955, 34.5),
        (104, None, 1263.1, 18.6),
        (105, 885, 1220, 17.5),
        (105, 650, 1125, 14.5),
    ),
    "HA": (
        (150, 330, 685, 45.5),
        (176, 800, 990, 21.5),
        (204, 935, 1160, 8),
        (185, 770, 1100, 11),
    ),
}
# Fig. 6 is a different test for every aging temperature. No 650 °C test.
_HOT = {
    "DA": (650, 660, 420, 270),
    "HA": (380, 470, 355, 255),
    "HAw": (510, 465, 485, 335),
}
_SPAN = (10, 30, 30, 3)
_RES = ("±4 GPa", "±22 MPa", "±18 MPa", "±1.5 percentage points")
_TEMP = (600, 700, 750, 800)
_METHOD = (
    "horizontal EDM specimen, laboratory air, Instron E3000, 0.0167 mm/s crosshead"
)
_WHISKER = "approximate figure half-span, statistical meaning unspecified"


def _wall():
    for label in ("AF", "DA", "HA", "HAw"):
        for j, t in enumerate((None,) if label == "AF" else _TEMP):
            wrought = label == "HAw"
            steps = (
                (cycle("homogenize", 1150, 24, "water quench"),)
                if label in ("HA", "HAw")
                else ()
            )
            if t is not None:
                steps += (cycle("age", t, 16, "air"),)
            tag = label + (f" {t} °C" if t is not None else "")
            route = "wrought" if wrought else "WAAM"
            condition = {
                "AF": "as_fabricated",
                "DA": "direct_aged",
                "HA": "homogenized_aged",
                "HAw": "homogenized_aged",
            }[label]
            conflict = (
                " Yield at RT is withheld because the discussion on p. 5 gives 1029 MPa and the conclusion on p. 9 gives 1026 MPa."
                if (label, t) == ("DA", 700)
                else ""
            )
            c = _WALL.condition(
                "718-" + label.lower() + (f"-{t}" if t else ""),
                f"IN718 · {route} · {tag} · Song 2023",
                "IN718",
                route,
                condition,
                f"{tag}, 16 h, air cooled" if t else "as fabricated wall",
                orientation="horizontal",
                build_direction="" if wrought else "normal to tensile axis",
                steps=steps,
                form="wrought comparison"
                if wrought
                else "20 × 120 × 150 mm deposited wall",
                manufacturer="" if wrought else "VDM (wire)",
                surface="electrical discharge machined",
                parameters=()
                if wrought
                else (
                    ("machine", "Gefertec Arc603"),
                    ("source", "Fronius cold metal transfer"),
                    ("wire_diameter_mm", "1.2"),
                    ("strategy", "meander"),
                    ("substrate", "mild steel 250 × 250 × 34 mm"),
                    ("location", "at least 10 mm from wall top and substrate"),
                ),
                details="Methods pp. 8–9. ASTM E8 geometry as described, 15 × 3 × 2 mm gauge. Horizontal tests. "
                + (
                    "HAw is the paper's nonstandard wrought comparator."
                    if wrought
                    else "The reported energy density unit is unclear, so energy density is not a selection parameter."
                )
                + conflict,
                compatibility="Separate test group for each combination of material, thermal history and test temperature. A hot test at the aging temperature is a single point. The aging-temperature axis is not a sweep on a fixed material.",
            )
            items = []
            if label in _RT:
                for i, ((key, unit), v) in enumerate(
                    zip(_UNITS, _RT[label][j], strict=True)
                ):
                    if v is None:
                        continue
                    direct = label == "AF" or (
                        label == "DA"
                        and t == 700
                        and key in ("sigma_uts", "elongation")
                    )
                    origin = (
                        "p. 5, tensile results"
                        if label == "AF"
                        else "p. 5, Fig. 5" + (" and text" if direct else "")
                    )
                    items.append(
                        _WALL.data(
                            c,
                            key,
                            v,
                            unit,
                            f"{origin}, {tag}",
                            _METHOD,
                            basis="measured" if direct else "digitized",
                            statistic="reported" if direct else "marker center",
                            uncertainties=None if label == "AF" else (_SPAN[i],),
                            uncertainty_kind="" if label == "AF" else _WHISKER,
                            allowance=""
                            if direct
                            else "Approximate plot reading, " + _RES[i],
                            yield_definition="0.2% offset" if key == "sigma_y" else "",
                            notes="Room temperature only. Whiskers, where available, are read from Fig. 5."
                            + conflict,
                        )
                    )
            if label in _HOT:
                items.append(
                    _WALL.data(
                        c,
                        "sigma_uts",
                        _HOT[label][j],
                        "MPa",
                        f"p. 6, Fig. 6, {tag}",
                        _METHOD + ", induction furnace",
                        ts=(t,),
                        tu="degC",
                        basis="digitized",
                        uncertainties=(30,),
                        uncertainty_kind=_WHISKER,
                        allowance="Approximate plot reading, ±15 MPa",
                        statistic="center between vertical whisker caps",
                        notes="Test at the preceding aging temperature. Neighboring aging schedules are different conditions.",
                    )
                )
            yield c, tuple(items)


def entries():
    yield from _rates()
    yield from _wall()
