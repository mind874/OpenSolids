"""Additional published simulation inputs. Never attach these to test coupons."""

from dataclasses import replace

from ._identity import Transition
from ._publication import Publication

# Title, grid and strength inputs read from each paper independently. Only
# model thresholds with populated strength cells are retained, as points.
_YIELD = {
    "ferraiuolo-c18150": (
        "p. 8, Table 4",
        "K",
        (300, 500, 700, 900),
        (433.9, 383.3, 313, 156.3),
    ),
    "wu-alsi10mg": (
        "p. 9, Table 3",
        "degC",
        (20, 100, 200, 300, 400),
        (195, 150, 105, 70, 30),
    ),
    "hu-6061-t6": (
        "p. 3, Table 2",
        "degC",
        (20, 100, 200, 300, 400, 500),
        (250, 225, 190, 133, 20.8, 8.6),
    ),
    "rong-6061": (
        "p. 3, Table 2",
        "degC",
        (20, 93.3, 204.4, 260, 371, 482.2),
        (274.4, 264.6, 218.6, 159.7, 36.84, 10.49),
    ),
    "failla-718": (
        "p. 14, Table A2",
        "degC",
        (21, 93, 427, 538, 649, 760),
        (1172, 1172, 1089, 1068, 1034, 827),
    ),
    "nain-316l": (
        "p. 5, Table 1",
        "degC",
        (20, 100, 200, 300, 400, 500, 600, 700, 800),
        (275, 238, 198, 172, 157, 151, 145, 136, 127),
    ),
}


def complete(c, data):
    """Fill only within the single, named parameterization."""
    old = data[0]
    src = old.source.identifier
    if src not in _YIELD and src != "malmelov-625":
        return c, tuple(data)
    if c.kind != "model" or not old.source_sha256 or not old.doi:
        raise ValueError("Expected a traceable model from a single paper")
    p = Publication(
        src,
        old.citation,
        old.source.url,
        old.source_sha256,
        old.rights,
        old.rights_url,
        old.doi,
    )

    def add(
        key, values, unit, where, note, ts=(), tu="degC", *, linear=False, unlocated=""
    ):
        d = p.data(
            c,
            key,
            values,
            unit,
            where,
            "finite element input",
            ts=ts,
            tu=tu,
            basis="model",
            linear=linear,
            notes=note,
            unlocated=unlocated,
        )
        data.append(replace(d, origin="model", points_only=bool(ts) and not linear))

    if src in _YIELD:
        table, tu, ts, values = _YIELD[src]
        add(
            "sigma_y_model",
            values,
            "MPa",
            table,
            "Initial threshold in a published parameter set. No coupon data, proof offset or strength assessment. Only populated temperatures within the retained modulus domain.",
            ts,
            tu,
        )
    if src == "wu-alsi10mg":
        add(
            "rho",
            (2650, 2650),
            "kg/m^3",
            "p. 8, Table 2",
            "A single density is applied to the table from 20 to 400 °C. No dependence on build porosity specified.",
            (20, 400),
            linear=True,
        )
    if src == "failla-718":
        location = "p. 13, Appendix A, after Ref. 50"
        interval = Transition(
            "solidus to liquidus",
            1533.15,
            1609.15,
            src,
            location,
            "Assumptions for the IN718 simulation. No phase-fraction function.",
        )
        c = replace(c, transitions=(interval,))
        add(
            "latent_heat",
            210,
            "J/g",
            location,
            interval.details,
            unlocated="fusion, 1260–1336 °C",
        )
    if src == "malmelov-625":
        location = "pp. 3–4, §2.2.1"
        latent = Transition(
            "latent heat interval",
            1462.15,
            1609.15,
            src,
            location,
            "Numerical input based on solidification at 60–100 °C/s. Lower endpoint differs from the calculated solidus.",
        )
        solidus = Transition(
            "Scheil solidus",
            1410.15,
            1410.15,
            src,
            location,
            "Thermo-Calc reset threshold for accumulated plastic strain in this model. Separate from the heat interval.",
        )
        note = "The authors identify a tangent CTE. The reference length is unspecified. Only single-phase model inputs are interpolated. No clamping or implicit heat of fusion."
        c = replace(
            c,
            transitions=(solidus, latent),
            details=note,
            assumptions=(
                "Constant density over the retained conductivity grid.",
                "The tabulated heat capacities exclude latent heat.",
            ),
        )
        data[:] = [replace(d, source=replace(d.source, notes=note)) for d in data]
        add(
            "k",
            (9.80, 11.2, 12.8, 14.4, 16.3, 17.3, 19.3, 21.0, 22.6, 24.6, 26.7),
            "W/(m*K)",
            "p. 4, Table 1, conductivity, Ref. 39",
            "Exclude the isolated 1300 °C value inside the melting interval.",
            (20, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000),
            linear=True,
        )
        add(
            "rho",
            (8.44, 8.44),
            "g/cm^3",
            location + ", Ref. 30",
            c.assumptions[0],
            (20, 1000),
            linear=True,
        )
        add(
            "latent_heat",
            150,
            "kJ/kg",
            location + ", Ref. 31",
            latent.details,
            unlocated="fusion and solidification, 1189–1336 °C",
        )
    return c, tuple(data)
