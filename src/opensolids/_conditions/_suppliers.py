"""Supplier reports from specific editions, checked against normalized table cells."""

from dataclasses import replace

from ._identity import cycle
from ._publication import Publication


def _sheet(code, citation, url, pin):
    return Publication(
        code,
        citation,
        url,
        pin,
        "Selected numerical facts, converted and reorganized. Original manufacturer terms apply. No permission to redistribute the document is asserted.",
        url,
        hash_basis=f"Normalized numerical cells from the supplier tables, tests/fixtures/{code}.csv (UTF-8, LF). PDF bytes not pinned.",
    )


_VELO = _sheet(
    "velo3d-42",
    "Velo3D, GRCop-42 Copper, DS-GRCop42.EN.2024-03-25, Praxair and Carpenter/KBM panels.",
    "https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf",
    "870e6c94a7300a4a1008e6bd454fdc59bf44c09e65e4c750f44018bf9fdb9d9c",
)
_RAM = _sheet(
    "e3d-ram2-t6",
    "Elementum 3D, A6061-RAM2, MKT-EXT-00466 Rev A, pp. 1–2.",
    "https://www.elementum3d.com/wp-content/uploads/2024/10/MKT-EXT-00466-A6061-RAM2-Web-Data-Sheet.pdf",
    "7af0489d958e33f08ac0a60805ad890a9f69b346f953f243970c3daf11050a03",
)
# Powder, RT tensile n and mean properties (Rm, Rp0.2, A), any separate
# mean minus three sigma values, conductivity sample count, top T and k.
_POWDERS = {
    "n30": (
        "Praxair TruForm CU42-N30",
        148,
        (389, 192, 33.3),
        (378, 187, 28.9),
        6,
        537.8,
        (323, 317, 303),
    ),
    "p55": (
        "Praxair TruForm CU42-P55",
        366,
        (391, 194, 33.4),
        (383, 185, 29.4),
        None,
        None,
        (),
    ),
    "carpenter": (
        "Carpenter CT-GRCop42-AAAA",
        43,
        (365, 176, 36.6),
        (),
        2,
        537.8,
        (347, 322, 306),
    ),
    "kbm": ("KBM GRCU42015063ROC", 22, (364, 181, 35.6), (), 3, 540, (351, 327, 321)),
}
_HIP = (
    "1750 ±25 °F, 15 ±0.5 ksi, 3 h (+15/−0 minutes) in inert gas. Cooling unspecified."
)


def _powder(tag, thermal):
    powder, n, means, lower, nk, top, values = _POWDERS[tag]
    purpose = "thermal" if thermal else "tensile"
    axis = "" if thermal else "vertical"
    panel = "Praxair" if tag in ("n30", "p55") else "Carpenter and KBM"
    version = "v1.2" if panel == "Praxair" else "v0-6"
    params = (
        ("machine", "Sapphire"),
        ("feedstock", powder),
        ("HIP_pressure_ksi", "15"),
        ("HIP_pressure_tolerance_ksi", "0.5"),
        ("HIP_temperature_tolerance_degF", "25"),
        ("HIP_time_tolerance_min", "+15/-0"),
    )
    if not thermal:
        params += (
            ("power_W", "1000"),
            ("layer_um", "50"),
            ("theoretical_build_rate_cm3_h", "32" if panel == "Praxair" else "29"),
        )
        if lower:
            params += tuple(
                ("reported_mean_minus_3sigma_" + key, str(v))
                for key, v in zip(
                    ("UTS_MPa", "Rp02_MPa", "elongation_percent"), lower, strict=True
                )
            )
    c = _VELO.condition(
        f"{tag}-{purpose}",
        f"GRCop-42 · {powder} · HIP · {purpose}",
        "GRCop-42",
        "LPBF",
        "hip",
        f"After HIP, {powder}, {purpose} samples",
        variant=tag,
        kind="typical",
        form="test specimen" if thermal else "round bar",
        orientation=axis,
        manufacturer="Velo3D",
        steps=(cycle("HIP", (1750 - 32) / 1.8, 3, details=_HIP),),
        parameters=params,
        surface="" if thermal else "machined",
        details=f"{panel} panel {version}, notes 2–4. " + _HIP,
        compatibility="Separate powder-specific test groups. Thermal direction and matching with any particular tensile lot are unconfirmed. Do not infer density or a tolerance limit.",
    )
    if thermal:
        return c, (
            _VELO.data(
                c,
                "k",
                values,
                "W/(m*K)",
                f"{panel} panel {version}, conductivity after HIP, {powder}",
                "test method unspecified",
                ts=(25, 260, top),
                tu="degC",
                statistic="supplier mean",
                n=nk,
                basis="manufacturer_typical",
                notes="Sample size applies to the powder row. No reported dispersion, direction or interpolation law.",
            ),
        )
    data = []
    for i, (key, unit) in enumerate(
        (("sigma_uts", "MPa"), ("sigma_y", "MPa"), ("elongation", "%"))
    ):
        note = (
            f"Mean minus 3σ reported separately as {lower[i]} {unit}. No design basis inferred."
            if lower
            else "No dispersion or statistical bound reported."
        )
        data.append(
            _VELO.data(
                c,
                key,
                means[i],
                unit,
                f"{panel} panel {version}, RT after HIP, {powder}",
                "ASTM E8 round specimen #3, machined, printed vertical",
                statistic="supplier mean",
                n=n,
                basis="manufacturer_typical",
                notes=note,
                yield_definition="0.2% offset" if key == "sigma_y" else "",
            )
        )
    return c, tuple(data)


def _elementum(c):
    c = replace(
        c,
        kind="typical",
        parameters=(("machine", "EOS M290"),),
        composition="A6061 base, Al-1.0Mg-0.6Si-0.28Cu-0.2Cr and 2% proprietary RAM additives",
        compatibility="One supplier and nominal T6 product. Direction, lot and cycle unconfirmed. The 23 °C fatigue test annotation is local to the graph. Theoretical maximum density is not a bulk specimen result.",
    )
    if c.id.endswith("-expansion"):
        return c, (
            _RAM.data(
                c,
                "alpha_model",
                22.4,
                "ppm/K",
                "p. 1, CTE and p. 2 note 5",
                "ASTM E228",
                unlocated="interval unspecified",
                basis="manufacturer_typical",
                notes="Unknown reference and interval. No tangent or integration permitted.",
            ),
        )
    data = []
    for key, value, u, unit, method, ref in (
        ("sigma_uts", 331, 21, "MPa", "ASTM E8", 2),
        ("sigma_y", 297, 12, "MPa", "ASTM E8", 2),
        ("elongation", 12, 1.5, "%", "ASTM E8", 2),
        ("rockwell_b", 60, 2, "1", "ASTM E18", 3),
        ("E_dynamic", 76, 0.70, "GPa", "ASTM E494-15 ultrasound", 4),
        ("k", 162, None, "W/(m*K)", "ISO/DIS 22007-2.2 transient plane source", 6),
    ):
        note = "Reported metric values. No sample count or numerical test temperature."
        if key == "sigma_y":
            note += " The alternate ±2.0 ksi is about ±13.8 MPa. The supplier prints ±12 MPa. Keep the metric statement with this discrepancy."
        data.append(
            _RAM.data(
                c,
                key,
                value,
                unit,
                f"p. 1, properties and p. 2 note {ref}",
                method,
                uncertainties=None if u is None else (u,),
                uncertainty_kind=""
                if u is None
                else "reported ±, interpretation unspecified",
                original_unit="HRB" if key == "rockwell_b" else "",
                original_values=(value,) if key == "rockwell_b" else (),
                statistic="supplier typical value",
                basis="manufacturer_typical",
                yield_definition="0.2% offset" if key == "sigma_y" else "",
                notes=note,
                unlocated="test temperature unspecified",
            )
        )
    return c, tuple(data)


def legacy(c):
    if c.sources == (_RAM.code,):
        return _elementum(c)
    if c.sources != (_VELO.code,):
        raise ValueError("Unexpected supplier")
    c = replace(
        c,
        parameters=(("machine", "Sapphire"),),
        details="8.79 g/cm³ on both supplier panels. The 99+ percent relative density statement is not a measured fraction or acceptance bound.",
    )
    return c, (
        _VELO.data(
            c,
            "rho",
            8.79,
            "g/cm^3",
            "GRCop-42, density row on both powder panels",
            "test method unspecified",
            basis="manufacturer_typical",
            unlocated="test temperature unspecified",
            notes="Grade-level Sapphire density. No established HIP condition.",
        ),
    )


def entries():
    for tag, values in _POWDERS.items():
        yield _powder(tag, False)
        if values[-1]:
            yield _powder(tag, True)
    for face, rows in (
        (
            "up",
            (
                (0, 2.2, 0.6),
                (40, 6.8, 0.8),
                (45, 6.4, 0.7),
                (50, 6.1, 0.4),
                (90, 5.9, 0.6),
            ),
        ),
        ("down", ((40, 8.5, 0.9), (45, 7.6, 1.0), (50, 6.8, 0.7))),
    ):
        for angle, mean, u in rows:
            c = _RAM.condition(
                f"{face}-{angle}",
                f"A6061-RAM2 · {face}skin {angle}° · T6",
                "A6061-RAM2",
                "LPBF",
                "T6",
                f"{face}skin surface at {angle}°",
                kind="typical",
                temper="T6",
                manufacturer="Elementum 3D",
                surface="as-built " + face + "skin",
                form="surface coupon",
                parameters=(
                    ("machine", "EOS M290"),
                    ("layer_um", "40"),
                    ("surface_angle_deg", str(angle)),
                ),
                details="The source assigns T6 to its samples. The as-built label describes the surface finish. Processing sequence relative to profilometry is unspecified.",
                compatibility="Supplier surface group only. The angle is a surface inclination, not a tensile direction or contact pair. No roughness transferred to thermal or mechanical tests.",
            )
            yield (
                c,
                (
                    _RAM.data(
                        c,
                        "roughness_Ra",
                        mean,
                        "micrometer",
                        f"p. 1, surface roughness, {face}skin {angle}°, p. 2 note 7",
                        "stylus profilometry",
                        basis="manufacturer_typical",
                        statistic="reported Ra",
                        uncertainties=(u,),
                        uncertainty_kind="reported ±, interpretation unspecified",
                        unlocated="test temperature unspecified",
                    ),
                ),
            )
