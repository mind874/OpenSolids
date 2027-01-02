"""NASA/TM-2012-217108. Keep foil, tubing and rate-sensitive sheet separate."""

from dataclasses import replace
from types import MappingProxyType

from ._ellis import TENSILE
from ._identity import Step, digest

_CHEMISTRY = "Nominal Cu–8 at% Cr–4 at% Nb. No powder-lot assignment for this product."
_FIELDS = (("sigma_y", "MPa"), ("sigma_uts", "MPa"), ("elongation", "%"), ("E", "GPa"))


def _foil():
    # Table 7 is an unlocated RT study. Table 9 is at one test temperature.
    # The four extensometer tests in Table 7 are a subset of the nine bars.
    for code, orientation, n, room, hot in (
        (
            "lt",
            "long transverse",
            4,
            ((324.1, 13.1), (441.7, 17.7), (8.3, 1.8), (92.0, 1.7)),
            ((96.3, 12.0), (110.8, 12.6), (11.2, 1.7)),
        ),
        (
            "l",
            "longitudinal",
            5,
            ((316.2, 17.6), (402.3, 12.0), (8.0, 1.4), (79.0, 0.5)),
            ((89.8, 22.3), (103.0, 25.3), (12.7, 1.4)),
        ),
    ):
        c = TENSILE.condition(
            "84-foil-" + code,
            "GRCop-84 · 90% cold reduction · foil · " + orientation,
            "GRCop-84",
            "rolled",
            "cold_rolled",
            "Sendzimir mill, 90% cold reduction",
            steps=(Step("cold rolling", details="Sendzimir mill, 90% reduction"),),
            orientation=orientation,
            form="58 µm foil",
            composition=_CHEMISTRY,
            work_history="90% cold reduction",
            parameters=(("cold_reduction_pct", "90"), ("thickness_um", "58")),
            details="RT in air. At 500 °C, vacuum and nominal 8.3e-5/s. The authors discuss annealing during heating, possible misalignment and low-load errors.",
            compatibility="One foil orientation. Each property separates the nominal room result from the single elevated-temperature test. No interpolation or pooled directions.",
        )
        data = []
        for group, cells in enumerate((room, hot)):
            for (key, unit), (value, sd) in zip(
                _FIELDS[: len(cells)], cells, strict=True
            ):
                notes = (
                    "Table 9 gives 4 and 5 tests. The text gives eight after excluding two outliers. Counts withheld. No extensometer. Possible partial anneal."
                    if group
                    else "Only four of nine tests used an extensometer. Modulus count by direction unconfirmed."
                    if key == "E"
                    else "RT in air. Both crosshead and extensometer control used. Do not combine directions."
                )
                data.append(
                    TENSILE.data(
                        c,
                        key,
                        value,
                        unit,
                        ("Table 9, p. 60" if group else "Table 7, p. 58")
                        + ", "
                        + orientation
                        + " mean and SD. Methods pp. 11, 57.",
                        "uniaxial tension, vacuum"
                        if group
                        else "uniaxial tension in air",
                        ts=(500,) if group else (),
                        tu="degC",
                        n=None if group or key == "E" else n,
                        statistic="reported mean",
                        uncertainties=(sd,),
                        uncertainty_kind="reported standard deviation",
                        yield_definition="0.2% offset" if key == "sigma_y" else "",
                        notes=notes,
                    )
                )
        yield c, tuple(data)


def _tube():
    c = TENSILE.condition(
        "84-tube",
        "GRCop-84 · production tube · Ellis",
        "GRCop-84",
        "wrought",
        "drawn",
        "Production tubing, final heat treatment unspecified",
        steps=(Step("tube drawing"),),
        orientation="axial",
        manufacturer="LeFiell Manufacturing",
        form="9.5 mm OD, 1.0 mm wall, nominal",
        composition=_CHEMISTRY,
        work_history="tube drawing",
        parameters=(("strain_rate_per_s", "0.002"), ("gauge_mm", "25")),
        details="NASA GRC. Three tests on production tubing, 25 mm extensometer. Unloaded at 15%, then reloaded under displacement control. Extension after reload uses calibrated crosshead displacement.",
        compatibility="Three Table 10 tests on this tubing only. A similarity to annealed sheet is not evidence of a matching treatment.",
    )
    data = []
    for (key, unit), values, avg, sd in zip(
        _FIELDS,
        ((246, 243, 248), (417, 422, 421), (21.1, 25.4, 21.9), (115, 116, 113)),
        (245.7, 420.0, 22.8, 114.7),
        (2.5, 2.6, 2.3, 1.5),
        strict=True,
    ):
        d = TENSILE.data(
            c,
            key,
            avg,
            unit,
            "Table 10, p. 62. Methods pp. 5, 8, 12.",
            "axial tension",
            statistic="published mean",
            n=3,
            yield_definition="0.2% offset" if key == "sigma_y" else "",
            notes=c.details + f" Table 10 reports a standard deviation of {sd} {unit}.",
        )
        sample = d.evidence[0][0]
        data.append(
            replace(
                d,
                evidence=(
                    tuple(
                        replace(
                            sample,
                            n=1,
                            statistic="individual specimen",
                            original_value=str(v),
                            specimen_id=f"Table 10 tube {i}",
                            locator=f"Table 10, p. 62, sample {i}",
                        )
                        for i, v in enumerate(values, 1)
                    ),
                ),
            )
        )
    return c, tuple(data)


# Eq. 38, Table 11. Rows are (intercept, slope per decade) in MPa or percent
# in the order 0.2% proof stress, ultimate tensile strength, elongation.
RATE_FITS = MappingProxyType(
    {
        "study:ellis12-84-sheet-annealed": (
            ((278.67, 4.11), (481.50, 14.28), (18.42, -0.60)),
            ((224.95, 10.43), (268.09, 11.39), (10.98, -0.20)),
        ),
        "study:ellis12-84-sheet-cr47": (
            ((591.33, 24.58), (631.28, 20.60), (14.62, 1.92)),
            ((197.13, 5.61), (246.61, 10.10), (36.75, 6.17)),
        ),
    }
)
RATES = (2.8e-5, 8.3e-5, 8.3e-4, 8.3e-3)
RATE_KEYS = ("sigma_y_02", "sigma_uts", "elongation")


def entries():
    yield from _foil()
    yield _tube()
    # No temperature-only strength or implied strain rate for these two fits.
    for ident in RATE_FITS:
        rolled = ident.endswith("-cr47")
        state = (
            "47% cold rolled"
            if rolled
            else "as annealed, precise annealing schedule unresolved"
        )
        c = TENSILE.condition(
            ident.removeprefix("study:ellis12-"),
            "GRCop-84 · tensile rate study · " + state,
            "GRCop-84",
            "rolled",
            "cold_rolled" if rolled else "annealed",
            state,
            kind="fit",
            form="sheet",
            composition=_CHEMISTRY,
            steps=(
                Step("cold rolling", details="47% reduction")
                if rolled
                else Step("anneal"),
            ),
            work_history="47% cold reduction" if rolled else "rolled sheet",
            parameters=(("cold_reduction_pct", "47"),) if rolled else (),
            evidence_properties=("sigma_y", *RATE_KEYS),
            details="NASA/TM-2012-217108 pp. 8, 70–72. Tensile fits require a strain rate. RT is unlocated. Hot tests at 400 °C.",
            compatibility="Eq. 38 within one sheet state at a single reported test temperature. Separate rate domains from Fig. 44. No transfer to foil, tube or another reduction.",
        )
        yield c, ()


def rate_revision(ident):
    return digest(
        (
            TENSILE.sha256,
            RATE_KEYS,
            RATES,
            RATE_FITS[ident],
            673.15,
            "b + m * log10(rate_per_s)",
        )
    )
