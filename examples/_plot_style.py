"""Shared styling, exact point extraction and CSV export for the visual examples."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import opensolids as osl

plt.switch_backend("Agg")

ASSETS = Path(__file__).resolve().parents[1] / "docs" / "assets"
INK = "#122f43"
MUTED = "#455f72"
BLUE = "#155ca6"
TEAL = "#007666"
RUST = "#b54a12"
PALE = "#edf3f6"
GRID = "#d9e3e9"


def figure(number, title, subtitle, *, height=6.5):
    plt.style.use("default")
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "text.color": INK,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.edgecolor": GRID,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.axisbelow": True,
            "axes.labelpad": 9,
            "axes.titlelocation": "left",
            "axes.titlepad": 14,
            "axes.titlesize": 14,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 8,
            "ytick.major.pad": 6,
            "legend.frameon": False,
            "legend.fontsize": 10.5,
            "lines.linewidth": 2.4,
            "lines.markersize": 8,
            "savefig.facecolor": "white",
        }
    )
    fig = plt.figure(figsize=(13, height))
    fig.text(
        0.047,
        1 - 0.37 / height,
        f"OPENSOLIDS     /     {number:02d}     REFERENCE DATA",
        weight="bold",
        color=TEAL,
        fontsize=10,
    )
    fig.text(0.047, 1 - 0.85 / height, title, weight="bold", fontsize=22)
    fig.text(0.047, 1 - 1.22 / height, subtitle, color=MUTED, fontsize=12)
    return fig


def panels(fig, count, *, left=0.08, gap=0.25, bottom=1.68):
    height = fig.get_figheight()
    fig.subplots_adjust(
        left=left,
        right=0.956,
        bottom=bottom / height,
        top=1 - 2.08 / height,
        wspace=gap,
    )
    return fig.subplots(1, count)


def save(fig, name, note, credits):
    height = fig.get_figheight()
    fig.text(0.047, 0.61 / height, note, color=INK, fontsize=10.7)
    fig.text(0.047, 0.29 / height, credits, color=MUTED, fontsize=9.6)
    path = ASSETS / "plots" / f"{name}.png"
    path.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(path, dpi=150, metadata={"Software": f"OpenSolids {osl.__version__}"})
    plt.close(fig)
    print(path.name)


def table(name, records):
    path = ASSETS / "data" / f"{name}.csv"
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(records[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records)
    print(path.name, len(records), "rows")


def samples(name, key="k", units=None):
    """Evaluate all reported setpoints, or sample a continuous fit at its own bounds."""
    material = osl.material(name)
    curve = material.curve(key)
    temperatures = curve.temperatures
    if temperatures is None:
        temperatures = np.linspace(curve.valid_T_min, curve.valid_T_max, 151)
    return material.evaluate(key, temperatures, purpose="reference", units=units)


def rows(result):
    """Write the plotted values with reported units, locators and uncertainty semantics."""
    data = []
    for i, (t, y) in enumerate(zip(result.temperature_K, result.value, strict=True)):
        evidence = result.evidence[i] if result.evidence else {}
        uncertainty = result.uncertainty[i] if result.uncertainty else None
        data.append(
            {
                "material_id": result.material_id,
                "condition_id": evidence.get("condition_id"),
                "property": result.property_key,
                "T_K": t,
                "value": f"{y:.12g}",
                "unit": result.units,
                "basis": evidence.get("basis", "published fit"),
                "n": evidence.get("n"),
                "uncertainty": f"{uncertainty['value']:.12g}" if uncertainty else None,
                "uncertainty_kind": evidence.get("uncertainty_kind"),
                "reported_temperature": evidence.get("temperature"),
                "temperature_unit": evidence.get("temperature_unit"),
                "reported_value": evidence.get("value"),
                "reported_unit": evidence.get("unit"),
                "row_id": evidence.get("row_id"),
                "source_id": result.sources[0].source_id,
                "citation": result.sources[0].url_or_citation_id,
                "locator": evidence.get("locator"),
                "notes": evidence.get("notes"),
            }
        )
    return data
