"""Rebuild the GRCop expansion observations from the pinned historical index.

No network requests. Pass --raw .research-work to check the original DOCX
including both embedded EMF tables and twelve PNGs using PyMuPDF and NumPy.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import struct
import sys
import zipfile
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_expansion"
sys.path[:0] = [str(OBS), str(OUT)]
from _expansion_pin import EXPANSION_SHA256
from _pins import RESEARCH_SHA256
from _storage import checked_id, snapshot
from observations_pilot import LICENSE, require

SOURCE = "sx-chen"
HOLD = "chen-heading"
DOCX = "df56583d5ca69475baac8cc6cd06c10e5e509e649e13d4e8dfb7b4aaa9e9527e"
SUPPLEMENT = "https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx"
CREDIT = {
    "authors": "Yehong Chen, Congyuan Zeng, Huan Ding, Selami Emanet, Paul R. Gradl, David L. Ellis and Shengmin Guo",
    "version": "Materials Today Communications 36 (2023), 106665, supplementary material.",
    "doi": "10.1016/j.mtcomm.2023.106665",
    "publication": "https://doi.org/10.1016/j.mtcomm.2023.106665",
    "article": "https://www.sciencedirect.com/science/article/pii/S2352492823013569",
    "license": "CC BY 4.0",
    "license_url": LICENSE,
    "supplement_terms": "https://legacyfileshare.elsevier.com/em/standard-cc-by-jpla.pdf#page=2",
    "license_basis": (
        "ScienceDirect lists this Word attachment as supplementary material to the CC BY article. "
        "Elsevier's standard CC BY agreement, Supplemental Materials, applies the article license "
        "to an accompanying open-access supplement. No conflicting notice identified."
    ),
    "locator": "Supplementary Appendices A and B, plots E–H. Article §§2.1, 2.4, 2.6 and 3.5.",
    "changes": (
        "Selected interior cells from six sample labels, realigned columns, normalized units, "
        "linked verification plots, and added cycle, definition and review annotations. "
        "No author or publisher endorsement is implied."
    ),
}

# Order of the specimen columns in each of the original tables. B is reordered.
ORDER = {
    "alpha_mean": [
        "42-1",
        "42-2",
        "42-3",
        "42-4",
        "42-5",
        "42-6",
        "42-7",
        "84-1",
        "84-2",
    ],
    "alpha": ["42-4", "42-2", "42-3", "42-7", "42-1", "42-5", "42-6", "84-1", "84-2"],
}
EMF = {
    "alpha_mean": (
        1,
        "35ff7f0f818a2dab57141c66fe2f5ca73c2c4709d49d9a68805290f9bcd82e4e",
    ),
    "alpha": (2, "5189062ba01f686c536c613617be1f30c70a49c9a1610e6d59376aafdc2dff47"),
}
PLOTS = {
    "42-1": (12, 21),
    "42-4": (14, 24),
    "42-5": (15, 25),
    "42-7": (17, 27),
    "84-1": (19, 29),
    "84-2": (20, 30),
}
PNG = {
    12: "638f42f84d5c8c2b5825d5d4b1d1fd7426a82f98e9c9ae350e0fde57f2a485fd",
    14: "e05a234b05183d1715de7f7620c934b24d49faefc98194259fc05e1c5bf2ac07",
    15: "4c8b61ef3e472e18dc53906fb544f53a69322988dc964ab8e49e713463bb0ddb",
    17: "c8bcb8d74e6d0aad04a127a5e5347b806d0b4e6804a991c88535f6ab94088b1c",
    19: "8dfef6360cd09b7000f0bef0878688b960681b8def11c0f5bbf99291dbbbfd0a",
    20: "42b719316c1204353bc000512a536dbef9ebaa2897248c312d522705b2fbf109",
    21: "e2645d984a963f87297bd50c87f0585092e7262d56236ad146cc42db6ed977b9",
    24: "83b9b0910906654001373c7c45cd0f2efbcf8068b69860a7f93e1360b50b347b",
    25: "4653976f7adaf6c1221163f0da8506dcd1a14dbe62253beefa779f9d265481ac",
    27: "93f31dec16e3b6387d87369d65d65c362cd19ae4af518c600ce9a3ded1061a26",
    29: "0537485731eabc14864fcbbfc0bcfe146e2d13b66cc16ba4466675da0637258a",
    30: "9195616c4471aca125f3e3efbae253e74c7002a1583d393f1986bd3efd90adec",
}
TEMPERATURES = range(100, 851, 50)
# Independent transcription controls. Per specimen, Appendix A then B, 100–850 °C.
VALUES = {
    "42-1": (
        "9.61 13.19 14.68 15.49 16.03 16.40 16.69 16.91 17.12 17.31 17.51 17.71 17.91 18.11 18.35 18.63",
        "17.28 19.13 18.38 18.44 18.47 18.61 18.68 18.86 18.84 19.16 19.80 20.00 20.60 21.20 22.20 23.80",
    ),
    "42-4": (
        "10.09 13.84 15.25 16.02 16.53 16.87 17.15 17.38 17.58 17.74 17.93 18.11 18.30 18.47 18.70 18.98",
        "17.77 19.90 18.69 19.09 18.65 18.75 19.31 19.38 18.95 19.54 20.20 21.40 20.60 21.20 22.60 24.00",
    ),
    "42-5": (
        "9.50 13.34 14.93 15.79 16.43 16.89 17.21 17.45 17.66 17.85 18.08 18.30 18.53 18.77 18.99 19.27",
        "17.44 19.70 18.64 19.21 19.31 19.44 19.49 19.24 19.55 19.81 20.80 21.30 21.50 21.70 22.80 23.70",
    ),
    "42-7": (
        "8.89 12.56 14.28 15.24 15.87 16.31 16.66 16.91 17.15 17.37 17.60 17.82 18.04 18.25 18.47 18.72",
        "16.31 19.01 18.76 18.65 18.64 18.93 19.02 19.01 19.28 19.65 20.00 20.70 21.00 21.30 21.80 23.00",
    ),
    "84-1": (
        "8.65 12.18 13.78 14.65 15.23 15.66 15.99 16.12 16.35 16.58 16.82 17.05 17.26 17.47 17.71 17.97",
        "16.25 18.14 17.92 17.86 18.02 18.08 18.28 18.14 18.51 18.96 19.41 19.60 20.30 20.90 21.50 22.70",
    ),
    "84-2": (
        "8.71 12.83 14.39 15.16 15.65 15.99 16.28 16.47 16.67 16.83 17.02 17.20 17.39 17.59 17.81 18.05",
        "17.24 19.70 18.13 17.71 17.92 18.04 18.22 18.21 18.43 18.26 19.09 19.70 20.20 20.50 21.50 22.40",
    ),
}


def cell(sample, prop, t, value):
    """Source locations in native EMF text coordinates, not raster pixel units."""
    mean = prop == "alpha_mean"
    index = ORDER[prop].index(sample)
    number, digest = EMF[prop]
    x = (161 + 80 * index) if mean else (198 + 98 * index)
    if len(value) == 4:  # center alignment of values below 10
        x += 4 if mean else 5
    y = (92 + 22 * (t // 50)) if mean else (109 + 26 * (t // 50))
    return {
        "appendix": "A" if mean else "B",
        "media": f"word/media/image{number}.emf",
        "sha256": digest,
        "specimen_column": index + 1,
        "emf_text_xy": [x, y],
        "printed_unit": "ppm/°C",
        "internal_heading": "Average CTE",
        "caption_kind": "average" if mean else "instantaneous",
    }


def panel(sample, prop):
    alloy, label = sample.split("-")
    j = int(prop == "alpha")
    no = PLOTS[sample][j]
    if no >= 21:
        x1, x2, y0 = 140, 1123, 725
    elif no in (14, 15):
        x1, x2, y0 = 135, 1360, 901 if no == 14 else 839
    else:
        x1, x2, y0 = 135, 1123, 729
    return {
        "panel": ("EG" if alloy == "42" else "FH")[j]
        + f"({'abcdefgh'[int(label) - 1]})",
        "media": f"word/media/image{no}.png",
        "sha256": PNG[no],
        "x_degC": [0, 1200],
        "x_pixels": [x1 + 0.5, x2 + 0.5],
        "y_ppm_per_K": [0, 20 if no == 12 else 30],
        "y_pixels": [y0 + 0.5, 28.5],
    }


def captions(doc):
    """Bind displayed captions to file relationships, including duplicated plots."""
    links = {
        e.get("Id"): e.get("Target")
        for e in ElementTree.fromstring(doc.read("word/_rels/document.xml.rels"))
    }
    root = ElementTree.fromstring(doc.read("word/document.xml"))
    appendix = pending = None
    media = {}
    for paragraph in root.findall(".//{*}p"):
        text = "".join(node.text or "" for node in paragraph.findall(".//{*}t"))
        if text.startswith("Appendix "):
            appendix = text[9]
            if appendix in "AB":
                require(
                    ("Average" if appendix == "A" else "Instantaneous") in text, text
                )
            if appendix in "EF":
                require("Reference Temperature = 20 °C" in text, text)
        for node in paragraph.iter():
            for rid in node.attrib.values():
                if rid in links and links[rid].startswith("media/"):
                    pending = "word/" + links[rid]
                    if appendix in ("A", "B"):
                        media[appendix] = pending
                        pending = None
        if text.startswith("(") and pending:
            media[appendix + text.split()[0]] = pending
            pending = None
    require(
        media["C(b)"] == media["C(f)"] and media["E(b)"] == media["E(c)"],
        "Review reused figures",
    )
    return media


def original_table(doc, media, prop):
    """Check headers, sample columns and all selected cell positions in the EMF."""
    mean = prop == "alpha_mean"
    name = media["A" if mean else "B"]
    number, digest = EMF[prop]
    data = doc.read(name)
    require(
        name == f"word/media/image{number}.emf" and sha256(data).hexdigest() == digest,
        name,
    )
    found = {}
    pos = 0
    while pos < len(data):
        kind, size = struct.unpack_from("<II", data, pos)
        require(8 <= size <= len(data) - pos, name)
        if kind == 84:  # EMR_EXTTEXTOUTW, offsets are relative to this record
            x, y, n, offset = struct.unpack_from("<iiII", data, pos + 36)
            require(offset + 2 * n <= size and (x, y) not in found, name)
            found[x, y] = data[pos + offset : pos + offset + 2 * n].decode("utf-16le")
        pos += size
    require(len(found) == (224 if mean else 233), name)
    require(found[416 if mean else 513, 3] == "Average CTE (ppm/°C)", name)
    require(found[55, 70] == "(°C)" if mean else found[68, 82] == "(°C)", name)
    require(
        found[381, 25] == "GRCop-42" and found[741, 25] == "GRCop-84"
        if mean
        else found[420, 29] == "GRCop-42" and found[910, 29] == "GRCop-84",
        name,
    )
    for i, sample in enumerate(ORDER[prop]):
        alloy, label = sample.split("-")
        if mean:
            require(found[147 + 80 * i, 70] == f"Sample {label}", sample)
        else:
            require(
                found[175 + 98 * i, 56] == f"GRCop-{alloy}-"
                and found[216 + 98 * i, 82] == label,
                sample,
            )
    initial = None
    for i, t in enumerate((25, *range(50, 1001, 50))):
        y = (92 + 22 * i) if mean else (109 + 26 * i)
        label, *values = [found[key] for key in sorted(found) if key[1] == y]
        require(label == str(t), name)
        row = dict(zip(ORDER[prop], values, strict=True))
        if t == 25:
            initial = row
        else:
            require(row["42-2"] == row["42-6"], "Check excluded sample labels")
        if t in TEMPERATURES:
            for sample in PLOTS:
                expected = VALUES[sample][int(not mean)].split()[TEMPERATURES.index(t)]
                xy = cell(sample, prop, t, expected)["emf_text_xy"]
                require(
                    row[sample] == found[tuple(xy)] == expected, f"{sample} {prop} {t}"
                )
    return initial


def original_plot(doc, media, sample, prop):
    """Compare a separately located blue marker against each tabular value."""
    import numpy as np
    import pymupdf

    fig = panel(sample, prop)
    png = doc.read(fig["media"])
    require(
        media[fig["panel"]] == fig["media"]
        and sha256(png).hexdigest() == fig["sha256"],
        fig["panel"],
    )
    pix = pymupdf.Pixmap(png)
    rgb = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)
    x0, x1 = fig["x_pixels"]
    y0, y1 = fig["y_pixels"]
    errors = []
    for t, value in zip(
        TEMPERATURES, VALUES[sample][int(prop == "alpha")].split(), strict=True
    ):
        x = round(x0 + (x1 - x0) * t / 1200)
        r, g, b = rgb[: int(y0), x - 2 : x + 3, :3].astype(np.int16).transpose(2, 0, 1)
        mark = np.where((b - g > 36) & (g - r > 14))[0]
        orange = (r - g > 35) & (g - b > 30)
        require(
            len(mark) > 5 and not orange.any(),
            f"Missing or creep-marked {fig['panel']} {t}",
        )
        estimate = (y0 - float(np.median(mark))) / (y0 - y1) * fig["y_ppm_per_K"][1]
        errors.append(abs(float(value) - estimate))
    require(max(errors) < 0.10, f"Check plot {fig['panel']}")
    return max(errors)


def verify_original(raw):
    content = (raw / "ss_expansion/chen.docx").read_bytes()
    require(sha256(content).hexdigest() == DOCX, "Supplement digest mismatch")
    with zipfile.ZipFile(io.BytesIO(content)) as doc:
        media = captions(doc)
        require(
            original_table(doc, media, "alpha_mean")
            == original_table(doc, media, "alpha"),
            "Check repeated 25 °C row",
        )
        maximum = max(original_plot(doc, media, s, p) for s in PLOTS for p in ORDER)
    print(
        f"Verified 192 positioned cells and 12 plots. Largest marker difference {maximum:.4f} ppm/K"
    )


def annotation(row):
    uid = checked_id(row)
    sample = row["condition_id"].removeprefix("sx-")
    prop = row["property"]
    mean = prop == "alpha_mean"
    t = int(row["temperature"])
    value = VALUES[sample][int(not mean)].split()[TEMPERATURES.index(t)]
    table = cell(sample, prop, t, value)
    plot = panel(sample, prop)
    specimen = f"GRCop-{sample}"
    require(
        row["locator"]
        == f"Appendix {table['appendix']}, {specimen}, {t} °C row, cf. {plot['panel']}"
        and row["source_id"] == SOURCE
        and row["track"] == "ss_expansion"
        and row["temperature_unit"] == "degC"
        and row["T_K"] == float(Decimal(t) + Decimal("273.15"))
        and row["value"] == value
        and row["unit"] == "ppm/K"
        and row["unit_SI"] == "1/K"
        and math.isclose(
            row["value_SI"], float(Decimal(value) * Decimal("1e-6")), rel_tol=1e-15
        )
        and row["statistic"] == "mean of heating cycles 2 and 3"
        and row["basis"] == "derived"
        and row["n"] == row["uncertainty"] == row["uncertainty_kind"] == ""
        and row["uncertainty_SI"] is None
        and row["hold_ids"] == ("" if mean else HOLD)
        and row["expansion_kind"]
        == ("secant" if mean else "instantaneous from strain slope")
        and row["reference_K"] == (293.15 if mean else None),
        uid,
    )
    row["flags"] += "|heating cycles 2 and 3|heating rate unknown|shared specimen"
    if not mean:
        row["flags"] += "|conflicting coefficient heading"
    history = {
        "sample_label": specimen,
        "table": table,
        "verification_plot": plot,
        "cycle_count": 3,
        "averaged_cycles": [2, 3],
        "excluded_cycles": [1],
        "first_cycle_exclusion": "Potential Cr precipitation, displacement of the specimen or creep.",
        "instrument": "DIL402C",
        "atmosphere": "argon",
        "temperature_sensor": "Thermocouple near the specimen",
        "displacement_sensor": "LVDT",
        "instrument_correction": "Alumina calibration for the heated instrument components",
        "direction": "heating",
        "heating_rate_K_per_min": None,
        "nominal_length_mm": [20, 22],
        "length_basis": "Initial length L0 for engineering strain ΔL/L0",
        "pretest_treatment": None,
        "temperature_role": "upper endpoint" if mean else "local setpoint",
        "definition": "(ΔL/L0)/(T - 20 °C)" if mean else "d(ΔL/L0)/dT, provisional",
        "secant_reference_degC": 20 if mean else None,
        "local_slope_points": None if mean else 5,
        "local_slope_spacing_K": None,
        "interpretation": (
            "Article §2.6 gives 293 K and 20 °C. The stated Celsius reference corresponds to 293.15 K."
            if mean
            else "Appendix B caption and derivative plots support a centered five-point least-squares slope. "
            "The table heading disagrees. No interval reference or raw point spacing is assigned."
        ),
    }
    return {
        "specimen_id": specimen,
        "method": "push_rod_dilatometry",
        "history": history,
        "support": [
            {"url": SUPPLEMENT, "sha256": DOCX, "locator": "Publisher supplement DOCX"},
            {"url": SUPPLEMENT, "sha256": table["sha256"], "locator": table["media"]},
            {"url": SUPPLEMENT, "sha256": plot["sha256"], "locator": plot["media"]},
        ],
        "transformations": [
            (
                "Retained reported cycle average. Converted ppm per °C interval to the numerically identical ppm/K. "
                "Figure markers are verification controls only."
            )
        ],
    }


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Unreviewed research snapshot")
    if raw is not None:
        verify_original(raw)
    (source,) = [s for s in tables["sources"] if s["source_id"] == SOURCE]
    require(
        source["sha256"] == DOCX
        and source["url"] == SUPPLEMENT
        and source["doi"] == CREDIT["doi"]
        and source["rights_url"] == LICENSE
        and "CC BY 4.0" in source["rights"],
        "Review expansion source and rights",
    )
    source["rights"] = "CC BY 4.0. " + CREDIT["license_basis"]
    selection = {key: [] for key in tables}
    selection["sources"] = [source]
    ids = {"sx-" + s for s in PLOTS}
    conditions = [r for r in tables["conditions"] if r["condition_id"] in ids]
    require(len(conditions) == len(ids) == 6, "Check sample labels")
    for c in conditions:
        cid = c["condition_id"]
        require(
            c["family"] == c["grade"] == c["material"] == "GRCop-" + cid.split("-")[1]
            and c["route"] == "LPBF"
            and c["orientation"] == "unknown"
            and c["state"] == "thermally cycled, prior treatment unknown"
            and c["form"] == "feature build plate coupon"
            and c["details"].startswith("GRCop-" + cid[3:] + "."),
            cid,
        )
    selection["conditions"] = conditions
    rows = [r for r in tables["observations"] if r["source_id"] == SOURCE]
    keys = {(r["condition_id"], r["property"], r["temperature"]) for r in rows}
    require(
        len(rows) == 192
        and keys
        == {(cid, p, str(t)) for cid in ids for p in ORDER for t in TEMPERATURES},
        "Check expansion sample, property and endpoint selection",
    )
    details = {checked_id(r): annotation(r) for r in rows}
    require(len(details) == 192, "Duplicate expansion row")
    selection["observations"] = rows
    (hold,) = [r for r in tables["holds"] if r["source_id"] == SOURCE]
    require(hold["rule"] == HOLD and hold["property"] == "alpha", "Review Appendix B")
    selection["holds"] = [hold]
    holds = [r for r in tables["row_holds"] if r["row_id"] in details]
    require(
        len(holds) == 96
        and {(r["row_id"], r["rule"]) for r in holds}
        == {(r["row_id"], HOLD) for r in rows if r["property"] == "alpha"},
        "Review expansion holds",
    )
    selection["row_holds"] = holds
    screening = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in details
    ]
    require(
        len(screening) == 192
        and {r["split_block"] for r in screening} == {"kt-bhandari"},
        "Check study group",
    )
    selection["screening"] = screening
    return {
        "credits": {SOURCE: CREDIT},
        "tables": selection,
        "row_details": details,
        "support": {},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw", type=Path, help="Directory containing ss_expansion/chen.docx"
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Restore the pinned pack after verification",
    )
    args = parser.parse_args()
    pack = build(args.database, args.raw)
    content = (
        json.dumps(pack, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)
        + "\n"
    ).encode()
    digest = sha256(content).hexdigest()
    print("Expansion SHA-256", digest)
    require(digest == EXPANSION_SHA256, "Review expansion digest before changing pin")
    target = OUT / "expansion.json"
    if args.write:
        require(not target.is_symlink(), "Cannot replace a symlink")
        target.write_bytes(content)
    require(
        target.read_bytes() == content, "Expansion pack differs from verified content"
    )
    print("Checked six LPBF coupons, 96 secant coefficients and 96 held local slopes")


if __name__ == "__main__":
    main()
