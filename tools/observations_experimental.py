"""Rebuild the six-source experimental pack from a verified local snapshot.

The table controls below are transcriptions of selected article cells and text.
The credits and source URLs in the pack apply to these checks as well (CC BY 4.0).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "src/opensolids/observations")
)
from _pins import EXPERIMENTAL_SHA256, RESEARCH_SHA256
from _storage import checked_id, snapshot
from observations_pilot import CREDITS, LICENSE, OUT, ROOT, read_csv, require

# Source, exact scope, credited authors, artifact and DOI. Never widen by screening flag.
SELECTION = {
    "ss-bam": (
        387,
        CREDITS["el-bam-in718"]["authors"],
        "1.1",
        "10.5281/zenodo.14616480",
        "Selected dynamic E and G and initial density by bar. Duplicate wall series held.",
    ),
    "cp-pacheco": (
        9,
        "Matías Pacheco, Claudio García-Herrera, Diego Celentano and Jean-Philippe Ponthot",
        "Materials 13 (2020) 5193",
        "10.3390/ma13225193",
        "Selected Table 1 sheet tensile data by direction.",
    ),
    "lc-lehmhus": (
        16,
        "Dirk Lehmhus, Thomas Rahn, Adrian Struss, Phillip Gromzig, Tim Wischeropp and Holger Becker",
        "Materials 15 (2022) 7386",
        "10.3390/ma15207386",
        "Selected RT data in Table A2. Decimal commas normalized. Turned yield conflict retained.",
    ),
    "lc-zheng": (
        9,
        "Zihong Zheng, Qi Yan, Cuiling Zhao, Daxiang Deng, Yuchao Bai and Fujun Peng",
        "Coatings 16 (2026) 705",
        "10.3390/coatings16060705",
        "Selected RT tensile data from the text accompanying Figures 9 and 11.",
    ),
    "aa-hosseini": (
        18,
        "Faezeh Hosseini, Asad Asad and Mostafa Yakout",
        "Journal of Manufacturing and Materials Processing 8 (2024) 288",
        "10.3390/jmmp8060288",
        "Linked Table 4 results with Table 1 settings by sample number.",
    ),
    "ni-718-surface": (
        12,
        "Sheida Sarafan, Priti Wanjara, Roger Pelletier, Sila Ece Atabay, Javad Gholipour, Josh Soost, Robert Amos and Prakash Patnaik",
        "Journal of Manufacturing and Materials Processing 8 (2024) 297, PDF v3",
        "10.3390/jmmp8060297",
        "Selected three original RT groups from Table 6. Literature comparisons excluded.",
    ),
}
LIMITS = {"bam-wall-v1": 21, "bam-wall-v2": 21, "lehmhus-conflict": 1}


def check_papers(rows):
    """Compare all 64 selected results and uncertainty entries to manual controls."""
    expected = {}

    def group(cid, properties, values):
        for prop, result in zip(properties.split(), values, strict=True):
            expected[cid, prop] = (
                result if isinstance(result, tuple) else (result, None)
            )

    # Pacheco p. 9 Table 1. Reported label H2, no conversion to another temper.
    for axis, data in {
        "rd": [(108, 8.8), (132, 2.3), (248.1, 0.1)],
        "dd": [(110, 13.3), (128.1, 13.8), (238.7, 1)],
        "td": [(108, 11.3), (135, 2), (245.1, 0.5)],
    }.items():
        group("cp-pacheco-" + axis, "E sigma_y sigma_uts", data)
    # Lehmhus p. 32 Table A2. The turned YS value disagrees with Table 3.
    for angle, data in {
        "0t": [(289.02, 0.931), (169.25, 1.16), (8.4, 0.908), (72, 1.18)],
        "0": [(280.20, 0.691), (165.94, 11.4), (6.37, 0.193), (71.86, 1.32)],
        "45": [(272.02, 1.85), (154.94, 1.74), (8.06, 0.573), (78.40, 4.59)],
        "90": [(265.92, 9.43), (145.24, 11.15), (9.88, 4.65), (69.63, 1.07)],
    }.items():
        group("lc-lehmhus-" + angle, "sigma_uts sigma_y elongation E", data)
    # Zheng pp. 14 and 16. Only printed numbers, no points from the graphs.
    group("lc-zheng-ab", "sigma_uts sigma_y", [(242.48, 1.22), (193.95, 2.77)])
    group("lc-zheng-st", "sigma_uts elongation", [(231.06, 4.47), (29.94, 0.82)])
    group("lc-zheng-sat", "sigma_uts elongation", [(303.1, 7.43), (16.58, 1.01)])
    group(
        "lc-zheng-dat",
        "sigma_uts sigma_y elongation",
        [(399.31, 2.85), (329.68, 0.64), (11.5, 0.41)],
    )
    # Hosseini p. 14 Table 4. Samples 1 and 8 share energy density.
    for n, data in enumerate(
        [
            (64.35, 1.56),
            (74.25, 2.28),
            (83.37, 2.54),
            (53.90, 2.56),
            (57.60, 1.81),
            (67.19, 1.56),
            (48.99, 1.24),
            (45.19, 1.07),
            (52.52, 1.43),
        ],
        1,
    ):
        group(f"aa-hosseini-{n}", "sigma_uts elongation", data)
    # Sarafan p. 13 Table 6. TM is integrated work per volume.
    for surface, data in {
        "ab": [(575.4, 53.3), (966.1, 1.4), (27.5, 2.7), 242.6],
        "hybrid": [(582.1, 5.7), (957.3, 1.8), (29.6, 1.5), 258.5],
        "pm": [(595.5, 21.7), (955.1, 6.2), (30, 0.7), 262.0],
    }.items():
        group(
            f"ni-718-{surface}-noht",
            "sigma_y sigma_uts elongation modulus_of_toughness",
            data,
        )

    for r in rows:
        if r["source_id"] == "ss-bam":
            continue
        key = r["condition_id"], r["property"]
        value, err = expected.pop(key)
        unit = {"E": "GPa", "elongation": "%"}.get(key[1], "MPa")
        temp = "" if r["source_id"] in {"cp-pacheco", "aa-hosseini"} else "RT"
        count = "" if r["source_id"] == "aa-hosseini" else "3"
        if key[0] == "lc-lehmhus-90":
            count = "2" if key[1] == "E" else "5"
        require(
            r["unit"] == unit
            and r["n"] == count
            and r["temperature"] == temp
            and r["T_K"] is None,
            key,
        )
        require(
            float(r["value"]) == value
            and (float(r["uncertainty"]) if r["uncertainty"] else None) == err,
            key,
        )
    require(not expected, "Missing paper values")


def check_bam(path, rows):
    """Read the original XML directly, independent of the research workbook reader."""
    with ZipFile(path) as z:
        tabs = ET.fromstring(z.read("xl/workbook.xml")).findall(".//{*}sheet")
        refs = {
            r.get("Id"): r.get("Target")
            for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        }
        sheets = {}
        for tab in tabs:
            name = tab.get("name")
            if not name.startswith("St_"):
                continue
            rid = next(v for k, v in tab.attrib.items() if k.endswith("}id"))
            xml = ET.fromstring(z.read("xl/" + refs[rid]))
            sheets[name] = {
                c.get("r"): float(c.find("{*}v").text)
                for c in xml.findall(".//{*}c")
                if c.get("t", "n") == "n"
                and c.find("{*}v") is not None
                and c.find("{*}v").text
            }
    require(len(sheets) == 18, "Unexpected BAM specimen count")
    raw = {}
    for name, cells in sheets.items():
        for label, val in cells.items():
            column, number = label[0], label[1:]
            if column not in "FLN" or "A" + number not in cells:
                continue
            t = cells["A" + number]
            if column == "F" and t != 24:
                continue
            prop = {"F": "rho", "L": "E", "N": "shear_modulus"}[column]
            raw[f"{name}!{label}"] = (prop, t, val)
    for r in rows:
        if r["source_id"] == "ss-bam":
            require(
                raw.pop(r["locator"])
                == (r["property"], float(r["temperature"]), float(r["value"])),
                r["locator"],
            )
    require(not raw, "Unmatched workbook cells")

    # The second sheet has an extra blank row. Match repeated readings by temperature.
    def by_temp(cells):
        return {
            temp: tuple(cells.get(col + key[1:]) for col in "ABCDEFGHIJKLM")
            for key, temp in cells.items()
            if key.startswith("A")
        }

    first, second = (by_temp(sheets[f"St_W_50_v_{i}"]) for i in (1, 2))
    require(
        len(first) == 10
        and first.keys() == second.keys()
        and all(
            first[t][:12] == second[t][:12] and first[t][12] != second[t][12]
            for t in first
        ),
        "Review duplicate wall sheets",
    )
    print("Verified all 387 BAM workbook cells and duplicate wall histories")


def _hold_constant_geometry(data):
    """Apply the workbook review to the shipped copy without editing the ledger."""
    cid = "ss-bam-st-c-3"
    rule = "bam-sheet-dimensions"
    held = [
        r
        for r in data["observations"]
        if r["condition_id"] == cid and r["temperature"] != "24"
    ]
    require(
        {r["locator"] for r in held}
        == {f"St_C_3!{col}{i}" for col in "LN" for i in range(5, 14)}
        and all(not r["hold_ids"] for r in held),
        "Review St_C_3 hot rows",
    )
    data["holds"].append(
        {
            "source_id": "ss-bam",
            "condition_id": cid,
            "rule": rule,
            "temperature": "",
            "property": "",
            "locator_contains": "",
            "reason": "St_C_3!C5:F13 repeat the 24 °C dimensions and density despite nonzero expansion inputs in G. Verify the geometry used for the hot resonance moduli before use.",
        }
    )
    for r in held:
        r["hold_ids"] = rule
        data["row_holds"].append({"rule": rule, "row_id": checked_id(r)})


def build(path, raw=None):
    tables, digest = snapshot(path)
    require(digest == RESEARCH_SHA256, "Review research database revision")
    data = {k: [] for k in tables}
    rows = [
        r
        for r in tables["observations"]
        if r["source_id"] in SELECTION
        and (r["source_id"] == "ss-bam" or r["T_K"] is None)
    ]
    require(
        Counter(r["source_id"] for r in rows)
        == {k: v[0] for k, v in SELECTION.items()},
        "Review row scope",
    )
    check_papers(rows)
    ids = {checked_id(r) for r in rows}
    conditions = {r["condition_id"] for r in rows}
    require(
        len(ids) == 451 and len(conditions) == 41, "Unexpected specimen or row count"
    )
    data["observations"] = rows
    data["sources"] = [s for s in tables["sources"] if s["source_id"] in SELECTION]
    data["conditions"] = [
        c for c in tables["conditions"] if c["condition_id"] in conditions
    ]
    data["screening"] = [
        {"row_id": s["row_id"], "split_block": s["split_block"]}
        for s in tables["screening"]
        if s["row_id"] in ids
    ]
    data["row_holds"] = [h for h in tables["row_holds"] if h["row_id"] in ids]
    data["holds"] = [h for h in tables["holds"] if h["rule"] in LIMITS]
    require(Counter(h["rule"] for h in data["row_holds"]) == LIMITS, "Unexpected holds")
    _hold_constant_geometry(data)
    archive = {row["reference"]: row for row in read_csv("archive.csv")}
    credits = {}
    for s in data["sources"]:
        sid = s["source_id"]
        _count, authors, version, doi, changes = SELECTION[sid]
        require(
            s["doi"] == doi
            and s["sha256"]
            and (
                s["rights"].startswith("CC BY 4.0")
                or s["rights"] == "Creative Commons Attribution 4.0 International"
            ),
            sid,
        )
        if raw:
            original = raw / archive[sid]["path"]
            require(sha256(original.read_bytes()).hexdigest() == s["sha256"], sid)
            if sid == "ss-bam":
                check_bam(original, rows)
        credits[sid] = {
            "authors": authors,
            "version": version,
            "doi": doi,
            "license": "CC BY 4.0",
            "license_url": LICENSE,
            "changes": changes + " Reorganized records and added SI conversions.",
        }
    paper = archive["support/elasticity/methods.pdf"]
    if raw:
        require(
            sha256((raw / paper["path"]).read_bytes()).hexdigest() == paper["sha256"],
            "Methods paper drift",
        )
    support = {
        "ss-bam": [
            {
                "url": paper["origin"],
                "sha256": paper["sha256"],
                "doi": "10.1038/s41597-023-02387-6",
                "authors": CREDITS["el-bam-in718"]["authors"],
                "license_url": LICENSE,
                "changes": "Recorded the published method bounds separately from the specimen data.",
            }
        ]
    }
    return {"credits": credits, "tables": data, "support": support}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument(
        "--raw", type=Path, help="Optional local cache for original files"
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    pack = build(args.database, args.raw)
    data = (
        json.dumps(pack, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Experimental SHA-256", digest)
    require(
        digest == EXPERIMENTAL_SHA256, "Review experimental data before changing pin"
    )
    path = OUT / "experimental.json"
    if args.write:
        path.write_bytes(data)
    require(path.read_bytes() == data, "Pack differs from source")
    print("Verified 451 observations from 41 conditions, 6 sources and 61 held rows")


if __name__ == "__main__":
    main()
