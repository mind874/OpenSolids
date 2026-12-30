"""Show what an explicit clamp changes and where policies cannot fill gaps."""

from _plot_style import (
    BLUE,
    PALE,
    RUST,
    TEAL,
    figure,
    panels,
    samples,
    save,
    table,
)

import opensolids as osl


def requests_for(name, temperatures):
    """Log rejected queries and successful evaluations separately."""
    mat = osl.material(name)
    for t in temperatures:
        for policy in ("raise", "clamp", "extrapolate"):
            row = {
                "material_id": name,
                "requested_T_K": t,
                "policy": policy,
                "evaluated_T_K": None,
                "clamped": None,
                "k_W_per_m_K": None,
                "row_id": None,
                "error": None,
            }
            try:
                result = mat.evaluate("k", t, policy=policy, purpose="reference")
            except ValueError as exc:
                row["error"] = str(exc)
            else:
                row.update(
                    evaluated_T_K=result.evaluated_temperature_K,
                    clamped=result.clamped,
                    k_W_per_m_K=f"{result.value:.12g}",
                    row_id=next(iter(result.row_ids), None),
                )
            yield row


def main() -> None:
    name = "cucrzr-lpbf-bhandari"
    tests = list(requests_for("al-6061-t6", [275, 300, 320]))
    tests.extend(requests_for(name, [298.15, 700, 773.15, 1300]))
    table("policy_cucrzr_k", tests)

    fig = figure(
        4,
        "What happens outside the available data?",
        "The default policy rejects both requests below. An explicit clamp can use a fit endpoint only where the model allows it.",
    )
    fit, points = panels(fig, 2, gap=0.24)
    fit.set_title("6061-T6  /  NIST fit, upper end")
    series = samples("al-6061-t6")
    edge = series.temperature_K[-1]
    request = next(r for r in tests if r["clamped"])
    fit.axvspan(edge, 338, color=PALE)
    fit.plot(series.temperature_K, series.value, color=BLUE)
    fit.plot(edge, series.value[-1], "o", color=BLUE)
    fit.axvline(request["requested_T_K"], ls="--", lw=1.5, color=RUST)
    fit.text(
        320,
        0.1,
        "320 K\nrequested",
        ha="center",
        transform=fit.get_xaxis_transform(),
        color=RUST,
        backgroundcolor=PALE,
    )
    fit.annotate(
        f"Clamp uses {request['evaluated_T_K']:g} K",
        (edge, series.value[-1]),
        (224, 155.5),
        color=BLUE,
        weight="bold",
        arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 1.35},
    )
    fit.set(xlim=(218, 338), ylim=(135, 158), xticks=[220, 240, 260, 280, 300, 320])

    points.set_title("CuCrZr  /  LPBF, solution treated")
    series = samples(name)
    points.plot(series.temperature_K, series.value, "D", color=TEAL)
    points.axvline(700, ls="--", lw=1.5, color=RUST)
    points.text(730, 265, "700 K\nNo reported point", color=RUST, weight="bold")
    points.set(
        xlim=(240, 1330), ylim=(240, 340), xticks=[300, 500, 700, 900, 1100, 1300]
    )
    for ax in (fit, points):
        ax.set(xlabel="Temperature  (K)", ylabel="Conductivity  (W m⁻¹ K⁻¹)")
    save(
        fig,
        "policy_cucrzr_k",
        "The 6061-T6 result belongs to 300 K. On discrete CuCrZr data, raise, clamp and extrapolate all reject the 700 K request.",
        "NIST Cryogenic Material Properties   •   CuCrZr derived k adapted from Bhandari et al. (2023), Table 2   •   CC BY 4.0   •   No per-point k errors reported.",
    )


if __name__ == "__main__":
    main()
