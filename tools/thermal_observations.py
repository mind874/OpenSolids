"""Rebuild the CC BY 4.0 AlSi10Mg thermal pack from pinned local evidence.

Use --raw .research-work to check the original PDF, the embedded JPEG and
the color of all 96 retained symbols. The optional image checks use PyMuPDF.
The default build needs only Python 3.11+ and the offline research checkout.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_thermal"
sys.path[:0] = [str(OBS), str(OUT)]
from _pins import RESEARCH_SHA256
from _storage import checked_id, snapshot
from _thermal_pin import THERMAL_SHA256
from observations_pilot import read_csv, require

SOURCE = "lc-akwaboa"
PDF = "1db20ff5737a5f055be805b2012c3679e8bf9eaae6824423ed46e2a0995c443b"
JPEG = "bc71cde1104cfcaf89c8bd6a27a36a6f177847f02ccff85c2e80692c4216828a"
CREDIT = {
    "authors": "Stephen Akwaboa, Congyuan Zeng, Nigel Amoafo-Yeboah, Samuel Ibekwe and Patrick Mensah",
    "version": "Materials 16 (2023), 4920. Published 10 July 2023.",
    "doi": "10.3390/ma16144920",
    "license": "© 2023 the authors. CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "locator": "PDF pp. 1–6. Tables 1–3, Figure 2b,d,f and Equation 1.",
    "changes": (
        "Selected AlSi10Mg only. Transcribed room-temperature density and digitized separable "
        "markers. Added SI conversions, read-off tolerances, method flags, input links and review holds."
    ),
}
# Independent transcription of Tables 2 and 3 in sample order. Preserve trailing zeros.
SETTINGS = dict(enumerate(product((50, 75, 100), (0.2, 0.4, 0.6)), 1))
DENSITIES = (
    ("2.620", "0.003"),
    ("2.681", "0.007"),
    ("2.715", "0.005"),
    ("2.661", "0.008"),
    ("2.651", "0.004"),
    ("2.644", "0.006"),
    ("2.696", "0.005"),
    ("2.697", "0.003"),
    ("2.695", "0.005"),
)
# Endpoint coordinates read on Figure 2 at native resolution. x is a sample index.
# Panel, x pixels for samples 1 and 9, y pixels at lower and upper tick, y limits.
PANELS = {
    "cp": ("2b", 929, 1532, 571, 25, "0.5", "1.1"),
    "diffusivity": ("2d", 929, 1535, 1220, 671, "20", "80"),
    "k": ("2f", 937, 1537, 1858, 1315, "20", "200"),
}
LEGEND = {
    100: "green down triangle",
    200: "blue up triangle",
    300: "red circle",
    400: "black square",
}
UNITS = {
    "rho": ("g/cm^3", "kg/m^3", 1000),
    "cp": ("J/(g*K)", "J/(kg*K)", 1000),
    "diffusivity": ("mm^2/s", "m^2/s", 1e-6),
    "k": ("W/(m*K)", "W/(m*K)", 1),
}
METHODS = {
    "rho": "helium_pycnometry",
    "cp": "comparative_heat_capacity",
    "diffusivity": "laser_flash",
    "k": "conductivity_from_diffusivity_cp_density",
}
HOLDS = {
    "akwaboa-density": (
        "Sample 3 helium density exceeds the 2.7 g/cm³ reference. The authors discuss accessible pores. "
        "Verify the apparent density and any conductivity calculated from it."
    ),
    "akwaboa-cp-label": (
        "Page 6 singles out sample 3 for low specific heat, but Figure 2b places sample 2 lower at "
        "every temperature. Retain the plotted indices. Verify both sample assignments and dependent k."
    ),
    "akwaboa-input-gap": (
        "No separable diffusivity marker for this condition and temperature. "
        "The plotted conductivity cannot be checked against all three inputs."
    ),
}


def check_color(image, marker):
    """Check a 5×5 center patch while allowing for black error-bar strokes."""
    x, y = int(marker["x_px"]), int(marker["y_px"])
    t = int(marker["temperature"])
    matches = 0
    for i, j in product(range(-2, 3), repeat=2):
        red, green, blue = image.pixel(x + i, y + j)
        matches += {
            100: green > 75 and green > max(red, blue) + 40,
            200: blue > 125 and blue > max(red, green) + 50,
            300: red > 125 and red > max(green, blue) + 50,
            400: max(red, green, blue) < 70,
        }[t]
    require(matches >= 13, f"Unexpected center color at {x}, {y}")


def check_original(raw, markers):
    import pymupdf

    pdf = (raw / "light_copper/al_k.pdf").read_bytes()
    require(sha256(pdf).hexdigest() == PDF, "Review changed paper")
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        license_text = "".join(doc[0].get_text().split())
        require(
            "https://creativecommons.org/licenses/by/4.0/" in license_text,
            "Check rights",
        )
        setup = " ".join(doc[2].get_text().split())
        density = " ".join(doc[4].get_text().split()).split(
            "Table 3. Measured densities", 1
        )[1]
        for sample, (power, speed) in SETTINGS.items():
            name = f"{power}-{speed}"
            require(f"{sample} {power} {speed} Ti-{name} Al-{name}" in setup, name)
            val, spread = DENSITIES[sample - 1]
            require(f"{val} ± {spread}" in density.split(name, 1)[1][:38], name)
        (xref,) = [i[0] for i in doc[3].get_images() if i[2:4] == (1587, 1946)]
        jpeg = doc.extract_image(xref)["image"]
    require(sha256(jpeg).hexdigest() == JPEG, "Review changed Figure 2")
    image = pymupdf.Pixmap(jpeg)
    for marker in markers.values():
        check_color(image, marker)
    print(
        "Matched license, nine Table 2 settings and Table 3 pairs, Figure 2 JPEG and 96 marker colors"
    )


def graph_controls():
    controls = {}
    for panel in read_csv("light_copper/figures.csv"):
        if panel["source_id"] != SOURCE:
            continue
        prop = panel["property"]
        name, x0, x1, y0, y1, bottom, top = PANELS[prop]
        expected = {
            "panel_id": f"{SOURCE}-{name}",
            "pdf_page": "4",
            "jpeg_sha256": JPEG,
            "width": "1587",
            "height": "1946",
            "x0": "1",
            "x1": "9",
            "x0_px": str(x0),
            "x1_px": str(x1),
            "y0_px": str(y0),
            "y1_px": str(y1),
            "y0": bottom,
            "y1": top,
            "vertical_allowance_px": "4",
        }
        require(all(panel[k] == v for k, v in expected.items()), panel["panel_id"])
        controls[panel["panel_id"]] = panel
    markers = {}
    for marker in read_csv("light_copper/markers.csv"):
        if marker["panel_id"] not in controls:
            continue
        prop = controls[marker["panel_id"]]["property"]
        key = marker["condition_id"], marker["temperature"], prop
        require(key not in markers, f"Ambiguous marker for {key}")
        markers[key] = marker
    require(len(controls) == 3 and len(markers) == 96, "Check Figure 2 scope")
    return controls, markers


def graph_details(row, sample, panel, marker):
    """Reconstruct the plotted value from the integer coordinates using decimal ticks."""
    name, x0, x1, y0, y1, bottom, top = PANELS[row["property"]]
    x, y = int(marker["x_px"]), int(marker["y_px"])
    temp = int(marker["temperature"])
    places = int(panel["decimals"])
    slope = (Decimal(top) - Decimal(bottom)) / (y1 - y0)
    estimate = Decimal(bottom) + slope * (y - y0)
    minimum = 4 * abs(slope) + Decimal("0.5") * Decimal(10) ** -places
    require(
        marker["marker"] == LEGEND[temp]
        and abs(x - (x0 + (sample - 1) * (x1 - x0) / 8)) <= 1
        and y1 <= y <= y0
        and round(estimate, places) == Decimal(row["value"])
        and row["uncertainty"] == panel["tolerance"]
        and Decimal(row["uncertainty"]) >= minimum
        and row["uncertainty_kind"] == "estimated read-off tolerance only"
        and row["basis"] == "digitized"
        and row["locator"] == f"Fig. {name} p. 4, sample {sample}"
        and row["temperature_unit"] == "degC"
        and row["T_K"] == temp + 273.15
        and row["n"] == "3",
        f"Review marker for {row['row_id']}",
    )
    return {
        "panel": name,
        "pdf_page": 4,
        "jpeg_sha256": JPEG,
        "width_px": 1587,
        "height_px": 1946,
        "origin": "upper left, y increases downward",
        "marker": marker["marker"],
        "x_px": x,
        "y_px": y,
        "x_axis": {
            "quantity": "sample index",
            "tick_pixels": [x0, x1],
            "tick_values": [1, 9],
        },
        "y_axis": {
            "quantity": row["property"],
            "tick_pixels": [y0, y1],
            "tick_values": [float(bottom), float(top)],
            "unit": row["unit"],
        },
        "vertical_allowance_px": 4,
        "decimals": places,
        "error_bars_transcribed": False,
    }


def controls_for(row, index, panels, markers):
    cid, temp, prop = row["condition_id"], row["temperature"], row["property"]
    sample = int(cid.rsplit("-", 1)[1])
    power, speed = SETTINGS[sample]
    unit, si, factor = UNITS[prop]
    require(
        row["unit"] == unit
        and row["unit_SI"] == si
        and math.isclose(row["value_SI"], float(row["value"]) * factor, rel_tol=1e-13)
        and math.isclose(
            row["uncertainty_SI"], float(row["uncertainty"]) * factor, rel_tol=1e-13
        )
        and not row["hold_ids"],
        row["row_id"],
    )
    history = {
        "sample_index": sample,
        "designation": f"Al-{power}-{speed}",
        "power_W": power,
        "speed_m_per_s": speed,
        "hatch_um": 100,
        "layer_um": 30,
        "source_basis": "derived" if prop == "k" else "measured",
        "temperature_role": "test",
    }
    detail = {"method": METHODS[prop], "history": history, "transformations": []}
    flags = []
    holds = []
    if prop == "rho":
        require(
            (row["value"], row["uncertainty"]) == DENSITIES[sample - 1]
            and row["temperature_unit"] == ""
            and temp == "RT"
            and row["T_K"] is None
            and row["n"] == ""
            and row["basis"] == "measured"
            and row["uncertainty_kind"] == "Reported ±, type unspecified",
            row["row_id"],
        )
        history.update(
            diameter_mm=8,
            thickness_mm=5,
            gas="helium",
            instrument="Micromeritics AccuPyc II 1340",
            reference_density_g_per_cm3=2.7,
        )
        flags.append("helium-accessible pores may bias density")
    else:
        marker = markers.pop((cid, temp, prop))
        panel = panels[marker["panel_id"]]
        history.update(
            figure=graph_details(row, sample, panel, marker),
            protocol_samples_per_temperature=3,
            thermal_sequence_known=False,
        )
        flags.extend(
            ("read-off tolerance only", "protocol count", "thermal sequence unknown")
        )
        detail["transformations"].append(
            "Read symbol center on the original embedded JPEG. Linear ordinate, x is sample "
            "index, legend gives test temperature. No numerical error bars recovered."
        )
        if prop in ("cp", "diffusivity"):
            history.update(
                diameter_mm=12.7,
                thickness_mm=3,
                instrument="Netzsch LFA 467",
                surface="600 mesh SiC ground, graphite coated",
            )
        if prop == "cp":
            history["reference_material"] = "molybdenum"
            flags.append("comparative heat capacity")
        if prop == "k":
            # Link published inputs by processing condition. No common physical disc
            # or per-specimen pairing is established by the original publication.
            inputs = {
                "rho": index[cid, "RT", "rho"],
                "cp": index[cid, temp, "cp"],
                "diffusivity": index.get((cid, temp, "diffusivity")),
            }
            history.update(
                equation="Eq. 1, k(T) = diffusivity(T) × cp(T) × rho(RT)",
                input_row_ids={
                    key: value["row_id"] if value else None
                    for key, value in inputs.items()
                },
                missing_inputs=[key for key, value in inputs.items() if value is None],
                input_scope="Same processing condition. Separate density and flash disc geometries.",
                density_temperature_kind="RT",
            )
            flags.extend(
                ("source-derived conductivity", "room-temperature density input")
            )
            if not inputs["diffusivity"]:
                holds.append("akwaboa-input-gap")
            else:
                calculated = math.prod(v["value_SI"] for v in inputs.values())
                require(abs(calculated / row["value_SI"] - 1) < 0.005, row["row_id"])
    if sample == 3 and prop in {"rho", "k"}:
        holds.append("akwaboa-density")
    if sample in {2, 3} and prop in {"cp", "k"}:
        holds.append("akwaboa-cp-label")
    if holds:
        flags.append("specific hold")
    row["flags"] = "|".join([row["flags"], *flags])
    row["hold_ids"] = "|".join(holds)
    return detail, holds


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Unreviewed research snapshot")
    panels, markers = graph_controls()
    if raw is not None:
        check_original(raw, markers)
    (source,) = [s for s in tables["sources"] if s["source_id"] == SOURCE]
    require(
        source["doi"] == CREDIT["doi"]
        and source["sha256"] == PDF
        and source["rights"].startswith("CC BY 4.0"),
        "Review source or rights",
    )
    rows = [r for r in tables["observations"] if r["source_id"] == SOURCE]
    index = {(r["condition_id"], r["temperature"], r["property"]): r for r in rows}
    ids = {checked_id(r) for r in rows}
    require(
        len(index) == len(ids) == len(rows) == 105
        and Counter(r["property"] for r in rows)
        == {"rho": 9, "cp": 36, "diffusivity": 32, "k": 28},
        "Unexpected source scope",
    )
    conditions = [
        c for c in tables["conditions"] if c["condition_id"] in {k[0] for k in index}
    ]
    require(len(conditions) == 9, "Expected nine powder-bed conditions")
    for c in conditions:
        power, speed = SETTINGS[int(c["condition_id"].rsplit("-", 1)[1])]
        require(
            c["family"] == "AlSi10Mg"
            and c["route"] == "LPBF"
            and f"Al-{power}-{speed} " in c["details"]
            and c["orientation"] == "unknown",
            c["condition_id"],
        )
    data = {k: [] for k in tables}
    data.update(
        sources=[source],
        conditions=conditions,
        observations=rows,
        holds=[{"rule": name, "reason": reason} for name, reason in HOLDS.items()],
        screening=[
            {"row_id": s["row_id"], "split_block": s["split_block"]}
            for s in tables["screening"]
            if s["row_id"] in ids
        ],
    )
    details = {}
    for row in rows:
        uid = row["row_id"]
        details[uid], holds = controls_for(row, index, panels, markers)
        data["row_holds"].extend({"row_id": uid, "rule": name} for name in holds)
    require(
        not markers and len(data["screening"]) == len(ids),
        "Incomplete thermal controls",
    )
    require(
        sum(bool(r["hold_ids"]) for r in rows) == 16
        and Counter(h["rule"] for h in data["row_holds"])
        == {
            "akwaboa-density": 4,
            "akwaboa-cp-label": 13,
            "akwaboa-input-gap": 4,
        },
        "Check holds and dependent outputs",
    )
    support = [
        {"url": source["url"], "sha256": PDF, "locator": CREDIT["locator"]},
        {
            "url": source["url"] + "#page=4",
            "sha256": JPEG,
            "locator": "Original embedded Figure 2 JPEG, 1587 × 1946 px",
        },
    ]
    return {
        "credits": {SOURCE: CREDIT},
        "tables": data,
        "support": {SOURCE: support},
        "row_details": details,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw", type=Path, help="Check the archived PDF and chart using PyMuPDF"
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    content = (
        json.dumps(
            payload, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
        )
        + "\n"
    ).encode()
    digest = sha256(content).hexdigest()
    print("Thermal SHA-256", digest)
    require(digest == THERMAL_SHA256, "Review the thermal pack before changing its pin")
    path = OUT / "thermal.json"
    if args.write:
        path.write_bytes(content)
    require(path.read_bytes() == content, "Thermal pack differs from checked sources")
    print(
        "Verified 9 RT densities, 96 thermal markers, 24 input products and 16 held rows"
    )


if __name__ == "__main__":
    main()
