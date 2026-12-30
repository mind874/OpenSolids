"""Verify AlSi10Mg and A6061-RAM2 tables in two IOP proceedings papers offline.

The default check uses a pinned database. --raw independently checks archived
publisher PDF cells, units, author credits, methods and Creative Commons notices.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_cryogenic"
sys.path[:0] = [str(OBS), str(OUT)]
from _cryogenic_pin import CRYOGENIC_SHA256
from _pins import RESEARCH_SHA256
from _storage import checked_id, snapshot

ADAMS, SHENTON = "aa-adams", "aa-shenton"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
PDFS = {
    ADAMS: (
        "adams.pdf",
        "b18dad6ce256b06ca619bec11559e2b37fefe0f53dfbce7f10765b8c9b88284d",
    ),
    SHENTON: (
        "shenton.pdf",
        "77f3500273b728812ec7f443abe041b621946f3fd1d92dbef48e4b3973560f7d",
    ),
}
COMMON = {
    "license": "CC BY 4.0",
    "license_url": LICENSE,
    "sha256_basis": "Archived IOP PDF including its variable cover stamp.",
}
CREDITS = {
    ADAMS: {
        **COMMON,
        "authors": "R Adams, G Rinauro, J Leachman",
        "version": "IOP Conference Series: Materials Science and Engineering 1302 (2024) 012006",
        "doi": "10.1088/1757-899X/1302/1/012006",
        "locator": "Table 1 p. 2 and both blocks of Table 4 p. 5. Methods pp. 3–4.",
        "changes": "OpenSolids, 2026-12-29 (AlSi10Mg) and 2026-12-30 (A6061-RAM2). Paired individual values by material, orientation and sample column, assigned local IDs, converted to Pa and added method limitations.",
    },
    SHENTON: {
        **COMMON,
        "authors": "M Shenton, L Reising, J Leachman",
        "version": "IOP Conference Series: Materials Science and Engineering 1301 (2024) 012171",
        "doi": "10.1088/1757-899X/1301/1/012171",
        "locator": "Tables 2–3 pp. 6–7. Geometry and method pp. 2–6.",
        "changes": "OpenSolids, 2026-12-29 (AlSi10Mg) and 2026-12-30 (Al6061-RAM2). Separated axial strain from fitted conductivity and added holds for geometry, conflicting directional order and a disputed 20 K value. No fits recomputed.",
    },
}
# Table 4, individual sample columns 1–5, mean, SD and standard error.
TENSION = {
    ("ram", "XY", "sigma_uts"): ("532 627 564 552 564", "568 36 16"),
    ("ram", "ZX", "sigma_uts"): ("604 615 398 482 483", "516 92 41"),
    ("ram", "XY", "E"): ("76.1 76.1 73.8 76.9 77.7", "76.1 1.46 0.65"),
    ("ram", "ZX", "E"): ("78.7 71.9 87.5 78.0 73.0", "77.8 6.18 2.76"),
    ("si", "XY", "sigma_uts"): ("459 531 499 414 511", "483 47 21"),
    ("si", "ZX", "sigma_uts"): ("449 457 465 511 678", "512 96 43"),
    ("si", "XY", "E"): ("73.4 70.6 90.3 61.3 72.0", "73.5 10.51 4.70"),
    ("si", "ZX", "E"): ("59.4 65.0 62.9 60.7 77.8", "65.1 7.39 3.30"),
}
# Shenton Tables 2 and 3. The row order in Table 2 matches the k columns.
STRAIN = {
    ("si", "z"): "-0.00424",
    ("si", "xy"): "-0.00407",
    ("ram", "z"): "-0.00462",
    ("ram", "xy"): "-0.00475",
}
# Mean K, fitted k in W/(m K) for AlSi10Mg z/xy and Al6061-RAM2 z/xy.
SLOPES = (
    (20, "98.9", "61.0", "8.0", "7.5"),
    (40, "160.5", "83.4", "14.1", "12.9"),
    (60, "176.7", "102.8", "16.6", "16.4"),
    (80, "170.0", "111.9", "18.2", "18.7"),
    (100, "110.5", "118.1", "22.1", "21.4"),
)
UNITS = {
    "E": ("GPa", "Pa", 1e9),
    "sigma_uts": ("MPa", "Pa", 1e6),
    "eps_th": ("1", "1", 1),
    "k": ("W/(m*K)", "W/(m*K)", 1),
}
CONDITIONS = {
    f"{sid}-{alloy}-{axis}": (family, grade, orientation)
    for sid, axis, orientation in (
        (ADAMS, "xy", "XY in layer"),
        (ADAMS, "zx", "ZX perpendicular to layer"),
        (SHENTON, "xy", "xy print orientation"),
        (SHENTON, "z", "z print orientation"),
    )
    for alloy, family, grade in (
        ("si", "AlSi10Mg", "AlSi10Mg"),
        ("ram", "Al6061-modified", "A6061-RAM2" if sid == ADAMS else "Al6061-RAM2"),
    )
}
GEOMETRY = {
    "rule": "shenton-geometry",
    "source_id": SHENTON,
    "condition_id": "",
    "property": "k",
    "temperature": "",
    "locator_contains": "",
    "reason": "The stated radii and length give an axial-to-radial resistance ratio of 24.17, versus about 96 in §2.2. Verify the actual area and sensor spacing before using these slopes.",
}
RAM_ORDER = {
    **GEOMETRY,
    "rule": "shenton-ram-order",
    "temperature": "80",
    "locator_contains": "Al6061-RAM2",
    "reason": "At 80 K Table 3 gives 18.2 for z and 18.7 for xy in W/(m·K), reversing the order stated in §4.1. Verify both assignments.",
}
RAM_CONFLICT = {
    **GEOMETRY,
    "rule": "shenton-ram-20k",
    "condition_id": "aa-shenton-ram-z",
    "temperature": "20",
    "reason": "For RAM2 z at 20 K, Table 3 gives 8.0 W/(m·K) while §4.1 gives 7.9. Resolve the discrepancy before use.",
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check_pdf(folder, source):
    import pymupdf

    sid = source["source_id"]
    filename, digest = PDFS[sid]
    data = (folder / filename).read_bytes()
    require(
        sha256(data).hexdigest() == digest,
        f"Review changed PDF or cover stamp for {filename}",
    )
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        pages = {p.number + 1: " ".join(p.get_text().split()) for p in doc}
        require(
            len(pages) == 9
            and all(
                x in pages[2]
                for x in (
                    source["title"],
                    source["doi"],
                    "Creative Commons Attribution 4.0 licence",
                    "IOP Publishing Ltd",
                    *CREDITS[sid]["authors"].split(", "),
                )
            ),
            f"Review the edition and rights in {filename}",
        )

        def line(page, y, left=0, right=540):
            # Select words by top-left coordinates, in PDF points from the top.
            cells = sorted(
                (x, text)
                for x, top, _, _, text, *_ in doc[page - 1].get_text("words")
                if abs(y - top) < 2 and left <= x < right
            )
            return " ".join(text for _, text in cells)

        if sid == ADAMS:
            require(
                line(3, 519) == "AlSi10Mg XY 20K 5"
                and line(3, 531) == "AlSi10Mg ZX 20K 5"
                and line(3, 543) == "A6061-RAM2 XY 20K 5"
                and line(3, 556) == "A6061-RAM2 ZX 20K 5"
                and line(6, 498) == "A6061-RAM2"
                and line(6, 523, 180, 350) == "1 2 3 4 5"
                and line(6, 607) == "AlSi10Mg"
                and line(6, 632, 180, 350) == "1 2 3 4 5",
                "Check the Adams table selection",
            )
            for y, ((alloy, direction, prop), (samples, summary)) in zip(
                (536, 554, 571, 589, 645, 662, 680, 697), TENSION.items(), strict=True
            ):
                title = "E (GPa)" if prop == "E" else "UTS (MPa)"
                require(
                    alloy == ("ram" if y < 607 else "si")
                    and line(6, y, 65, 350) == f"{title} {direction} {samples}"
                    and line(6, y, 350, 380) + " " + line(6, y, 420) == summary,
                    (filename, y),
                )
            anchors = {
                3: ("ZX", "perpendicular"),
                4: ("0.016 mm/s", "least squares", "D638", "type V"),
                5: (
                    "shunt calibrated",
                    "third",
                    "overnight at 20 K",
                    "liquid hydrogen",
                    "± 1.5%",
                    "7.6%",
                ),
                6: ("3.0%", "Table 4.", "20K."),
            }
        else:
            require(line(7, 174, 400) == "ΔL/L", "Check Shenton Table 2")
            for y, ((alloy, direction), strain) in zip(
                (188, 201, 214, 228), STRAIN.items(), strict=True
            ):
                # Table 2 omits the hyphen retained in Table 3 and the ledger.
                label = "Al6061RAM2" if alloy == "ram" else "AlSi10Mg"
                require(line(7, y) == f"{label}-{direction} {strain}", (filename, y))
            require(
                line(8, 152, 90, 180) == "Temperature (K)"
                and line(8, 161, 175)
                == "AlSi10Mg-z AlSi10Mg-xy Al6061-RAM2-z Al6061-RAM2-xy"
                and "𝐖" in line(8, 142)
                and "𝐦∗𝐊" in line(8, 145),
                "Check Table 3 units",
            )
            for y, cells in zip((174, 187, 201, 214, 227), SLOPES, strict=True):
                require(line(8, y, 95) == " ".join(map(str, cells)), (filename, y))
            anchors = {
                2: ("20%", "5-10%"),
                3: ("(2a)", "outer radius"),
                4: ("(2c)", "0.127", "0.03 m", "0.00635 m", "approximately 96"),
                5: ("10-40", "0.010 K"),
                6: ("1050", "0.01 K", "E228-22", "293K to 77K"),
                7: (
                    "3 known heat loads",
                    "linear regression",
                    "Al-RAM2-z composite at 20 K",
                    "thermal conductivity value equal to 7.9 Watts per meter Kelvin",
                    "z-print orientation consistently had a higher thermal conductivity than the xy-print orientation",
                    "(5)",
                ),
            }
        for page, terms in anchors.items():
            require(all(t in pages[page] for t in terms), (filename, page))


def check_summaries():
    # Allow for rounding of the printed individual readings and summaries.
    for (_, _, prop), (samples, summary) in TENSION.items():
        values = list(map(float, samples.split()))
        sd = statistics.stdev(values)
        computed = (statistics.mean(values), sd, sd / math.sqrt(len(values)))
        limits = (0.1, 0.06, 0.04) if prop == "E" else (0.5, 0.5, 0.5)
        for actual, printed, limit in zip(
            computed, map(float, summary.split()), limits, strict=True
        ):
            require(abs(actual - printed) <= limit, (prop, actual, printed))
    # Eqs. 2a–c, annular cross-section. The discrepancy motivates a hold.
    ratio = 2 * 127**2 / ((30**2 - 6.35**2) * math.log(30 / 6.35))
    require(
        round(ratio, 2) == 24.17
        and [t for t, z, xy, _, _ in SLOPES if float(z) < float(xy)] == [100]
        and [t for t, _, _, z, xy in SLOPES if float(z) < float(xy)] == [80]
        and SLOPES[0][3] == "8.0",
        "Review Shenton geometry and print direction",
    )


def controls():
    """Yield exact joins. Paper page numbers exclude the publisher cover."""
    for (alloy, direction, prop), (samples, _) in TENSION.items():
        cid = f"aa-adams-{alloy}-{direction.lower()}"
        grade = CONDITIONS[cid][1]
        for col, text in enumerate(samples.split(), 1):
            yield (
                cid,
                prop,
                20,
                f"Table 4, p. 5, {grade}, {direction}, sample {col}",
                text,
                col,
            )
    for i, ((alloy, direction), strain) in enumerate(STRAIN.items(), 1):
        cid = f"aa-shenton-{alloy}-{direction}"
        grade = CONDITIONS[cid][1]
        yield (
            cid,
            "eps_th",
            77,
            f"Table 2, p. 6, {grade}-{direction}",
            strain,
            None,
        )
        for values in SLOPES:
            yield (
                cid,
                "k",
                values[0],
                f"Table 3, p. 7, {grade}-{direction}",
                values[i],
                None,
            )


def annotate(row, text, col):
    sid, cid, prop = row["source_id"], row["condition_id"], row["property"]
    unit, si, factor = UNITS[prop]
    slope = prop == "k"
    adams = sid == ADAMS
    ram = CONDITIONS[cid][0] == "Al6061-modified"
    require(
        sid == (ADAMS if col else SHENTON)
        and cid.startswith(sid + "-")
        and row["unit"] == unit
        and row["unit_SI"] == si
        and row["value"] == text
        and math.isclose(row["value_SI"], float(text) * factor, rel_tol=1e-14)
        and row["temperature_unit"] == "K"
        and row["temperature"] == str(int(row["T_K"]))
        and row["n"] == ("1" if adams else "")
        and row["uncertainty"] == row["uncertainty_kind"] == ""
        and row["uncertainty_SI"] is None
        and row["basis"] == ("fit" if slope else "measured")
        and row["statistic"]
        == (
            "individual specimen"
            if adams
            else "slope at mean temperature"
            if slope
            else "reported value"
        )
        and row["reference_K"] == (293 if prop == "eps_th" else None)
        and row["expansion_kind"] == ("axial strain" if prop == "eps_th" else ""),
        row["row_id"],
    )
    reverse = slope and not ram and row["T_K"] == 100
    flags = ["state partly unknown", "route unknown"]
    if ram:
        flags.append("identity scope")
    old = (
        (["specific hold"] if reverse else [])
        + (["reference value"] if slope else [])
        + flags
    )
    require(
        row["hold_ids"] == ("shenton-order" if reverse else "")
        and row["flags"] == "|".join(old),
        "Review original hold or flags",
    )
    history = {"metal_process": "unspecified", "post_build_treatment": "unknown"}
    if ram:
        history["material_limit"] = (
            "Modified 6061, RAM2. No lot analysis or link to any specific treatment or conventional 6061."
        )
    if adams:
        direction = cid.rsplit("-", 1)[1].upper()
        prefix = "Adams-RAM2" if ram else "Adams"
        uid = f"{prefix}-{direction}-{col}"
        history.update(
            table=4,
            pdf_page=6,
            sample_column=col,
            print_direction=direction,
            specimen_id_basis="OpenSolids label from the Adams Table 4 material, direction and sample column. Pair the two properties once.",
            temperature_role="test",
            medium="liquid hydrogen",
            equilibration="overnight",
            geometry="ASTM D638 Type V with modified grips",
            speed_mm_per_s=0.016,
            strain_method="Longitudinal gauge with companion compensation and three shunt calibrations.",
            strain_limit_pct=1.5,
            elongation_available=False,
            validation="On a separate reference material at 20 K the authors report deviations of 7.6% for UTS and 3.0% for E. Neither is a per-test uncertainty.",
        )
        if prop == "E":
            history["modulus_method"] = (
                "Least squares from gauge strain. The fit interval is unspecified."
            )
            if direction == "ZX" and not ram:
                history["rounding_note"] = (
                    "The five printed values average 65.16 GPa. The reported mean is 65.1 GPa."
                )
        return {
            "method": "uniaxial_tensile",
            "specimen_id": uid,
            "history": history,
            "transformations": [
                "Kept each specimen column individually and assigned a study-specific pairing key."
            ],
        }
    history.update(
        print_direction=cid.rsplit("-", 1)[1],
        identity_limit="No numbered specimen or independent replication count supplied.",
    )
    if not slope:
        if ram:
            history["table_label"] = "Al6061RAM2-" + history["print_direction"]
        history.update(
            table=2,
            pdf_page=7,
            temperature_role="cold endpoint",
            reference_K=293,
            medium="liquid nitrogen",
            method="Quartz rod dilatometry, ASTM E228-22 as reported.",
        )
        return {
            "method": "axial_dilatometry",
            "history": history,
            "transformations": [
                "Retained signed axial ΔL/L for cooling from 293 K to 77 K. No coefficient inferred."
            ],
        }

    # 'reference value' in the historical index denotes a fit. It must not
    # suggest eligibility for reference evaluation in the distributed pack.
    row["flags"] = "|".join(["specific hold", "fitted slope", *flags])
    holds = [GEOMETRY["rule"]]
    if reverse:
        holds.append("shenton-order")
    if ram and row["T_K"] == 80:
        holds.append(RAM_ORDER["rule"])
    if cid == "aa-shenton-ram-z" and row["T_K"] == 20:
        holds.append(RAM_CONFLICT["rule"])
        history["section_4_1_k_W_per_m_K"] = 7.9
    row["hold_ids"] = "|".join(holds)
    history.update(
        table=3,
        pdf_page=8,
        temperature_role="mean temperature of the conductivity fit",
        heat_loads_per_fit=3,
        sensors=2,
        sensor_accuracy_K=0.01,
        sensor_note="Cernox model identifiers in §3.2 and Table 1 differ. Accuracy refers to the sensors.",
        fit="Slope of qL/A versus ΔT. The authors use 293 to 77 K contraction to adjust geometry across the series.",
        validation="Preliminary. The abstract reports a 20% validation difference and 5–10% system uncertainty. No individual uncertainty assigned.",
        geometry_review="Printed dimensions fail the resistance ratio check. No area or conductivity correction applied.",
        ledger_flags=old,
    )
    return {
        "method": "axial_heat_flow_regression",
        "history": history,
        "transformations": [
            "Kept published fitted slopes. Replaced the ledger's generic reference flag with a fit label and added a geometry hold."
        ],
    }


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Check changed evidence snapshot")
    data = {k: [] for k in tables}
    support = {}
    for source in tables["sources"]:
        sid = source["source_id"]
        if sid not in CREDITS:
            continue
        credit = CREDITS[sid]
        require(
            source["doi"] == credit["doi"]
            and source["sha256"] == PDFS[sid][1]
            and source["url"]
            == "https://iopscience.iop.org/article/" + source["doi"] + "/pdf"
            and source["rights"].startswith("CC BY 4.0."),
            sid,
        )
        if raw is not None:
            check_pdf(raw / "am6061", source)
        source.update(rights=credit["license"], rights_url=LICENSE)
        data["sources"].append(source)
        support[sid] = [
            {
                "url": source["url"],
                "sha256": source["sha256"],
                "locator": credit["locator"],
            }
        ]
    require(support.keys() == CREDITS.keys(), "Missing publisher records")
    data["conditions"] = [
        r for r in tables["conditions"] if r["condition_id"] in CONDITIONS
    ]
    require(
        len(data["conditions"]) == len(CONDITIONS) == 8
        and all(
            c["family"] == c["material"]
            and (c["family"], c["grade"], c["orientation"])
            == CONDITIONS[c["condition_id"]]
            and c["route"] == "unknown"
            and c["state"] == "printed, post-build treatment unknown"
            for c in data["conditions"]
        ),
        "Review print route, state and direction",
    )
    data["observations"] = [
        r for r in tables["observations"] if r["condition_id"] in CONDITIONS
    ]
    rows = {
        (r["condition_id"], r["property"], r["T_K"], r["locator"]): r
        for r in data["observations"]
    }
    check_summaries()
    details = {}
    for cid, prop, temp, loc, text, col in controls():
        row = rows.pop((cid, prop, temp, loc))
        details[checked_id(row)] = annotate(row, text, col)
    require(
        not rows and len(details) == len(data["observations"]) == 64,
        "Review AlSi10Mg and RAM2 population",
    )
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in details
    ]
    require(
        {r["row_id"]: r["split_block"] for r in data["screening"]}
        == {r["row_id"]: r["source_id"] for r in data["observations"]},
        "Review study blocks",
    )
    data["holds"] = [h for h in tables["holds"] if h["rule"] == "shenton-order"]
    data["row_holds"] = [h for h in tables["row_holds"] if h["row_id"] in details]
    require(
        len(data["holds"]) == 1
        and len(data["row_holds"]) == 2
        and {r["row_id"]: r["rule"] for r in data["row_holds"]}
        == {
            r["row_id"]: "shenton-order"
            for r in data["observations"]
            if r["T_K"] == 100 and r["condition_id"].startswith("aa-shenton-si-")
        },
        "Check historical holds",
    )
    for rule, expected in ((GEOMETRY, 20), (RAM_ORDER, 2), (RAM_CONFLICT, 1)):
        matches = [
            {"row_id": r["row_id"], "rule": rule["rule"]}
            for r in data["observations"]
            if all(
                not rule[key] or r[key] == rule[key]
                for key in ("source_id", "condition_id", "temperature", "property")
            )
            and rule["locator_contains"] in r["locator"]
        ]
        require(len(matches) == expected, rule["rule"])
        data["holds"].append(rule)
        data["row_holds"].extend(matches)
    return {
        "tables": data,
        "credits": CREDITS,
        "row_details": details,
        "support": support,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw",
        type=Path,
        help="Directory containing am6061/{shenton,adams}.pdf. Requires PyMuPDF.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Regenerate the reviewed cryogenic.json only.",
    )
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    data = (
        json.dumps(
            payload, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False
        )
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Cryogenic SHA-256", digest)
    require(
        digest == CRYOGENIC_SHA256,
        "Review cryogenic observations before changing the pin",
    )
    path = OUT / "cryogenic.json"
    if args.write:
        require(
            path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1),
            "Refusing linked output",
        )
        path.write_bytes(data)
    require(
        path.read_bytes() == data, "Cryogenic pack differs from the checked evidence"
    )
    print("Verified 32 AlSi10Mg and 32 RAM2 rows, including 20 held k fits.")


if __name__ == "__main__":
    main()
