"""Show the NIST reference fit and separate NACA exposure-specific rod tests."""

from _plot_style import BLUE, MUTED, TEAL, figure, panels, rows, samples, save, table


def main() -> None:
    fig = figure(
        6,
        "6061-T6 across two independent sources",
        "The conductivity fit and the tensile tests describe different records. Each rod test has its own exposure history.",
        height=6.7,
    )
    fit, points = panels(fig, 2, gap=0.31, bottom=1.88)
    series = samples("al-6061-t6")
    table("al6061_nist_k", rows(series))
    fit.plot(series.temperature_K, series.value, color=BLUE)
    fit.set_title("NIST  /  conductivity fit")
    fit.set(
        xlim=(0, 310),
        ylim=(0, 175),
        xlabel="Temperature  (K)",
        ylabel="Conductivity  (W m⁻¹ K⁻¹)",
    )
    fit.text(12, 150, "4–300 K\nRoute unspecified", color=MUTED)

    data = []
    for index, (temp, duration) in enumerate(
        ((300, 100), (300, 200), (400, 100), (400, 200))
    ):
        for mode, dx, color, marker in (
            ("continuous", -0.14, BLUE, "o"),
            ("intermittent", 0.14, TEAL, "s"),
        ):
            name = f"al-6061-t6-rod-{mode}-{temp}f-{duration}h"
            result = samples(name, "sigma_y", "MPa")
            data.extend(rows(result))
            points.plot(
                index + dx,
                result.value[0],
                marker,
                color=color,
                label=mode.title() if index == 0 else None,
            )
    table("al6061_naca_sigma_y", data)
    points.set_title("NACA  /  measured rod yield")
    points.set_xticks(range(4), ["100 h", "200 h", "100 h", "200 h"])
    for x, temp in ((0.5, 300), (2.5, 400)):
        points.text(
            x,
            -0.24,
            f"{temp} °F",
            ha="center",
            color=MUTED,
            weight="bold",
            transform=points.get_xaxis_transform(),
        )
    points.axvline(1.5, ymax=0.85, color="#cbd7df", lw=1)
    points.set(xlim=(-0.55, 3.55), ylim=(125, 275), ylabel="0.2% offset yield  (MPa)")
    points.legend(loc="upper center", ncol=2, borderaxespad=0)
    save(
        fig,
        "al6061_multidatabase",
        "Each marker is one rolled and drawn rod test at the stated exposure temperature. No uncertainty was provided for these individual results.",
        "NIST Cryogenic Material Properties   •   Adapted from Stickley and Anderson (1956), Table II, NTRS 20040035594   •   No AM or T6511 data shown.",
    )


if __name__ == "__main__":
    main()
