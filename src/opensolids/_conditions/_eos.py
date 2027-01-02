"""EOS AlSi10Mg, January 2022. Separate machine, layer, orientation and treatment."""

from dataclasses import replace

from ._copies import COPIES
from ._identity import cycle
from ._publication import Publication

SHEET = Publication(
    "eos-alsi10mg",
    "EOS GmbH, EOS Aluminium AlSi10Mg material data sheet, January 2022. Process and typical property tables.",
    "https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf",
    COPIES["eos-alsi10mg"],
    "Selected numerical facts, regrouped by process. No license to redistribute the EOS original is asserted.",
    "https://www.eos.info/",
)

# Table page, machine, layer in µm, platform in °C, exact parameter revision.
# Each pair is vertical then horizontal, first as manufactured, then T6.
# Values are Rp0.2 and Rm in MPa, A in %, sample count where reported.
_GROUPS = (
    (
        7,
        "M 290",
        30,
        35,
        "AlSi10Mg_FlexM291 2.01",
        (
            (230, 460, 6.3, 261),
            (270, 450, 10.2, 108),
            (250, 310, 11, 42),
            (260, 320, 11, 36),
        ),
    ),
    (
        13,
        "M 290",
        60,
        100,
        "AlSi10Mg_060_CoreM291 1.00",
        (
            (240, 440, 4, None),
            (250, 440, 7, None),
            (250, 320, 8, None),
            (260, 320, 9, None),
        ),
    ),
    (
        18,
        "M 300-4",
        60,
        165,
        "AlSi10Mg_060_M304 1.00",
        (
            (213, 398, 4, 160),
            (228, 377, 7, 160),
            (250, 320, 11, 63),
            (258, 331, 11, 64),
        ),
    ),
    (
        22,
        "M 400",
        90,
        165,
        "AlSi10Mg_090_FlexM400 1.01",
        (
            (240, 380, 2, None),
            (260, 400, 3, None),
            (230, 300, 5, None),
            (230, 300, 5, None),
        ),
    ),
    (
        26,
        "M 400-4",
        40,
        35,
        "AlSi10MgAr_040_CoreM404 1.00",
        (
            (230, 450, 5, None),
            (250, 440, 8, None),
            (230, 300, 10, None),
            (250, 300, 10, None),
        ),
    ),
    (
        31,
        "M 400-4",
        80,
        165,
        "AlSi10Mg_080_HiProM404 1.00",
        (
            (220, 360, 2, None),
            (250, 380, 2, None),
            (210, 300, 6, None),
            (220, 310, 8, None),
        ),
    ),
    (
        35,
        "M 400-4",
        30,
        165,
        "AlSi10Mg_030_FlexM404 1.00",
        ((230, 430, 3, None), (250, 400, 5, None)),
    ),
)
_T6 = (
    cycle("solution anneal", 530, 0.5, "water quench", "quench delay at most 30 s"),
    cycle("age", 165, 6, "air"),
)
_K = {"as_manufactured": (100, 110), "T6": (165, 155), "stress_relieved": (160, 165)}


def _base(group, condition, axis):
    page, machine, layer, plate, revision, _ = group
    t6 = condition == "T6"
    sr = condition == "stress_relieved"
    state = condition.replace("_", " ")
    param = machine.lower().replace(" ", "") + "-" + str(layer)
    suffix = param + "-" + ("sr" if sr else "t6" if t6 else "amf") + "-" + axis[0]
    spec = f"EOS {machine} · {layer} µm · {state} · {axis}"
    return SHEET.condition(
        suffix,
        f"AlSi10Mg · {spec}",
        "AlSi10Mg",
        "LPBF",
        condition,
        spec,
        kind="typical",
        manufacturer="EOS",
        form="printed part",
        orientation=axis,
        temper="T6" if t6 else "",
        steps=_T6 if t6 else (),
        parameters=(
            ("machine", "EOS " + machine),
            ("layer_um", str(layer)),
            ("platform_degC", str(plate)),
            ("EOS_MaterialSet", revision),
            ("gas", "nitrogen" if page in {22, 31, 35} else "argon"),
        ),
        details=f"Process sheet p. {page - 2}. Platform and build duration can affect aging."
        + (
            " The p. 7 stress-relief cycle of 90 minutes at 270 °C is a supplier recommendation. Its use for the p. 8 thermal specimens is unconfirmed."
            if sr
            else ""
        ),
        compatibility="One machine, parameter set, layer, orientation and supplier state. Conductivity and tensile tests on different specimens. No assigned numerical test temperature or property transfer between systems.",
    )


def _points(c, page, values, direction):
    items = []
    if values is not None:
        for (key, unit), v in zip(
            (("sigma_y", "MPa"), ("sigma_uts", "MPa"), ("elongation", "%")),
            values[:3],
            strict=True,
        ):
            items.append(
                SHEET.data(
                    c,
                    key,
                    v,
                    unit,
                    f"p. {page}, {c.state}",
                    "ISO 6892-1 B10, machined (turned) tensile specimens",
                    basis="manufacturer_typical",
                    n=values[3],
                    statistic="supplier mean"
                    if page == 18
                    else "supplier typical value",
                    yield_definition="0.2% proof strength" if key == "sigma_y" else "",
                    unlocated="test temperature unspecified",
                    notes="Sample count belongs to this orientation, heat treatment and system only. No tolerance bound.",
                )
            )
    if page == 7:
        items.append(
            SHEET.data(
                c,
                "k",
                _K[c.treatment][direction],
                "W/(m*K)",
                f"p. 8, thermal conductivity, {c.orientation}, {c.treatment}",
                "ISO 22007-2:2015",
                basis="manufacturer_typical",
                statistic="supplier typical value",
                unlocated="test temperature unspecified",
                notes="Temperature and uncertainty unspecified. No extrapolation to other EOS processes.",
            )
        )
        if direction == 1:
            value = {"as_manufactured": 25, "T6": 44, "stress_relieved": 44}[
                c.treatment
            ]
            items.append(
                SHEET.data(
                    c,
                    "electrical_conductivity",
                    value * 0.58,
                    "MS/m",
                    f"p. 8, electrical conductivity, horizontal, {c.treatment}",
                    "ASTM E1004",
                    original_unit="% IACS",
                    original_values=(value,),
                    basis="manufacturer_typical",
                    statistic="supplier typical value",
                    unlocated="test temperature unspecified",
                    notes="100% IACS corresponds to 58 MS/m. The reference does not establish the actual test temperature.",
                )
            )
    return tuple(items)


def expansion(original):
    # ASTM E228 intervals on p. 8 have neither a treatment nor an axis label.
    template = _base(_GROUPS[0], "unspecified", "unassigned")
    return replace(
        original,
        route="LPBF",
        kind="typical",
        form=template.form,
        name="AlSi10Mg · EOS M 290 · 30 µm · expansion, treatment unspecified",
        parameters=template.parameters,
        compatibility="p. 8 ASTM E228 mean CTE over three intervals from 25 °C. State and direction unspecified. No transfer to the adjacent directional data.",
    )


def vertical(original):
    # Preserve the pre-existing stable owner and alias for the 100 W/(m K) entry.
    c = replace(
        _base(_GROUPS[0], "as_manufactured", "vertical"),
        id=original.id,
        aliases=original.aliases,
    )
    return c, _points(c, 7, _GROUPS[0][-1][0], 0)


def entries():
    for group in _GROUPS:
        for i, row in enumerate(group[-1]):
            if group[0] == 7 and i == 0:
                continue
            axis = "horizontal" if i % 2 else "vertical"
            c = _base(group, "T6" if i >= 2 else "as_manufactured", axis)
            yield c, _points(c, group[0], row, i % 2)
    for direction, axis in enumerate(("vertical", "horizontal")):
        c = _base(_GROUPS[0], "stress_relieved", axis)
        yield c, _points(c, 7, None, direction)
    # Unlike the directional conductivity cells, the SR tensile note names a
    # cycle but neither an axis nor a definition of yield.
    c = replace(
        _base(_GROUPS[0], "stress_relieved", "unassigned"),
        orientation="",
        details="EOS recommended stress relief before platform removal. Supplier states typical properties after this treatment. Test axis and sample counts unspecified.",
        steps=(cycle("stress relief", 270, 1.5),),
        compatibility="Single unorientated strength note on p. 7. No transfer to the conductivity table on p. 8.",
    )
    yield (
        c,
        tuple(
            SHEET.data(
                c,
                key,
                value,
                unit,
                "p. 7, typical properties after SR",
                "manufacturer note, method unspecified",
                basis="manufacturer_typical",
                statistic="supplier typical value",
                unlocated="test temperature unspecified",
                yield_definition="yield strength, offset unspecified"
                if key == "sigma_y"
                else "",
            )
            for key, value, unit in (
                ("sigma_y", 200, "MPa"),
                ("sigma_uts", 310, "MPa"),
                ("elongation", 9, "%"),
            )
        ),
    )
