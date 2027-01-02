"""Additional data from individually checked grades, directions and specimens."""

from dataclasses import replace

from ..units import UREG
from ._identity import Transition
from ._publication import Publication


def _dao(c, p):
    if c.kind == "model":
        note = "§3 and Table 3, T6511 forward model. Poisson ratio is assigned with no numerical temperature."
        c = replace(c, details=note, assumptions=(note,))
        point = p.data(
            c,
            "nu",
            0.33,
            "1",
            "pp. 3908–3909, Table 3",
            "assumption",
            basis="model",
            unlocated="test temperature unspecified",
        )
        return c, (replace(point, origin="model"),)
    c = replace(
        c,
        name="Al6061 · extruded T6511 bar · longitudinal compression · Dao",
        route="extruded",
        form="25.4 mm diameter round bar",
        orientation="longitudinal",
        work_history="extruded",
        parameters=(
            ("compression_cylinder_diameter_mm", "5"),
            ("compression_cylinder_height_mm", "7.5"),
            ("compression_crosshead_mm_min", "0.2"),
        ),
        details="§2.4. Two cylinders from the 6061-T6511 bar loaded parallel to the extrusion direction with intermittent unloading. Table 3 also reports hardness on a separate disc from the same bar.",
        compatibility="One bar. Compression results use the loading direction. Vickers hardness uses a polished disc. No assignment of an exact test temperature or static tensile constants.",
    )
    table = "p. 3909, Table 3, Al 6061-T6511"
    unlocated = "test temperature unspecified"
    return c, (
        p.data(
            c,
            "E_compression",
            66.8,
            "GPa",
            "p. 3904 §2.4 and " + table,
            "uniaxial compression, intermittent unloading, LVDT",
            n=2,
            unlocated=unlocated,
        ),
        p.data(
            c,
            "compressive_yield",
            284,
            "MPa",
            table + ", footnote b",
            "uniaxial compression, estimate",
            basis="estimated",
            unlocated=unlocated,
            yield_definition="0% offset estimate",
            notes="Estimate at zero offset. Positive magnitude.",
        ),
        p.data(
            c,
            "vickers_hardness",
            104.7,
            "kgf/mm^2",
            table + ", footnote c",
            "Vickers, 0.1 kgf",
            original_unit="HV",
            original_values=(104.7,),
            unlocated=unlocated,
            statistic="arithmetic mean",
            n=10,
            notes="Separate polished disc, same bar. No compression axis assigned to indentations.",
        ),
    )


def _rosito(c, p, data):
    cube = c.form == "cube"
    note = "90 W and 90 J/mm³ as labelled. Table 1 and conclusions give 635 mm/s. Eq. 1 with the stated layer and hatch gives about 667 mm/s. Actual speed unresolved. Incomplete reaction of additions."
    c = replace(
        c,
        manufacturer="Elementum 3D (feedstock)",
        form=c.form if cube else "ASTM E8/E8M-22 dog bone",
        parameters=(
            ("machine", "Concept Laser Mlab Cusing R"),
            ("power_W", "90"),
            ("layer_um", "15"),
            ("hatch_um", "100"),
            ("spot_um", "50"),
            ("reported_energy_density_J_mm3", "90"),
            ("reported_speed_mm_s", "635"),
        )
        + (() if cube else (("strain_rate_s-1", "0.008"), ("strain_gauge_mm", "10"))),
        details=note,
        compatibility="One optimization build group."
        if cube
        else "Six bars in the third job. Density cubes are a different build. Yield offset and meaning of ± unspecified.",
    )
    if cube:
        return c, tuple(data)
    method = "§2.3 uniaxial tension at 0.008 s⁻¹, BS EN ISO 6892-1:2019"
    return c, tuple(
        p.data(
            c,
            key,
            value,
            unit,
            "p. 13, Table 3, first A6061 RAM2 column",
            method,
            n=6,
            uncertainties=(unc,),
            uncertainty_kind="reported ±, interpretation unspecified",
            yield_definition="yield stress, offset unspecified"
            if key == "sigma_y"
            else "",
            unlocated="test temperature unspecified",
            notes=note,
        )
        for key, value, unc, unit in (
            ("E", 73, 6, "GPa"),
            ("sigma_y", 230, 6, "MPa"),
            ("sigma_uts", 256, 11, "MPa"),
            ("elongation", 4, 1.6, "%"),
        )
    )


def _assda(c, p, data):
    locator = f"p. 1, {c.state}, annealed condition"
    for key, value, unit, temp in (
        ("k", 15, "W/(m*K)", 100),
        ("E_unspecified", 200, "GPa", 20),
        ("electrical_resistivity", 750, "nanoohm*m", 20),
        ("rho", 8000, "kg/m^3", None),
    ):
        data.append(
            p.data(
                c,
                key,
                value,
                unit,
                locator,
                "industry reference, test method unspecified",
                ts=() if temp is None else (temp,),
                tu="degC",
                basis="typical",
                statistic="approximate grade value",
                unlocated="test temperature unspecified",
                notes="Approximate annealed grade information only. Elastic test method unspecified. The heat capacity interval is omitted.",
            )
        )
    return c, tuple(data)


def _cda(c, p, data):
    code = p.code.removeprefix("cda-").upper()
    low = 1981 if code == "C10100" else 1949

    def kelvin(tf):
        return float(UREG.Quantity(tf, "degF").to("K").magnitude)

    transition = Transition(
        "solidus to liquidus",
        kelvin(low),
        kelvin(1981),
        p.code,
        "Physical properties, melting point",
        f"Solidus {low} °F, liquidus 1981 °F. Grade-level table with no stated temper.",
    )
    c = replace(c, transitions=(transition,))
    data.append(
        p.data(
            c,
            "G_unspecified",
            6400,
            "ksi",
            f"{code}, physical properties, modulus of rigidity",
            "test method unspecified",
            basis="typical",
            unlocated="test temperature unspecified",
        )
    )
    return c, tuple(data)


def shear(c, d):
    src = d.source.identifier
    p = Publication(
        src,
        "INCO 2980, Nickel Institute reprint, p. 17, Table 5, Type 316, after Fredericks and Garofalo",
        d.source.url,
        d.source_sha256,
        d.rights,
        d.rights_url or d.source.url,
        d.doi,
        d.source_hash_basis,
    )
    note = "The test method and heat are unspecified. Use the original million psi and °F columns. The alternate metric heading is inconsistent. The Celsius scale is rounded."
    group = p.condition(
        "shear",
        "SS316 · compiled shear modulus · INCO 2980",
        c.alloy,
        c.route,
        c.treatment,
        "Type 316, conventional grade compilation, modulus of rigidity",
        kind="typical",
        details=note,
        compatibility="One Type 316 shear series. No paired tensile modulus or Poisson ratio is established.",
    )
    g = p.data(
        group,
        "G_unspecified",
        (
            11.3,
            11.0,
            10.6,
            10.3,
            10.0,
            9.7,
            9.4,
            9.1,
            8.8,
            8.5,
            8.3,
            8.1,
            7.9,
            7.7,
            7.5,
        ),
        "Mpsi",
        "p. 17, Table 5, modulus of rigidity, Type 316",
        "unspecified",
        basis="typical",
        notes=note,
        ts=(75, *range(200, 1501, 100)),
        tu="degF",
        linear=True,
    )
    return group, (g,)


def _supra(c, p):
    # Both grades have their own rows, even for numerically identical cells.
    locator = f"p. 8, Table 7, {c.state}"
    note = "Supplier grade row only. No manufacturing history, test method or specimen pairing asserted."
    c = replace(c, compatibility=note)
    points = []
    for key, value, unit in (
        ("k", 15, "W/(m*K)"),
        ("cp", 500, "J/(kg*K)"),
        ("rho", 8.0, "kg/dm^3"),
        ("E_unspecified", 200, "GPa"),
        ("electrical_resistivity", 0.75, "ohm*mm^2/m"),
        ("alpha_mean", 16, "ppm/K"),
    ):
        t = () if key == "rho" else ((100,) if key == "alpha_mean" else (20,))
        points.append(
            p.data(
                c,
                key,
                value,
                unit,
                locator,
                "test method unspecified",
                ts=t,
                tu="degC",
                basis="manufacturer_typical",
                unlocated="test temperature unspecified",
                reference_K=293.15 if key == "alpha_mean" else None,
                notes=note
                + (
                    " Mean expansion over 20–100 °C only."
                    if key == "alpha_mean"
                    else ""
                ),
            )
        )
    return c, tuple(points)


def complete(c, data):
    old = data[0]
    src = old.source.identifier
    if src not in {
        "outokumpu-ss316",
        "outokumpu-ss316l",
        "dao-t6511",
        "rosito-ram2",
        "assda-ss316",
        "assda-ss316l",
        "cda-c10100",
        "cda-c11000",
        "aurubis-c18150",
    }:
        return c, tuple(data)
    doi = "10.1016/S1359-6454(01)00295-6" if src == "dao-t6511" else old.doi
    p = Publication(
        src,
        old.citation,
        old.source.url,
        old.source_sha256,
        old.rights,
        old.rights_url or old.source.url,
        doi,
        old.source_hash_basis,
    )
    if src.startswith("outokumpu-"):
        return _supra(c, p)
    if src == "dao-t6511":
        return _dao(c, p)
    if src == "rosito-ram2":
        return _rosito(c, p, data)
    if src.startswith("assda-"):
        return _assda(c, p, data)
    if src == "aurubis-c18150":
        c = replace(
            c,
            form="rolled product",
            composition="Cu remainder, 0.5–1.5% Cr, 0.02–0.20% Zr",
        )
        if c.treatment != "soft":
            c = replace(
                c,
                transitions=(
                    Transition(
                        "reported melting point",
                        1354.15,
                        1354.15,
                        src,
                        "p. 1, physical properties",
                        "1081 °C, no separate solidus and liquidus.",
                    ),
                ),
            )
        return c, tuple(data)
    if c.kind == "calculated":
        return c, tuple(data)
    return _cda(c, p, data)
