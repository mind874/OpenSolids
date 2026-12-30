"""Reproduce the IN718 tensile creep pack from the pinned local evidence index.

The control rows follow the columns of Borges Table 2 and Palleda Tables 2–3.
With --raw .research-work, independently match the rendered tables' positions,
headers, temperature spans, units, treatment codes and all cells in the PDFs.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "src/opensolids/observations"
OUT = OBS / "_creep"
sys.path[:0] = [str(OBS), str(OUT)]
import itertools

from _creep_pin import CREEP_SHA256
from _pins import RESEARCH_SHA256
from _storage import checked_id, snapshot
from observations_pilot import LICENSE, require

BORGES = "dur-borges"
PALLEDA = "dur-palleda"
PDFS = {
    BORGES: (
        "lpbf.pdf",
        "8e6ad4b9ab5e6c37cc46bc0f5b4279e2617cede416c97238828a86707b1b2205",
    ),
    PALLEDA: (
        "ebm.pdf",
        "c96b2de81c4a6cc221b4e14b9138d534d26b97a59c4c807862df6650a26483fb",
    ),
}
CREDITS = {
    BORGES: {
        "authors": (
            "Daniel Augusto de Souza Borges, Gisele Fabiane Costa Almeida, Suzana Noronha Ferreira Ribeiro, "
            "Gleicy de Lima Xavier Ribeiro, Paulo Henrique Tedardi do Nascimento, Rodolfo Luiz Prazeres Gonçalves, "
            "Carlos Roberto Camello Lima, Marcos Massi and Antônio Augusto Couto"
        ),
        "version": "Metals 16(6), 641, 10 June 2026",
        "doi": "10.3390/met16060641",
        "locator": "Table 2 p. 9, §2 pp. 3–5, §3.4 pp. 9–12, Figures 3, 9–11.",
        "license": "CC BY 4.0",
        "license_url": LICENSE,
        "changes": "Selected three quantities per load case. Added case IDs, structured heat histories, SI conversions and review flags. Withheld failure strain.",
    },
    PALLEDA: {
        "authors": "Thaviti Naidu Palleda, Santhosh Banoth, Yen-Ling Kuo and Koji Kakehi",
        "version": "Metals 12(3), 446, 4 March 2022",
        "doi": "10.3390/met12030446",
        "locator": "Table 3 p. 8, §2 pp. 2–3 including Table 2, §3.2 p. 8, Figures 8 and 10.",
        "license": "CC BY 4.0",
        "license_url": LICENSE,
        "changes": "Selected the five EB-PBF conditions. Added case IDs, structured heat histories, SI conversions and review flags. Expanded the printed rate multiplier.",
    },
}

# °C, MPa, primary hours, steady rate per hour, rupture hours, excluded strain.
LASER = (
    (590, 500, "21.96", "1.64e-4", "164.67", "0.0560"),
    (590, 550, "1.94", "4.24e-4", "57.84", "0.0435"),
    (620, 500, "0.67", "2.64e-3", "20.02", "0.0934"),
    (620, 550, "2.73", "1.35e-3", "34.71", "0.0675"),
    (650, 450, "0.65", "1.43e-3", "19.65", "0.0437"),
    (650, 500, "0.35", "6.63e-3", "5.27", "0.0463"),
    (650, 550, "0.22", "5.66e-2", "2.25", "0.1848"),
)
# Treatment, life hours, elongation %, coefficient in 10⁻⁸ s⁻¹. No C&W control.
BEAM = (
    ("AB", "296.78", "4.20", "0.50"),
    ("DA", "617.05", "4.05", "0.15"),
    ("SA", "124.70", "6.05", "4.96"),
    ("HSA", "116.46", "7.16", "5.52"),
    ("HA", "238.62", "9.64", "1.01"),
)
# Each step is (stage, temperature °C, hours, cooling). DA differs by paper.
DOUBLE = (
    ("solution", 1095, 1, "water"),
    ("age", 720, 8, "air"),
    ("age", 620, 8, "air"),
)
AGING = (("age", 720, 8, "furnace"), ("age", 620, 10, "air"))
HOMOGENIZE = ("homogenize", 1095, 1, "air")
EB_HEAT = {
    "AB": (),
    "DA": AGING,
    "SA": (("solution", 980, 1, "air"), *AGING),
    "HSA": (HOMOGENIZE, ("solution", 955, 6, "air"), *AGING),
    "HA": (HOMOGENIZE, *AGING),
}
PROPERTIES = {
    "primary_creep_time": ("derived", "reported duration", "h", "s", 3600),
    "steady_creep_rate": ("derived", "linear regression", "1/h", "1/s", 1 / 3600),
    "creep_rupture_time": ("measured", "rupture", "h", "s", 3600),
    "creep_elongation": ("measured", "at rupture", "%", "1", 0.01),
    "minimum_creep_rate": ("derived", "minimum", "1/s", "1/s", 1),
}


def check_line(page, y, boundaries, expected):
    """Read each column separately, allowing raised superscripts and split words."""
    words = sorted(
        ((x0 + x1) / 2, text)
        for x0, top, x1, _, text, *_ in page.get_text("words")
        if abs(top - y) < 4.0
    )
    cells = [
        "".join(text for x, text in words if left <= x < right)
        for left, right in itertools.pairwise(boundaries)
    ]
    require(
        cells == list(map(str, expected)),
        f"Check p. {page.number + 1} at y={y}: {cells}",
    )


def check_laser(doc):
    page = doc[8]
    # Temperature labels span two, two and three rows. Check their midpoints
    # separately so that an empty first column cannot shift any result left.
    check_line(
        page,
        454,
        [0, 259, 319, 373, 448, 503, 600],
        ["Temperature(◦C)", "σ(MPa)", "tp(h)", "·εs(1/h)", "tf(h)", "εf(%)"],
    )
    ys = (473, 485, 503, 515, 532, 545, 557)
    for start, stop in ((0, 2), (2, 4), (4, 7)):
        y = (ys[start] + ys[stop - 1]) / 2
        check_line(page, y, [0, 259], [LASER[start][0]])
        require(len({r[0] for r in LASER[start:stop]}) == 1, "Temperature span")
    for y, (_, stress, tp, rate, life, strain) in zip(ys, LASER, strict=True):
        check_line(
            page,
            y,
            [259, 319, 373, 448, 503, 600],
            [stress, tp, rate.replace("e-", "×10−"), life, strain],
        )
    phrases = {
        3: (
            "167 W",
            "700 mm/s",
            "0.07 mm",
            "0.03 mm",
            "45◦",
            "1095 ◦C for 1 h",
            "water cooling",
            "720 ◦C for 8 h (air cooling) and 620 ◦C for 8 h (air cooling)",
        ),
        4: (
            "ASTM E139",
            "perpendicular to the LPBF building direction",
            "constant load",
            "Kappa 10DS",
            "LVDT",
            "linear regression over the minimum-slope zone",
        ),
        10: ("4.63%", "at 550 MPa, the tf was higher than at 500 MPa"),
        11: ("series without replicates",),
    }
    check_phrases(doc, phrases)


def check_beam(doc):
    heat_columns = [0, 225, 395, 600]
    check_line(
        doc[2],
        338,
        heat_columns,
        ["Specimen", "Solutionization/Homogenization", "Aging"],
    )
    check_line(
        doc[7],
        597,
        [0, 228, 303, 402, 600],
        ["Specimen", "CreepLife(h)", "CreepElongation(%)", "MinimumCreepRate(10−8s−1)"],
    )

    def schedule(steps):
        return (
            "+".join(
                f"{t}◦C/{h}h/{'AC' if c == 'air' else 'FC'}" for _, t, h, c in steps
            )
            or "-"
        )

    for i, row in enumerate(BEAM):
        code = row[0]
        steps = EB_HEAT[code]
        check_line(
            doc[2],
            354 + 11 * i,
            heat_columns,
            [code, schedule(steps[:-2]), schedule(steps[-2:])],
        )
        check_line(doc[7], 613 + 11 * i, [0, 228, 303, 402, 600], row)
    check_line(doc[7], 668, [0, 228, 303, 402, 600], ["C&W", "787.46", "6.40", "0.23"])
    check_phrases(
        doc,
        {
            2: (
                "Arcam A2X",
                "19.6 mm",
                "2.5 × 3.0 mm2",
                "parallel to the building direction",
                "650 ◦C",
                "RT-20 constant-load",
                "650 MPa",
                "10 ◦C/min",
                "30 min of soaking",
                "until fracture",
                "within ±2 ◦C",
                "LVDT",
            ),
            3: ("DA: direct-aged", "FC: furnace-cooled, AC: air-cooled"),
            8: (
                "650 ◦C/650 MPa",
                "239 h with an elongation of 9.66%",
                "HT specimen reached 5.5",
            ),
        },
    )


def check_phrases(doc, phrases):
    for page, expected in phrases.items():
        text = " ".join(doc[page - 1].get_text().split())
        for phrase in expected:
            require(phrase in text, f"Review p. {page}: {phrase}")


def check_pdfs(raw):
    import pymupdf

    for sid, (filename, digest) in PDFS.items():
        pdf = (raw / "durability" / filename).read_bytes()
        require(sha256(pdf).hexdigest() == digest, f"Check changed PDF {filename}")
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            first = doc[0]
            require(
                "Attribution (CC BY) license" in " ".join(first.get_text().split())
                and LICENSE in {link.get("uri") for link in first.get_links()}
                and CREDITS[sid]["doi"] in "".join(first.get_text().split()),
                f"Review DOI and CC BY 4.0 in {filename}",
            )
            if sid == BORGES:
                check_laser(doc)
            else:
                check_beam(doc)
    print("Checked both publisher PDFs, rights, methods, headers and all three tables")


def cases():
    for temp, stress, tp, rate, life, _ in LASER:
        locator = f"Table 2 p.9 | {temp} degC | {stress} MPa"
        values = {
            "primary_creep_time": tp,
            "steady_creep_rate": rate,
            "creep_rupture_time": life,
        }
        yield (
            BORGES,
            "dur-718-lpbf-x",
            locator,
            "DA",
            temp,
            stress,
            f"dur-lpbf-{temp}-{stress}",
            values,
        )
    for code, life, elong, coefficient in BEAM:
        values = {
            "creep_rupture_time": life,
            "creep_elongation": elong,
            "minimum_creep_rate": coefficient + "e-8",
        }
        yield (
            PALLEDA,
            f"dur-718-eb-{code.lower()}",
            f"Table 3 p.8 | {code}",
            code,
            650,
            650,
            f"dur-eb-{code.lower()}",
            values,
        )


def check_load(load, sid, case, temp, stress):
    expected = {
        "case_id": case,
        "control": "constant_load",
        "endpoint": "rupture",
        "mode": "tensile_creep",
        "protocol_source_id": sid,
        "status_source_id": sid,
        "status_locator": load["locator"],
        "stress_MPa": str(stress),
        "temperature": str(temp),
        "temperature_unit": "degC",
    }
    require(
        load["event_observed"] == 1
        and load["life_unit"] == "h"
        and json.loads(load["details_json"]) == expected,
        f"Review loading, event or method for {case}",
    )


def history(condition, sid, case, code, stress):
    """Keep the original condition prose and add selected structured fields."""
    laser = sid == BORGES
    if laser:
        require(
            condition["state"] == "Solution treated and double aged (DA)"
            and condition["orientation"]
            == "Horizontal X, tensile axis perpendicular to build Z"
            and condition["form"] == "Machined round creep bar"
            and "720 °C 8 h air cool, 620 °C 8 h air cool" in condition["details"],
            case,
        )
        steps = DOUBLE
        protocol = {
            "table": 2,
            "pdf_page": 9,
            "standard": "ASTM E139",
            "instrument": "Kappa 10DS",
            "strain_sensor": "LVDT",
            "dimensions_note": "Figure 3 omits dimension units. No gauge size or area inferred.",
        }
    else:
        require(
            condition["state"].endswith(f"({code})")
            and condition["orientation"] == "Tensile axis parallel to build"
            and "19.6 mm gauge, 2.5 × 3.0 mm section" in condition["form"]
            and (
                "No post-build heat treatment"
                if code == "AB"
                else "furnace cool to 620 °C, hold 10 h"
            )
            in condition["details"],
            case,
        )
        steps = EB_HEAT[code]
        protocol = {
            "table": 3,
            "pdf_page": 8,
            "instrument": "RT-20",
            "strain_sensor": "LVDT",
            "gauge_length_mm": 19.6,
            "section_mm": [2.5, 3.0],
            "heating_rate_degC_per_min": 10,
            "soak_min": 30,
            "temperature_control_limit_K": 2,
            "post_fracture_cooling": "furnace",
        }
    require(
        condition["family"] == condition["material"] == "IN718"
        and condition["route"] == ("LPBF" if laser else "EB-PBF"),
        case,
    )
    return {
        **protocol,
        "case_id": case,
        "state_code": code,
        "temperature_role": "test",
        "heat_treatment": [
            {"stage": stage, "temperature_degC": t, "duration_h": h, "cooling": cool}
            for stage, t, h, cool in steps
        ],
        "stress_Pa": stress * 1_000_000,
        "stress_basis": "Reported tensile stress under constant load. No true stress history supplied.",
    }


def annotate(row, expected, temp, common):
    prop = row["property"]
    basis, statistic, unit, si, scale = PROPERTIES[prop]
    require(
        row["basis"] == basis
        and row["statistic"] == statistic
        and row["value"] == expected
        and row["unit"] == unit
        and row["unit_SI"] == si
        and math.isclose(row["value_SI"], float(expected) * scale, rel_tol=1e-13)
        and row["temperature"] == str(temp)
        and row["temperature_unit"] == "degC"
        and row["T_K"] == temp + 273.15
        and row["n"] == row["uncertainty"] == row["uncertainty_kind"] == ""
        and row["uncertainty_SI"] is None,
        row["row_id"],
    )
    history = dict(common)
    code = history["state_code"]
    hold = ""
    if temp == 620:
        hold = "creep-anomaly"
        history["anomaly"] = (
            "At 620 °C, life rises and steady rate falls from 500 to 550 MPa. See pp. 10–11."
        )
    elif code == "HA" and prop == "creep_elongation":
        hold = "creep-check"
        history["section_3_2_elongation_pct"] = 9.66
    flags = ["specific hold"] if hold else []
    require(
        row["hold_ids"] == hold and row["flags"] == "|".join(flags),
        f"Review hold for {row['row_id']}",
    )
    transformations = [
        "Matched the printed result to its load case. Converted the reported stress from MPa to Pa in history."
    ]
    if prop == "steady_creep_rate":
        coefficient, exponent = expected.split("e")
        history.update(
            printed_coefficient=coefficient,
            factor_per_h=float("1e" + exponent),
            extraction="Authors' linear regression over the minimum-slope interval, p. 4.",
            strain_scale_note="Rate retained in 1/h as labeled in Table 2 and Figures 10–11. Failure strain scale differs between Table 2 and p. 10. No rate reconstructed from Figure 9.",
        )
        flags.append("failure strain scale disputed")
        transformations.append(
            "Expanded the printed power of ten in 1/h. No percent correction applied."
        )
    elif prop == "primary_creep_time":
        history["extraction"] = (
            "Authors' primary-stage duration from strain versus time. No transition criterion supplied."
        )
    elif prop == "minimum_creep_rate":
        history.update(
            printed_coefficient=expected.split("e")[0],
            factor_per_s=1e-8,
            extraction="Table 3 minimum from the authors. Fit interval unspecified.",
        )
        transformations.append(
            "Multiplied the Table 3 coefficient by 10⁻⁸ once to obtain 1/s."
        )
        if code in {"SA", "HSA"}:
            flags.append("check treatment labels")
            history["label_note"] = (
                "Tables 2–3 and Figure 10 use SA and HSA. Figure 8b uses STA and §3.2 mentions HT. No alias assumed."
            )
    row["flags"] = "|".join(flags)
    return {
        "method": "tensile_creep",
        "history": history,
        "transformations": transformations,
    }


def verify_cases(data):
    def key(r):
        return r["source_id"], r["condition_id"], r["locator"]

    conditions = {r["condition_id"]: r for r in data["conditions"]}
    rows = {(key(r), r["property"]): r for r in data["observations"]}
    loads = {key(r): r for r in data["loading"]}
    require(
        len(conditions) == len(data["conditions"]) == 6
        and len(rows) == len(data["observations"]) == 36
        and len(loads) == len(data["loading"]) == 12,
        "Review IN718 scope",
    )
    details = {}
    for sid, cid, locator, code, temp, stress, case, results in cases():
        k = (sid, cid, locator)
        check_load(loads.pop(k), sid, case, temp, stress)
        common = history(conditions[cid], sid, case, code, stress)
        for prop, text in results.items():
            row = rows.pop((k, prop))
            details[checked_id(row)] = annotate(row, text, temp, common)
    require(not loads and not rows and len(details) == 36, "Incomplete case coverage")
    return details


def build(database, raw):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Review changed research snapshot")
    if raw:
        check_pdfs(raw)
    data = {name: [] for name in tables}
    for name in ("sources", "loading", "observations", "holds"):
        data[name] = [r for r in tables[name] if r["source_id"] in CREDITS]
    support = {}
    for src in data["sources"]:
        sid = src["source_id"]
        credit = CREDITS[sid]
        require(
            src["sha256"] == PDFS[sid][1]
            and src["doi"] == credit["doi"]
            and src["rights"] == credit["license"]
            and src["rights_url"] == LICENSE,
            f"Source changed for {sid}",
        )
        support[sid] = [
            {"url": src["url"], "sha256": src["sha256"], "locator": credit["locator"]}
        ]
    require(support.keys() == CREDITS.keys(), "Missing IN718 source")
    cids = {r["condition_id"] for r in data["observations"]}
    data["conditions"] = [r for r in tables["conditions"] if r["condition_id"] in cids]
    details = verify_cases(data)
    data["row_holds"] = [r for r in tables["row_holds"] if r["row_id"] in details]
    data["screening"] = [
        {"row_id": s["row_id"], "split_block": s["split_block"]}
        for s in tables["screening"]
        if s["row_id"] in details
    ]
    require(
        {r["rule"] for r in data["holds"]} == {"creep-anomaly", "creep-check"}
        and len(data["row_holds"]) == 7
        and {r["row_id"]: r["rule"] for r in data["row_holds"]}
        == {r["row_id"]: r["hold_ids"] for r in data["observations"] if r["hold_ids"]}
        and {r["row_id"]: r["split_block"] for r in data["screening"]}
        == {r["row_id"]: r["source_id"] for r in data["observations"]},
        "Review holds and dependence blocks",
    )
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
        help="Directory containing durability/lpbf.pdf and durability/ebm.pdf. Requires PyMuPDF.",
    )
    parser.add_argument(
        "--write", action="store_true", help="Rebuild the pinned creep.json only."
    )
    args = parser.parse_args()
    payload = build(args.database, args.raw)
    data = (
        json.dumps(
            payload, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
        )
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Creep SHA-256", digest)
    require(digest == CREEP_SHA256, "Review the creep pack before changing its pin")
    path = OUT / "creep.json"
    if args.write:
        require(
            path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1),
            "Refusing linked output",
        )
        path.write_bytes(data)
    require(path.read_bytes() == data, "Creep pack differs from the checked evidence")
    print(
        "Verified 36 IN718 results from 12 load cases in 6 conditions, including 7 held rows"
    )


if __name__ == "__main__":
    main()
