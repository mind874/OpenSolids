"""Plot two nonoverlapping studies without drawing over a temperature gap.

Install opensolids[viz] and run python examples/16_plot_sweep.py grcop.png
or leave off the filename for an interactive Matplotlib window.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

import opensolids as osl


def make_figure():
    from matplotlib import pyplot as plt

    copper = osl.get("GRCop-42 AM")
    temperatures = np.unique(np.r_[np.arange(40, 974, 2), 298.15, 973.15])
    traces = copper.sweep("k", temperatures, missing="none")

    fig, ax = plt.subplots(figsize=(9, 4.7), layout="constrained")
    fig.set_facecolor("#f8f4e9")
    ax.set_facecolor("#f8f4e9")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#c9d1ca")
    # Put every dataset on its own line. A missing point or a point from a
    # different study breaks that line even when the samples are consecutive.
    for source, label, color in (
        ("curated-public-src:gc-cortis", "Cortis et al.", "#00736d"),
        (
            "curated-public-src:bhandari",
            "Bhandari et al. · mean of 7 series",
            "#c54b15",
        ),
    ):
        values = [
            row.value if row is not None and row.source.identifier == source else np.nan
            for row in traces
        ]
        ax.plot(temperatures, values, label=label, color=color, linewidth=2.6)
    ax.axvspan(200, 298.15, color="#f6e6b9", label="No estimate in the interior")
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel("Thermal conductivity (W/(m·K))")
    ax.set_title(
        "GRCop-42  /  LPBF profile", loc="left", weight="bold", color="#0c283e"
    )
    ax.legend(frameon=False, loc="lower right")
    fig.supxlabel(
        "Adapted from doi:10.3390/met15060604 and doi:10.3390/jmmp7050160 · CC BY 4.0",
        fontsize=9,
        color="#405d69",
    )
    return fig


def main():
    from matplotlib import pyplot as plt

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", help="Optional PNG, PDF or SVG")
    args = parser.parse_args()
    fig = make_figure()
    if args.output:
        fig.savefig(args.output, dpi=180)
    else:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
