"""Low-temperature profile inputs. Keep like-alloy transfers out of exact queries."""

from __future__ import annotations

import math
from types import MappingProxyType

from .. import observations
from ..validation import DataIntegrityError
from ._series import Series, Source, _pack, observed, table


def _sheet(code, state, grid, values):
    return table(
        Source(
            f"vonka-{code.lower()}",
            "CuCrZr",
            "wrought",
            f"CuCrZr-{code}, {state}",
            "https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29",
            f"J. Voňka, Brno University of Technology (2011), pp. 21–28, Fig. 3.4, CuCrZr-{code}",
            "OpenSolids estimate from measured markers on log axes. The RRR predictions are excluded. "
            "0.8 mm cold-rolled sheet, 0.71% Cr, 0.23% Zr. No UNS grade assigned. "
            "Rounded resampling grid, not the original test coordinates. Experimental uncertainty unresolved.",
            "resampled_conductivity_chart",
        ),
        "k",
        "W/(m*K)",
        grid,
        values,
        origin="chart_estimate",
    )


# Independent log-log sampling of the three measured traces. The optional
# raw-source check recomputes each estimate from the original marker geometry.
_GRID = (
    6,
    7,
    8,
    10,
    12,
    15,
    18,
    20,
    24,
    27,
    30,
    35,
    40,
    45,
    50,
    55,
    60,
    70,
    77,
    85,
    90,
    100,
    115,
    130,
    150,
    175,
    200,
    225,
    250,
    275,
)
_ANNEAL = "solution annealed at 980 °C for 1.5 h, water quenched"
SHEET = MappingProxyType(
    {
        "x": _sheet(
            "X",
            "as received from supplier",
            (5, *_GRID, 293.15),
            (
                27.6,
                33.7,
                38.7,
                44,
                54.8,
                64.2,
                80.2,
                94.3,
                104,
                125,
                138,
                148,
                165,
                182,
                198,
                212,
                223,
                230,
                241,
                246,
                251,
                254,
                258,
                265,
                272,
                278,
                289,
                295,
                303,
                309,
                315,
                318,
            ),
        ),
        "h": _sheet(
            "H",
            _ANNEAL + ", then hardened at 480 °C for 5 h and slowly air cooled",
            (*_GRID, 285),
            (
                36.6,
                42.9,
                49.3,
                61.9,
                73.7,
                92.5,
                112,
                123,
                144,
                161,
                177,
                204,
                223,
                235,
                246,
                253,
                257,
                264,
                268,
                271,
                272,
                275,
                280,
                286,
                292,
                301,
                309,
                316,
                321,
                325,
                326,
            ),
        ),
        "a": _sheet(
            "A",
            _ANNEAL,
            (*_GRID, 293.15),
            (
                5.28,
                6.67,
                8.09,
                11.1,
                14.7,
                19.1,
                23.7,
                26.8,
                32.8,
                36.9,
                40.3,
                45.6,
                50.1,
                53.5,
                55.7,
                58.6,
                62.1,
                67.9,
                70.3,
                72.9,
                75.6,
                80.9,
                87.6,
                94,
                103,
                114,
                122,
                129,
                137,
                146,
                151,
            ),
        ),
    }
)


def _strength(cid, temperatures, counts, label, note):
    """Point means of independent tests in one condition. Never interpolate strength."""
    db = _pack(observations.low_temperature)
    for key, expected in zip(("sigma_y", "sigma_uts"), counts, strict=True):
        groups = []
        for t, n in zip(temperatures, expected, strict=True):
            group = db.find(condition_id=cid, property=key, temperature=t)
            if (
                len(group) != n
                or any(r.held or r.value_SI is None for r in group)
                or (
                    n > 1
                    and (
                        any(not r.specimen_id for r in group)
                        or len({r.specimen_id for r in group}) != n
                    )
                )
            ):
                raise DataIntegrityError(f"Invalid tensile group {cid} at {t} K")
            groups.append(group)
        first = groups[0][0]
        if any(
            r.condition != first.condition
            or r.source != first.source
            or r.basis != first.basis
            or r.revision != first.revision
            or r.method != "uniaxial_tensile"
            or r.unit != first.unit
            or r.T_K != t
            for t, group in zip(temperatures, groups, strict=True)
            for r in group
        ):
            raise DataIntegrityError(f"Mixed strength records in {cid}")
        yield Series(
            Source(
                first.source_id,
                first.condition.material,
                first.condition.route,
                label,
                first.source.url,
                first.source.title,
                note,
                first.method,
            ),
            key,
            first.unit,
            temperatures,
            tuple(math.fsum(r.value for r in group) / len(group) for group in groups),
            "observation_mean" if max(expected) > 1 else "observation",
            row_ids=tuple(tuple(r.row_id for r in group) for group in groups),
            revision=first.revision,
            input_basis=(first.basis,) * len(groups),
        )


def copper_conductivity():
    # Select the broader as-received sheet on overlaps. Do not join
    # points across a treatment change. Each trace can be pinned by source.
    return (
        *SHEET.values(),
        observed(
            observations.low_temperature,
            ("lt-cucrzr-cr20",),
            "k",
            (
                4.47,
                4.66,
                4.85,
                5.15,
                5.37,
                5.82,
                6.19,
                6.44,
                6.71,
                6.99,
                7.27,
                7.58,
                8.22,
                8.55,
                8.91,
                9.47,
                9.86,
                10.5,
                10.9,
                11.6,
                12.3,
                13.4,
                14.2,
                15.4,
                16.7,
                17.7,
                18.9,
                20,
                21.3,
                23.1,
                24.5,
                26.6,
                28.3,
                30.1,
                32.6,
                35.4,
                38.3,
                42.4,
                45.1,
                50.9,
                55.2,
            ),
            "Cu-0.3Cr-0.1Zr plate, aged then cold rolled 20%",
            "Umezawa, Fig. 7. Steady-state heat flow. Both temperature and conductivity are approximate "
            "chart readings. Use only the stated measurement interval.",
        ),
    )


def copper_mechanical():
    cid = "lt-cucrzr-21017"
    label = (
        "CuCrZr_21017, forged, extruded, deformed and formed into rectangular conductor"
    )
    note = "Han et al., Table 1. Batch results at 77 K and approximately 295 K. No yield offset assigned."
    return (
        observed(observations.low_temperature, (cid,), "E", (77.0, 295.0), label, note),
        *_strength(cid, (77.0, 295.0), ((1, 1), (1, 1)), label, note),
        *_strength(
            "lt-cucrzr-cr20",
            (4.0, 77.0, 293.0),
            ((1, 1, 1), (1, 1, 1)),
            "Cu-0.3Cr-0.1Zr plate, aged then cold rolled 20%, along rolling direction",
            "Umezawa, Fig. 4a. Yield at 0.2% offset. Approximate readings within ±10 MPa on the chart. "
            "Other reductions are separate observations.",
        ),
    )


def wrought_strength():
    return _strength(
        "lt-in718-forged-transverse",
        (4.0, 76.0, 295.0),
        ((2, 2, 2), (2, 2, 3)),
        "Solution treated and double aged forging, transverse",
        "Tobler, Table 1. Means of individual tests in GPa. Yield at 0.2% offset. "
        "One missing yield at 295 K. The 76 K mean in ksi conflicts with the GPa cells and is excluded.",
    )


def hot_forging_strength():
    return _strength(
        "lt-in718-hot-forged",
        (4.0, 77.0, 293.0),
        ((1, 1, 1), (1, 1, 1)),
        "Hot forged, solution treated at 1233 K and double aged at 993 and 898 K",
        "Ono et al., Table 2. Yield at 0.2% offset. The orientation, count and statistic are unspecified. "
        "Tensile results only. No pooling with the transverse forging.",
    )


def forging_20k_strength():
    return _strength(
        "lt-in718-ams5663-20k",
        (20.0,),
        ((1,), (1,)),
        "AMS 5663 forging, solution treated at 1233 K",
        "Ono et al. (2006), Table 1. Reported 20 K means. Yield at 0.2% offset. "
        "Orientation, aging schedule and sample count unspecified. The other three "
        "temperatures repeat Ono et al. (2004) stresses and are excluded here.",
    )


def deposited_strength():
    return _strength(
        "lt-in718-lp-ded",
        (78.15, 298.15),
        ((1, 1), (1, 1)),
        "Heat-treated laser powder directed energy deposition, orientation unresolved",
        "Ahmad et al., Fig. 5b. Chart readings at −195 °C and 25 °C. Allow ±15 MPa "
        "for reading the graph, separate from experimental scatter. No yield offset assigned.",
    )


def nickel_thermal():
    return observed(
        observations.low_temperature,
        ("lt-in718-age-hardened",),
        "k",
        (
            7,
            8,
            9,
            10,
            12,
            14,
            16,
            18,
            20,
            25,
            30,
            35,
            40,
            45,
            50,
            55,
            60,
            65,
            70,
            75,
            80,
            85,
            90,
            95,
            100,
            110,
            120,
            130,
            140,
            150,
            160,
            170,
            180,
            190,
            200,
            220,
            240,
            260,
            280,
        ),
        "Age hardened, Rockwell C39",
        "Hust et al., Table 8. Smoothed conductivity tabulation for one specimen. "
        "Linear interpolation here is independent of the NIST cryogenic equation.",
    )


def nickel_dynamic():
    return tuple(
        observed(
            observations.low_temperature,
            ("lt-in718-hot-rolled",),
            key,
            (
                4,
                10,
                20,
                30,
                40,
                50,
                60,
                70,
                77,
                90,
                100,
                110,
                120,
                130,
                150,
                175,
                200,
                225,
                250,
                275,
                290,
                295,
            ),
            "As-received hot-rolled rod, 10 MHz pulse-echo",
            f"Weston and Ledbetter, Fig. {figure}. Digitized fit on a common grid. "
            "Ultrasonic response only. Static tensile behavior is unresolved.",
        )
        for key, figure in (("E_dynamic", 3), ("nu_dynamic", 5))
    )


def printed_copper(code):
    """One LPBF treatment, with separate thermal blocks and tensile bars."""
    db = _pack(observations.low_temperature)
    cid = f"lt-cucrzr-lpbf-{code}"
    tensile, block = db.conditions[cid], db.conditions[cid + "-k"]
    if (
        tensile.state != block.state
        or tensile.route != block.route
        or block.route != "LPBF"
    ):
        raise DataIntegrityError(f"Unmatched LPBF conditions for {cid}")
    condition = f"CuCr1Zr, {block.state[0].lower()}{block.state[1:]}"
    if code in ("sa", "saa"):
        condition += ". Furnace cooled after solution annealing"
    grid = (8, 20, 40, 77, 90, 111, 200, 293) if code == "da" else (20, 40, 77, 90)
    return (
        observed(
            observations.low_temperature,
            (block.condition_id,),
            "k",
            grid,
            f"{condition}, 25 × 25 × 50 mm block",
            "Kim et al., Table 5. Reported comparison grid from the heat-flow test. "
            "Specimen count and heat-flow direction relative to build unresolved. "
            "CW106C powder specification, no C18150 certification. "
            "Mean porosity of 5.3% across six specimens, individual porosity unknown.",
        ),
        *_strength(
            cid,
            (77,),
            ((1,), (1,)),
            f"{condition}, pin-loaded tensile bars",
            "Kim et al., mechanical Table 4. Means of three tests. The ± error type, "
            "yield offset in copper and build orientation are unresolved.",
        ),
    )


def printed_steel_strength():
    return _strength(
        "lt-316l-lpbf-ab",
        (77,),
        ((1,), (1,)),
        "STS 316L as built, pin-loaded LPBF bars",
        "Kim et al., mechanical Table 4. Means of three tests, 0.2% offset yield. "
        "The ± error type and build orientation are unresolved. No transfer to Type 316.",
    )


def printed_nickel():
    """One solution-treated and aged SLM build, separate probes and orientations."""
    state = "SLM, 980 °C for 1 h, 720 °C for 8 h, cooled at 55 °C/h to 620 °C for 8 h"
    return (
        observed(
            observations.low_temperature,
            ("lt-in718-slm-x-transport",),
            "k",
            (
                3.38,
                4.36,
                5.11,
                6.18,
                8.2,
                10.3,
                15.2,
                20.1,
                25.1,
                30.1,
                40.1,
                50.3,
                60.4,
                77.5,
                90.7,
                121,
                141,
                161,
                181,
            ),
            f"{state}, x direction",
            "Weiss et al., Fig. 7b. Four-probe measurement. Only isolated filled x markers. "
            "Temperature and conductivity are approximate. Use the nearest bracketing marker below 4 K. "
            "The z symbols, merged tail and bulk reference line are excluded.",
        ),
        observed(
            observations.low_temperature,
            ("lt-in718-slm-heat",),
            "cp",
            (
                3.55,
                4.15,
                4.86,
                5.49,
                6.42,
                7.21,
                8.11,
                9.14,
                10.3,
                11.6,
                13.1,
                14.7,
                16.5,
                18.6,
                20.9,
                23.6,
                26.6,
                29.9,
                33.8,
                38.1,
                42.9,
                48.3,
                54.4,
                60.9,
                68.3,
                76.6,
                85.7,
                95.9,
                108,
                121,
                135,
                152,
                170,
                191,
                214,
                239,
                270,
            ),
            f"{state}, calorimetry cube",
            "Weiss et al., Fig. 10a. Heat-pulse measurements. Both coordinates are approximate. "
            "Section 4.4 and the legend identify a single series. No direction is assigned.",
        ),
        observed(
            observations.low_temperature,
            ("lt-in718-slm-x-strain",),
            "eps_th",
            (
                4,
                10,
                20,
                40,
                60,
                77,
                90,
                110,
                130,
                150,
                170,
                190,
                210,
                230,
                250,
                270,
                280,
                290,
                300,
            ),
            f"{state}, x direction by legend order",
            "Weiss et al., Fig. 9a. Digitized violet trace. Axial strain relative to 290 K. "
            "The z trace is partly obscured. No differentiation into an expansion coefficient.",
        ),
    )
