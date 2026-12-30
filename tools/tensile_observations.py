"""Release only the checked tensile measurements from four AM studies.

--raw checks local primary sources, independent of the historical index.
The Sonntag digest covers the transcription. Wiley did not supply PDF bytes.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import unicodedata
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_tensile"
sys.path[:0] = [str(OBS), str(OUT)]
from _pins import RESEARCH_SHA256
from _storage import checked_id, snapshot
from _tensile_pin import TENSILE_SHA256
from observations_pilot import LICENSE, require

GR = "gc-mahtabi"
NI = "ns-718-sonntag"
AL = "as-di"
CU = "lc-biffi"
AL_SD = "https://mdpi-res.com/d_attachment/metals/metals-13-00263/article_deploy/metals-13-00263-v2.pdf"
CR = "https://api.crossref.org/works/10.1002/adem.202302122"
DOCUMENTS = {
    GR: (
        "grcop/pmcaws.pdf",
        "60fc73f96b011bb99611e28f1901fd5264cd8363d4dbcadf4820ae96fbad79f9",
    ),
    CU: (
        "light_copper/cnr.pdf",
        "ab0ecb0a74fc46bd70387dede18e01b3c4282ec5ff29741aa8a8aae1c9e44f24",
    ),
    AL: (
        "al_service/di22.pdf",
        "52e0166dbc7589c8fbeb10109bbcf0a2430790a808616d82de5e754ef89bba40",
    ),
    AL_SD: (
        "al_service/difat.pdf",
        "cff13dc641c84ef718296d621b94ab297c9325871fc70dcd995d1b80358e9edd",
    ),
    CR: (
        "ni_service/cr.json",
        "e0b710e729b1865a620b9789bb74e760c6398f5b9f03a77dfefdeda9ebf30b3f",
    ),
    NI: (
        "tools/data/sonntag2024.json",
        "240ed64309ee813fd3f52950e099e9300fbbaaa22ff3bf8a18ed9bb1476c2934",
    ),
}
CREDITS = {
    GR: {
        "authors": "Mohammadbagher Mahtabi, Mojtaba Roshan, Gabriel Demeneghi, Paul Gradl, Wiktor Bednarczyk, Grzegorz Cios and Meysam Haghshenas",
        "doi": "10.1007/s11837-025-07787-0",
        "version": "JOM 77 (2025)",
        "locator": "Table II, p. 9979. Table I and Fig. 2 for context. Eq. 1 for the fit.",
        "changes": "Selected 12 group summaries, separated tensile and fitted results, converted units and flagged class-level discrepancies. Build linkage inferred from order and process.",
    },
    CU: {
        "authors": "Carlo Alberto Biffi, Jacopo Fiocchi, Stefano Boldrini and Ausonio Tuissi",
        "doi": "10.1007/s40516-023-00240-7",
        "version": "Lasers in Manufacturing and Materials Processing 11 (2024), 143–153",
        "locator": "Methods p. 146, tensile discussion p. 148 and Fig. 6, p. 149.",
        "changes": "Transcribed six room-temperature results, converted units and held both UTS values after checking the plotted curves.",
    },
    AL: {
        "authors": "Gianluca Di Egidio, Alessandro Morri and Lorella Ceschini",
        "doi": "10.37904/metal.2022.4433",
        "version": "METAL 2022, pp. 580–586",
        "locator": "Tables 1–2 and Fig. 1a–c, PDF pp. 2 and 4. Repeated in Metals (2023), Fig. 8.",
        "changes": "Selected the 200 °C labels only. Converted units. Digitized five approximate standard deviations from [Di Egidio, Ceschini, Morri and Zanni, Metals 13, 263 (2023), Fig. 8](https://doi.org/10.3390/met13020263), also CC BY 4.0. Counted the repeated series once.",
    },
    NI: {
        "authors": "Nadja Sonntag, Benjamin Piesker, Luis Alexander Ávila Calderón, Gunther Mohr, Birgit Rehmer, Leonardo Agudo Jácome, Kai Hilgenberg, Alexander Evans and Birgit Skrotzki",
        "doi": "10.1002/adem.202302122",
        "version": "Advanced Engineering Materials (2024), 2302122",
        "locator": "Table 5, PBF-LB/M specimens 11, 13, 17 and 20 only. Sections 2.1.1, 2.1.3 and 2.2.1.",
        "changes": "Transcribed the four printed LPBF rows from the publisher HTML, separated the specimens, converted units and preserved the limits on powder and bulk chemistry.",
        "sha256_basis": "Normalized transcription of four Wiley HTML Table 5 rows in tools/data/sonntag2024.json. No original article file digest.",
    },
}
# Transcription order follows Table II. Preserve every printed decimal.
# Number tested, YS ±, UTS ±, Hollomon exponent, E ±, elongation ±
GROUPS = [
    "12 195 6.89 356 1.93 0.218 97.2 4.00 42.17 2.33",
    "12 206 12.89 342 9.03 0.205 88.7 7.99 42.15 2.64",
    "12 194 12.68 342 15.79 0.185 92.5 13.10 40.64 3.87",
    "12 205 10.4 361 2.83 0.209 107.8 5.93 36.63 3.68",
    "12 207 10.07 330 31.23 0.201 117.6 16.20 19.83 10.41",
    "12 199 7.86 357 3.45 0.178 97.4 17.17 41.25 2.01",
    "12 199 14.13 347 9.38 0.199 100.5 18.82 39.46 6.26",
    "12 198 7.58 348 5.24 0.207 95.2 17.99 42.06 2.43",
    "12 261 10.00 443 9.03 0.197 117.4 7.93 36.35 2.58",
    "12 251 5.24 446 5.38 0.199 105.6 6.41 32.45 4.35",
    "4 166 3.84 299 3.18 0.292 130.0 8.21 38.76 2.25",
    "4 168 5.36 298 2.16 0.295 117.0 7.81 43.89 4.65",
]
CR_NB = [
    "3.29 2.95",
    "3.25 2.89",
    "3.31 3.08",
    "3.23 2.86",
    "3.22 2.82",
    "3.20 2.77",
    "3.16 2.75",
    "3.22 2.92",
    "6.48 5.77",
    "6.52 5.61",
    "3.13 2.9",
    "3.30 2.9",
]
SCALES = {
    "sigma_y": ("MPa", "Pa", 1e6),
    "sigma_uts": ("MPa", "Pa", 1e6),
    "E": ("GPa", "Pa", 1e9),
    "elongation": ("%", "1", 0.01),
    "reduction_area": ("%", "1", 0.01),
    "strain_hardening_exponent": ("1", "1", 1),
}
UTS_HOLD = "biffi-curve"
REASON = "The printed UTS and the peak of the corresponding engineering stress curve in Figure 6 disagree. Verify the test and aggregation before use."
# Six repeated error bars in the Metals paper. Center x, top and bottom y,
# y-axis height in px, full scale, approximate SD, reading allowance.
SPREADS = {
    ("t5", "sigma_y"): (330, 289, 305.5, 353, 400, "9", 3),
    ("t5", "sigma_uts"): (330, 329.5, 334.5, 351, 600, "", None),
    ("t5", "elongation"): (330, 289, 340.5, 355, 20, "1.5", 0.2),
    ("t6r", "sigma_y"): (583, 300.5, 320.5, 353, 400, "11", 3),
    ("t6r", "sigma_uts"): (584, 341.5, 354.5, 351, 600, "11", 4),
    ("t6r", "elongation"): (584, 180, 265.5, 355, 20, "2.4", 0.2),
}


def read_pinned(key, root):
    name, digest = DOCUMENTS[key]
    raw = (root / name).read_bytes()
    require(sha256(raw).hexdigest() == digest, f"Unexpected edition {name}")
    return raw


def credit(sid):
    return dict(
        {
            "license": "© the authors. CC BY 4.0",
            "license_url": LICENSE,
            "sha256_basis": "Original PDF identified in the source record",
        },
        **CREDITS[sid],
    )


def verify_row(
    row, expected, uncertainty, count, temperature, statistic, basis="measured"
):
    rid = checked_id(row)
    require(not row["hold_ids"], f"Check for additional holds on {rid}")
    prop = row["property"]
    source, unit, scale = SCALES[prop]
    require(
        (
            row["unit"],
            row["unit_SI"],
            row["value"],
            row["uncertainty"],
            row["n"],
            row["basis"],
            row["statistic"],
        )
        == (source, unit, expected, uncertainty, count, basis, statistic),
        f"Check printed result {rid}",
    )
    require(
        row["temperature"] == temperature
        and row["temperature_unit"] == ("degC" if temperature != "RT" else ""),
        rid,
    )
    require(
        row["T_K"]
        == (
            None
            if temperature == "RT"
            else float(Decimal(temperature) + Decimal("273.15"))
        ),
        rid,
    )
    require(math.isclose(row["value_SI"], float(expected) * scale, rel_tol=1e-13), rid)
    if uncertainty:
        require(
            math.isclose(
                row["uncertainty_SI"], float(uncertainty) * scale, rel_tol=1e-13
            )
            and float(uncertainty) > 0
            and row["uncertainty_kind"],
            rid,
        )
    else:
        require(row["uncertainty_SI"] is None and not row["uncertainty_kind"], rid)
    return rid


def grcop(index, conditions):
    for i, line in enumerate(GROUPS, 1):
        n, ys, dy, uts, du, exponent, e, de, elong, da = line.split()
        cid = f"gc-mahtabi-s{i}"
        c = conditions[cid]
        cr, nb = CR_NB[i - 1].split()
        require(
            c["family"] == ("GRCop-84" if i in (9, 10) else "GRCop-42")
            and c["route"] == ("LPBF" if i <= 10 else "DED")
            and f"Build {i}, {cr} wt% Cr and {nb} wt% Nb" in c["details"]
            and c["state"] == "unknown"
            and "upward" in c["orientation"],
            f"Review Mahtabi class and orientation {cid}",
        )
        if i > 10:
            require(c["details"].startswith("LP-DED"), cid)
            c["route"] = "LP-DED"
        c["details"] = c["details"].replace(
            f"Build {i},",
            f"Table I build {i} (link to S{i} inferred by order and process),",
        )
        for key, num, delta in (
            ("sigma_y", ys, dy),
            ("sigma_uts", uts, du),
            ("E", e, de),
            ("elongation", elong, da),
            ("strain_hardening_exponent", exponent, ""),
        ):
            row = index.pop((cid, key, f"Table II, p. 9979, S{i}"))
            fit = key == "strain_hardening_exponent"
            rid = verify_row(
                row,
                num,
                delta,
                n,
                "RT",
                "reported group value" if fit else "group summary",
                "fit" if fit else "measured",
            )
            hist = {
                "group_id": f"S{i}",
                "group_size": int(n),
                "yield_offset_pct": 0.2,
                "temperature": "Room temperature, numerical value unspecified",
                "pooled_results": "Excluded. The text's LPBF GRCop-42 elongation and exponent do not match the average of the eight equal-sized printed groups.",
                "chemistry_link": "Build-to-group correspondence inferred by order and process. Individual coupon chemistry unverified.",
            }
            if fit:
                hist.update(
                    fit="Equation 1, Hollomon true stress vs true strain",
                    fit_scope="Fit window and specimen count for this fit are unspecified. The reported count applies to the group.",
                )
                row["flags"] = row["flags"].replace(
                    "reference value", "fit, not a direct measurement"
                )
            else:
                require(
                    row["uncertainty_kind"] == "reported ±, statistic unspecified", rid
                )
            yield (
                row,
                {
                    "method": "hollomon_fit" if fit else "uniaxial_tensile",
                    "history": hist,
                },
            )


def inconel(index, conditions):
    control = json.loads(read_pinned(NI, ROOT))
    cid = "ns-718-sonntag-z"
    c = conditions[cid]
    require(
        c["family"] == "IN718"
        and c["route"] == "LPBF"
        and c["orientation"] == "vertical, load parallel to build",
        cid,
    )
    require(
        [r[:2] for r in control]
        == [["11", "20"], ["13", "20"], ["17", "650"], ["20", "650"]],
        "Unexpected Sonntag specimens",
    )
    for specimen, t, *values in control:
        label = "PBF-LB/M " + specimen
        keys = ("E", "sigma_y", "sigma_uts", "elongation", "reduction_area")
        for key, num in zip(keys, values, strict=True):
            row = index.pop((cid, key, "Table 5, " + label))
            rid = verify_row(row, num, "", "1", t, "individual")
            require("file unverified" in row["flags"], rid)
            history = {
                "specimen": label,
                "tensile_tests_at_temperature": 2,
                "yield_offset_pct": 0.2,
                "gauge_length_mm": 25 if t == "20" else 21,
                "powder": "Reported 10–45 µm range conflicts with d90 of 57.07 µm.",
                "chemistry": "Nominal powder Nb 5.19 mass% and bulk Nb 4.38 mass% differ. Study grade only.",
                "temperature_basis": "Numeric Table 5 setpoint. The separate REF specimens are excluded.",
            }
            if key == "E":
                history["elastic_definition"] = (
                    "m_E, slope of stress vs percentage extension in the elastic region."
                )
            if key == "sigma_y" and t == "20":
                history["comparison"] = (
                    "Both 20 °C PBF proof strengths coincide with the two REF values as printed."
                )
            yield (
                row,
                {
                    "method": "tensile_elastic_slope"
                    if key == "E"
                    else "uniaxial_tensile",
                    "specimen_id": label,
                    "history": history,
                },
            )


def copper(index, conditions):
    for state, values, peak in (
        ("ab", ("167", "230", "31"), 243),
        ("ht", ("141", "265", "22"), 260),
    ):
        cid = "lc-biffi-" + state
        c = conditions[cid]
        require(
            c["family"] == "CuCrZr"
            and c["route"] == "LPBF"
            and c["orientation"] == "XY"
            and (
                c["state"] == "as-built"
                if state == "ab"
                else "580 °C for 5 h" in c["state"]
            ),
            cid,
        )
        for key, num in zip(
            ("sigma_y", "sigma_uts", "elongation"), values, strict=True
        ):
            row = index.pop((cid, key, "Results p. 148, paragraph on Fig. 6"))
            verify_row(row, num, "", "", "RT", "reported")
            hist = {
                "strain_rate_per_s": 0.00033,
                "sample_count": "Three samples per state discussed across tests. Tensile sample count and aggregation unspecified.",
                "yield_definition": "Offset unspecified.",
                "process_limit": "The reported 440 W and 500 mm/s selection concerns microstructure and thermal testing.",
            }
            if key == "sigma_uts":
                row["hold_ids"] = UTS_HOLD
                row["flags"] += "|specific hold"
                hist.update(
                    figure_6_peak_approx_MPa=peak,
                    comparison="One plotted curve. Relationship to the printed tensile value unconfirmed.",
                )
            yield row, {"method": "uniaxial_tensile", "history": hist}


def aluminum(index, conditions):
    for state, values in (
        ("t5", ("144", "160", "6.2")),
        ("t6r", ("129", "133", "11.4")),
    ):
        cid = "as-di-" + state
        c = conditions[cid]
        require(
            c["family"] == "AlSi10Mg"
            and c["route"] == "LPBF"
            and c["orientation"] == "unknown"
            and c["state"].startswith(state.upper() + " "),
            cid,
        )
        for key, num, panel in zip(
            ("sigma_y", "sigma_uts", "elongation"), values, "abc", strict=True
        ):
            row = index.pop(
                (cid, key, f"Fig. 1{panel} PDF p. 4, {state.upper()}-200 label")
            )
            x, a, b, height, full, sd, tolerance = SPREADS[state, key]
            rid = verify_row(row, num, sd, "", "200", "mean, at least 4 tests")
            hist = {
                "published_label": state.upper() + "-200",
                "min_tests": 4,
                "temperature_tolerance_degC": 5,
                "ramp_minutes": 30,
                "hold_minutes": 30,
                "strain_rate_per_s": 0.0033,
                "yield_definition": "Offset unspecified.",
                "spread_source": "10.3390/met13020263, Figure 8" + panel,
                "repeat": "Same results as METAL 2022 Figure 1. Counted once.",
            }
            if sd:
                reading = (b - a) * full / (2 * height)
                require(
                    "approximate figure read-off" in row["uncertainty_kind"]
                    and abs(reading - float(sd)) < tolerance,
                    rid,
                )
                hist.update(
                    error_bar_x_px=x,
                    top_px=a,
                    bottom_px=b,
                    scale_height_px=height,
                    scale_max=full,
                    reading_allowance=tolerance,
                    reading_unit="percentage points" if key == "elongation" else "MPa",
                    spread_definition="Approximate standard deviation digitized from the later figure. The reading allowance applies only to the digitization.",
                )
                row["flags"] += "|digitized spread"
            else:
                require(state == "t5" and key == "sigma_uts", rid)
                hist["spread_definition"] = "Error bar too short for a reliable SD."
            yield row, {"method": "uniaxial_tensile", "history": hist}


def build(database):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Unexpected research snapshot")
    data = {k: [] for k in tables}
    support = {}
    for s in tables["sources"]:
        sid = s["source_id"]
        if sid not in CREDITS:
            continue
        require(s["doi"] == CREDITS[sid]["doi"] and "4.0" in s["rights"], sid)
        if sid == NI:
            require(not s["sha256"], sid)
            s.update(sha256=DOCUMENTS[sid][1], notes=CREDITS[sid]["sha256_basis"])
        require(s["sha256"] == DOCUMENTS[sid][1], sid)
        data["sources"].append(s)
        support[sid] = [
            {
                "url": s["url"],
                "locator": credit(sid)["sha256_basis"],
                "sha256": s["sha256"],
            }
        ]
    support[AL].append(
        {
            "url": AL_SD,
            "locator": "Metals 2023, Figure 8. Repeated means and approximate SDs.",
            "sha256": DOCUMENTS[AL_SD][1],
        }
    )
    support[NI].append(
        {
            "url": CR,
            "locator": "Crossref, version of record license effective 2024-04-17.",
            "sha256": DOCUMENTS[CR][1],
        }
    )
    selected = [
        r
        for r in tables["observations"]
        if r["source_id"] in CREDITS and r["property"] in SCALES
    ]
    index = {(r["condition_id"], r["property"], r["locator"]): r for r in selected}
    require(
        len(index) == len(selected) == 92
        and Counter(r["source_id"] for r in selected) == {GR: 60, CU: 6, AL: 6, NI: 20},
        "Review selected rows",
    )
    ids = {r["condition_id"] for r in selected}
    conditions = {
        r["condition_id"]: r for r in tables["conditions"] if r["condition_id"] in ids
    }
    data["conditions"] = list(conditions.values())
    details = {}
    for check in (grcop, copper, aluminum, inconel):
        for row, meta in check(index, conditions):
            uid = checked_id(row)
            details[uid] = meta
            data["observations"].append(row)
            if row["hold_ids"]:
                data["row_holds"].append({"row_id": uid, "rule": row["hold_ids"]})
    data["holds"] = [{"rule": UTS_HOLD, "reason": REASON}]
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in details
    ]
    require(
        not index
        and len(data["row_holds"]) == 2
        and len(details) == len(data["screening"]) == 92
        and len(conditions) == 17
        and len(data["sources"]) == 4,
        "Check AM tensile coverage",
    )
    return {
        "tables": data,
        "row_details": details,
        "support": support,
        "credits": {s: credit(s) for s in CREDITS},
    }


def _page(pdf, number):
    return " ".join(unicodedata.normalize("NFKC", pdf[number - 1].get_text()).split())


def _pixels(pdf, page, obj):
    import numpy as np
    import pymupdf

    require(obj in {i[0] for i in pdf[page - 1].get_images()}, "Check plot object")
    a = pymupdf.Pixmap(pdf, obj)
    require(a.n == 3, "Check image channels")
    return np.frombuffer(a.samples, dtype=np.uint8).reshape(a.height, a.width, a.n)


def verify_grcop(pdf):
    protocol = _page(pdf, 4)
    table = _page(pdf, 7)
    require(
        "Attribution 4.0 International License" in _page(pdf, 15)
        and "ASTM E8" in protocol
        and "room temperature" in protocol
        and "0.2% offset" in protocol
        and "0.01 in/min" in protocol,
        "Review GRCop rights and protocol",
    )
    require(
        "YS (MPa) UTS (MPa) n E (GPa) Elongation (%)" in table, "Check Table II headers"
    )
    for j, (group, chem) in enumerate(zip(GROUPS, CR_NB, strict=True), 1):
        n, y, sy, u, su, ex, e, se, a, sa = group.split()
        require(f"{j} Balance {chem} " in protocol, f"Check Table I build {j}")
        require(
            f"S{j} {n} {y} ± {sy} {u} ± {su} {ex} {e} ± {se} {a} ± {sa} " in table,
            f"Check Table II group {j}",
        )
    # These discrepancies are documented. The class summaries are excluded.
    require(
        "37.4 ± 7.9%" in table and "0.198 ± 0.012" in table, "Check pooled summaries"
    )
    for col, mean in ((8, "38.02375"), (5, "0.20025")):
        require(
            sum(Decimal(r.split()[col]) for r in GROUPS[:8]) / 8 == Decimal(mean),
            "Recheck LPBF-42 class discrepancy",
        )


def verify_copper(pdf):
    import numpy as np

    method, report = _page(pdf, 4), _page(pdf, 6)
    require(
        "Attribution 4.0 International License" in _page(pdf, 10)
        and "room temperature" in method
        and "xy plane" in method
        and all(
            x in report
            for x in (
                "failure (31%)",
                "230 MPa",
                "down to 22%",
                "265 MPa",
                "167 and 141 MPa",
            )
        ),
        "Check CuCrZr printed result",
    )
    rgb = _pixels(pdf, 7, 110)
    require(rgb.shape == (679, 922, 3), "Check Fig. 6 size")
    dark = rgb.max(axis=2) < 95
    blue = (rgb[:, :, 2] > 154) & (rgb[:, :, :2].max(axis=2) < 103)
    # Locate the 0 and 400 MPa axes away from the strain ticks.
    require(
        all(dark[y, 170:890].mean() > 0.95 for y in (14, 573)),
        "Check vertical calibration",
    )
    for band, x0, x1, peak, text in (
        (dark, 608, 653, 243, 230),
        (blue, 440, 513, 260, 265),
    ):
        # A column median estimates the center of a thick line. Limit
        # extraction to the flat crest, away from the labels and crossing at x=602.
        medians = [
            np.median(np.flatnonzero(band[202:255, x])) + 202
            for x in range(x0, x1)
            if band[202:255, x].any()
        ]
        require(len(medians) == x1 - x0, "Incomplete CuCrZr curve")
        observed = (573 - np.median(medians)) * 400 / 559
        require(
            abs(observed - peak) < 1 and abs(observed - text) > 4,
            "Check Fig. 6 mismatch",
        )


def verify_aluminum(paper, spread):
    import numpy as np

    method = _page(paper, 2)
    require(
        "200 ± 5 °C" in method
        and "at least four samples" in method
        and "T5-200 and T6R-200" in _page(paper, 4)
        and "Creative Commons Attribution" in _page(spread, 1)
        and "T-bars represent the standard deviation" in _page(spread, 9),
        "Verify repeated tensile series",
    )
    for i, (prop, base, full, abscissa, values) in enumerate(
        (
            ("sigma_y", 425, 400, (158, 264), (144, 129)),
            ("sigma_uts", 426, 600, (160, 261), (160, 133)),
            ("elongation", 425, 20, (155, 261), (6.2, 11.4)),
        )
    ):
        primary = _pixels(paper, 4, 45 + i)
        repeat = _pixels(spread, 9, 440 + i)
        require(
            primary.shape == (283, 324, 3) and repeat.shape == (511, 714, 3),
            "Check AlSi10Mg chart size",
        )
        for state, x0, mean in zip(("t5", "t6r"), abscissa, values, strict=True):
            x, a, b, height, max_scale, sd, tolerance = SPREADS[state, prop]
            require(
                max_scale == full and (bool(sd) == (tolerance is not None)),
                "Check error-bar scale",
            )
            # The first plot has 600 MPa vertical scales for both strengths.
            # The repeat uses a 400 MPa scale for the yield plot.
            for rgb, center, zero, span, maximum in (
                (primary, x0, 223, 169, 20 if i == 2 else 600),
                (repeat, x, base, height, full),
            ):
                dark = rgb[:zero, center - 5 : center + 6].max(axis=2) < 105
                marks = np.flatnonzero(dark.sum(axis=1) > 7)
                require(
                    abs(marks - (zero - span * mean / maximum)).min() < 2.2,
                    "Check tensile bar height",
                )
                if rgb is repeat:
                    require(
                        abs(marks - a).min() < 1 and abs(marks - b).min() < 1,
                        "Check spread caps",
                    )
                    require(
                        abs((a + b) / 2 - (zero - span * mean / maximum)) < 2,
                        "Check error-bar midpoint",
                    )


def verify_sources(raw):
    import pymupdf

    for key, check in ((GR, verify_grcop), (CU, verify_copper)):
        with pymupdf.open(stream=read_pinned(key, raw), filetype="pdf") as pdf:
            check(pdf)
    with (
        pymupdf.open(stream=read_pinned(AL, raw), filetype="pdf") as pdf,
        pymupdf.open(stream=read_pinned(AL_SD, raw), filetype="pdf") as spread,
    ):
        verify_aluminum(pdf, spread)
    meta = json.loads(read_pinned(CR, raw))["message"]
    (terms,) = meta["license"]
    require(
        meta["DOI"] == CREDITS[NI]["doi"]
        and terms["content-version"] == "vor"
        and terms["URL"].replace("http://", "https://") == LICENSE
        and terms["start"]["date-parts"] == [[2024, 4, 17]],
        "Check IN718 license",
    )
    print(
        "Checked Table II, tensile protocols, repeated error bars, Fig. 6 discrepancies and the Wiley license metadata"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw", type=Path, help="Verify pinned local PDFs and the Crossref metadata."
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    pack = build(args.database)
    if args.raw:
        verify_sources(args.raw)
    blob = (
        json.dumps(pack, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode()
    digest = sha256(blob).hexdigest()
    print("Tensile SHA-256", digest)
    require(
        digest == TENSILE_SHA256, "Review edited data before changing the tensile pin"
    )
    target = OUT / "tensile.json"
    if args.write:
        target.write_bytes(blob)
    require(target.read_bytes() == blob, "Review packaged tensile data")
    print(
        "Verified four studies, 17 conditions and 92 observations including two held engineering strengths"
    )


if __name__ == "__main__":
    main()
