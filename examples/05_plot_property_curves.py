"""Preserve the distinction between continuous fits and discrete reference data."""

from _plot_style import (
    BLUE,
    MUTED,
    PALE,
    RUST,
    TEAL,
    figure,
    panels,
    rows,
    samples,
    save,
    table,
)

import opensolids as osl


def conductivity():
    fig = figure(
        1,
        "Three ways to read thermal conductivity",
        "Each panel has its own scale. Only the published fits support temperatures between the plotted values.",
    )
    fit, measured, derived = panels(fig, 3, left=0.078, gap=0.28)
    fit.set_title("NIST  /  fitted")
    measured.set_title("GRCop-42  /  measured")
    derived.set_title("IN625  /  derived")
    fit.set_ylabel("Conductivity  (W m⁻¹ K⁻¹)")
    data = []
    for name, label, color, style in (
        ("ss316", "SS316", BLUE, "-"),
        ("in718-nist", "IN718", TEAL, "--"),
    ):
        series = samples(name)
        x = series.temperature_K
        fit.plot(
            x, series.value, style, color=color, label=f"{label}   {x[0]:g}–{x[-1]:g} K"
        )
        data.extend(rows(series))
    fit.set(xlim=(0, 310), ylim=(0, 19), xticks=[0, 100, 200, 300])
    fit.legend(loc="upper left", borderaxespad=0)

    for state, label, color, marker in (
        ("ht", "700 °C for 30 min", BLUE, "s"),
        ("ab", "As-built", TEAL, "o"),
    ):
        series = samples(f"grcop-42-lpbf-{state}-k")
        measured.plot(
            series.temperature_K, series.value, marker, color=color, label=label
        )
        data.extend(rows(series))
    measured.set(xlim=(28, 212), ylim=(0, 330), xticks=[40, 80, 120, 160, 200])
    measured.legend(loc="center left", borderaxespad=0)

    series = samples("in625-lpbf-bhandari")
    derived.plot(
        series.temperature_K,
        series.value,
        "D",
        color=RUST,
        label="LPBF, solution treated",
    )
    derived.set(xlim=(220, 1360), ylim=(7, 32), xticks=[300, 600, 900, 1200])
    derived.legend(loc="upper left", borderaxespad=0)
    data.extend(rows(series))
    for ax in (fit, measured, derived):
        ax.set_xlabel("Temperature  (K)")
    table("k_comparison_regen", data)
    save(
        fig,
        "curve_k_regen",
        "NIST route unspecified. GRCop-42 uses vertical LPBF strips. IN625 uses flash data, density and specific heat. No per-point k errors reported.",
        "NIST Cryogenic Material Properties   •   Adapted from Cortis et al. (2025), Table 7 and Bhandari et al. (2023), Table 2   •   CC BY 4.0 for article data",
    )
    return data


def yield_strength():
    fig = figure(
        2,
        "AlSi10Mg yield strength by build orientation",
        "LPBF bars with as-built surfaces, stress relieved at 350 °C for 2 h. Angles are measured from the build axis.",
        height=6.8,
    )
    axes = panels(fig, 3, left=0.079, gap=0.22, bottom=1.75)
    data = []
    for x, angle in enumerate((0, 45, 90)):
        result = samples(f"alsi10mg-lpbf-sr-{angle}deg", "sigma_y", "MPa")
        data.extend(rows(result))
        for i, row in enumerate(result.evidence):
            if result.uncertainty[i]["kind"] != "standard deviation":
                raise ValueError("Expected a reported standard deviation")
            ax = axes[i]
            y, sd = result.value[i], result.uncertainty[i]["value"]
            ax.errorbar(
                x,
                y,
                yerr=sd,
                marker="o",
                color=TEAL,
                capsize=5,
                capthick=1.8,
                elinewidth=1.8,
            )
            ax.text(
                x,
                y + sd + 7,
                f"{y:.1f} ± {sd:.1f}",
                ha="center",
                weight="bold",
                fontsize=9.7,
            )
            ax.set_title(f"Test at {row['temperature']} °C")
            ax.text(
                x,
                -0.18,
                f"n = {row['n']}",
                color=MUTED,
                fontsize=10,
                transform=ax.get_xaxis_transform(),
                ha="center",
            )
    for ax in axes:
        ax.set(xlim=(-0.52, 2.52), ylim=(0, 190), yticks=[0, 40, 80, 120, 160])
        ax.set_xticks([0, 1, 2], ["0°", "45°", "90°"])
    axes[0].set_ylabel("Reported yield strength  (MPa)")
    table("sigma_y_comparison_regen", data)
    save(
        fig,
        "curve_sigma_y_regen",
        "Dots show means. Bars span ±1 standard deviation. Each n is the reported count for that orientation and temperature.",
        "Adapted from Lehmhus et al. (2022), Table A2   •   CC BY 4.0   •   Yield definition unspecified. Only numerical test temperatures are shown.",
    )
    return data


def diffusivity():
    fig = figure(
        3,
        "IN718 thermal measurements and derived conductivity",
        "As-deposited LPBF material, separate specimens per method. Only the ten released setpoints appear in each panel.",
    )
    left, right = panels(fig, 2, gap=0.24)
    data = []
    for ax, key, unit, title, label, color, marker in (
        (
            left,
            "diffusivity",
            "mm^2/s",
            "Laser flash  /  measured",
            "Diffusivity  (mm²/s)",
            TEAL,
            "o",
        ),
        (
            right,
            "k",
            "W/(m*K)",
            "Source calculation  /  derived",
            "Conductivity  (W m⁻¹ K⁻¹)",
            RUST,
            "D",
        ),
    ):
        result = samples("in718-lpbf-as-deposited", key, unit)
        data.extend(rows(result))
        ax.set_title(title)
        ax.set_xlabel("Test temperature  (°C)")
        ax.set_ylabel(label)
        ax.axvspan(955, 1045, color=PALE)
        ax.text(
            1000,
            0.45,
            "Withheld",
            rotation=90,
            color=MUTED,
            ha="center",
            va="center",
            transform=ax.get_xaxis_transform(),
        )
        ax.plot(
            [float(row["temperature"]) for row in result.evidence],
            result.value,
            marker,
            color=color,
        )
        ax.set(xlim=(-10, 1045), xticks=[50, 200, 400, 600, 800, 1000])
        ax.margins(y=0.15)
    table("diffusivity_comparison_selected", data)
    save(
        fig,
        "curve_diffusivity_selected",
        "At 1000 °C the reported conductivity conflicts with the input product. All four properties at that setpoint are withheld.",
        "Adapted from Arrizubieta et al. (2025), Table A1   •   CC BY 4.0   •   No pointwise uncertainty given. Conductivity uses diffusivity × density × specific heat.",
    )
    return data


if __name__ == "__main__":
    plotted = conductivity() + yield_strength() + diffusivity()
    included = {(row["material_id"], row["property"]) for row in plotted}
    exclusions = []
    for hit in osl.search(include_unavailable=True):
        for key in ("k", "sigma_y", "diffusivity"):
            if (hit.id, key) in included:
                continue
            reason = hit.unavailable_reason
            if not reason:
                reason = (
                    "Available outside selected examples"
                    if key in hit.property_coverage
                    else "Property unavailable"
                )
            exclusions.append(
                {
                    "material_id": hit.id,
                    "family": hit.family,
                    "property": key,
                    "reason": reason,
                }
            )
    table("plot_exclusions_by_property", exclusions)
