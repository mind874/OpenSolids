"""Map remaining route-specific gaps to local evidence without exporting measurements."""

from __future__ import annotations

import argparse
import csv
import io
import re
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

from opensolids import observations
from opensolids.canonical_catalog import route_matches

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "materials"
OUTPUT = MATERIALS / "review_queue.csv"


def read_csv(name):
    with (MATERIALS / name).open(encoding="utf-8", newline="") as fp:
        return list(csv.DictReader(fp))


def summarize(cell, rows):
    # Rows already shipped in either catalog have been removed. This is a
    # retrieval plan. No choice of rights, admissibility or fit is implied.
    available = [r for r in rows if not r.held]
    numeric = [r for r in available if r.T_K is not None and r.value_SI is not None]
    measured = [r for r in numeric if r.basis == "measured"]
    labels = Counter(r.temperature_kind for r in available)
    if measured:
        action = "review_source"
    elif numeric:
        action = "review_basis"
    elif labels["RT"] or labels["unknown"]:
        action = "verify_temperature"
    elif rows or int(cell["held"]):
        action = "resolve_hold"
    else:
        action = "find_evidence"

    def unique(values):
        return "|".join(sorted(set(values)))

    return {
        "family": cell["family"],
        "route": cell["route"],
        "property": cell["property"],
        "installed_status": cell["status"],
        "installed_holds": int(cell["held"]),
        "next_check": action,
        "archive_rows": len(rows),
        "archive_holds": len(rows) - len(available),
        "unheld_numeric_SI": len(numeric),
        "of_which_measured": len(measured),
        "unheld_numeric_no_SI": labels["numeric"] - len(numeric),
        "unheld_RT": labels["RT"],
        "unheld_unknown": labels["unknown"],
        "archive_sources": unique(r.source_id for r in rows),
        "archive_conditions": unique(r.condition_id for r in rows),
        "archive_hold_ids": unique(k for r in rows for k in r.holds),
    }


def review(db):
    if db.pack_id != "local-review":
        raise ValueError("Use the reconciled research catalog")
    points = {r["row_id"] for r in read_csv("reference_points.csv")}
    grouped = defaultdict(list)
    for row in db.find(pack_id="local-review"):
        if row.row_id not in points:
            grouped[row.condition.material, row.property].append(row)
    seen = set()
    for cell in read_csv("priority_coverage.csv"):
        if cell["status"] not in ("held_only", "missing"):
            continue
        rows = [
            row
            for row in grouped[cell["family"], cell["property"]]
            if route_matches(row.condition.route, cell["route"])
        ]
        for row in rows:
            if row.row_id in seen:
                raise ValueError(f"Duplicate research contribution {row.row_id}")
            seen.add(row.row_id)
        yield summarize(cell, rows)


def render(db):
    rows = list(review(db))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def require(ok, description):
    if not ok:
        raise ValueError(description)


def check_ornl(doc, db):
    # Table, PDF page (one-based), column boundaries in PDF points.
    layout = (
        (5, 33, (119, 149, 186), (314, 383, 449)),
        (6, 34, (105, 127, 144), (232, 273, 316)),
        (7, 43, (118, 148, 187), (314, 382, 448)),
        (8, 44, (96, 123, 153), (245, 288, 339)),
    )
    # The archived scan, rather than its OCR, controls these four fields.
    ids = {"15A52": "15452", "15A53": "15453"}
    pairs = {"sigma_y", "sigma_uts"}
    expected = {
        (r.locator, r.property): r
        for r in db.find(source_id="ss-ornl78")
        if r.property in pairs
    }
    seen = set()
    discrepancies = set()
    ksi = Q("0.45359237") * Q("9.80665") / Q("0.0254") ** 2 / 1000
    for table, page, temperatures, strengths in layout:
        words = doc[page - 1].get_text("words")
        for x, y, _, _, token, *_ in words:
            if x > 112:
                continue
            test = ids.get(token, token.removesuffix("*"))
            if not re.fullmatch("1[0-9]{4}", test):
                continue
            locator = f"Table {table}, test {test}"
            line = sorted(w for w in words if abs(w[1] - y) < 4.35)

            def columns(bounds, words=line):
                return tuple(
                    "".join(w[4] for w in words if a <= w[0] < b)
                    for a, b in pairwise(bounds)
                )

            c, f = columns(temperatures)
            if test == "15548" and c == "549":
                c = "649"
            # Assume rounding to integer degrees on both scales.
            require(
                abs(int(c) * 9 + 160 - int(f) * 5) <= 7, f"{locator} temperature pair"
            )
            for key, cell in zip(
                ("sigma_y", "sigma_uts"), columns(strengths), strict=True
            ):
                uid = (locator, key)
                require(
                    uid in expected and uid not in seen, f"Unknown or duplicate {uid}"
                )
                seen.add(uid)
                row = expected[uid]
                if test == "16837" and key == "sigma_y" and cell == "176(25.*)":
                    cell = "176(25.6)"
                match = re.fullmatch(r"(\d+)\((\d+\.\d)\)", cell)
                require(match is not None, f"Review the scan for {uid}")
                require(
                    row.original["temperature_unit"] == "degC"
                    and row.original["temperature"] == c
                    and row.unit == "MPa"
                    and row.value == int(match[1]),
                    f"Transcription mismatch {uid}",
                )
                # Combined half-width for quantities rounded to 1 MPa and 0.1 ksi.
                if abs(int(match[1]) - Q(match[2]) * ksi) > Q(1, 2) + ksi / 20:
                    discrepancies.add(uid)
                    require("ornl-yield-units" in row.holds, f"Missing unit hold {uid}")
    require(seen == set(expected) and len(seen) == 264, "Check ORNL-5384 Tables 5–8")
    require(
        discrepancies == {("Table 7, test 15455", "sigma_y")},
        "Unexpected ORNL unit discrepancies",
    )
    print(
        "Verified 132 temperature pairs and 264 strength pairs, one yield discrepancy held."
    )


def check_raw(db, folder):
    import pymupdf

    for sid, filename in (
        ("ss-ornl78", "stainless/ornl-5384.pdf"),
        ("gc-cortis", "grcop/mdpi.pdf"),
        ("ss-sandia", "stainless/sandia.pdf"),
        ("ss-mines-th", "stainless/thermo.pdf"),
    ):
        raw = (folder / filename).read_bytes()
        require(
            sha256(raw).hexdigest() == db.sources[sid].sha256, f"Source mismatch {sid}"
        )
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            if sid == "ss-ornl78":
                check_ornl(doc, db)
            elif sid == "gc-cortis":
                table = doc[4].get_text()
                cells = re.findall(r"^(8\.\d+) ± (0\.\d+)$", table, re.MULTILINE)
                require(
                    len(cells) == 9
                    and "ρm ± 2σ" in table
                    and "9.9777" in doc[5].get_text(),
                    "Review Cortis §2.1 and Table 3",
                )
                for idx, (rho, err) in enumerate(cells, 1):
                    row = db.get(
                        source_id=sid,
                        condition_id=f"gc-cortis-cube-{idx}",
                        property="rho",
                    )
                    require(
                        row.original["value"] == rho
                        and row.original["uncertainty"] == err
                        and row.unit == "g/cm^3"
                        and row.uncertainty_kind == "2σ"
                        and row.n == 3
                        and "cortis-water" in row.holds,
                        f"Check Cortis cube {idx}",
                    )
            elif sid == "ss-sandia":
                row = db.get(
                    source_id=sid, condition_id="ss-sandia-fdtr", property="cp"
                )
                page = " ".join(doc[12].get_text().split())
                errors = " ".join(doc[26].get_text().split())
                require(
                    f"FDTR Surface Avg. 4.048 {row.original['value']}" in page
                    and "higher diffusivity and specific heat" in page
                    and f"FDTR ± {row.original['uncertainty']}" in errors
                    and "sandia-fdtr-comparison" in row.holds
                    and row.T_K is None,
                    "Review Sandia Tables 1 and 3",
                )
            else:
                row = db.get(source_id=sid, condition_id="ss-mines-p2", property="cp")
                require(
                    "TABLE II. Average measured thermal diffusivity"
                    in doc[2].get_text()
                    and f"SS-P2 {row.original['value']} ± {row.original['uncertainty']}"
                    in " ".join(doc[3].get_text().split())
                    and "directional diffusivity only" in row.notes,
                    "Check SS-P2 Table III",
                )
    print("Verified the Cortis, Sandia and SS-P2 review controls.")


def check_graham_king(db, thermal, companion):
    """Compare an independent PDF extraction to the archived row identities."""
    local = observations.graham_king(thermal, companion)
    expected = {
        r.row_id
        for sid in ("ss-mines-th", "ni-mines-thermal")
        for r in db.find(source_id=sid)
        if r.property in {"cp", "diffusivity"}
        and "-mines-p" in r.condition_id
        and r.basis == "measured"
    }
    require(
        {r.row_id for r in local.find()} == expected and len(expected) == 30,
        "Check the set of directly reported thermal rows",
    )
    for r in local.find():
        prior = db.get(r.row_id)
        fields = (
            "source_id",
            "condition_id",
            "property",
            "T_K",
            "value_SI",
            "unit_SI",
            "uncertainty_SI",
            "n",
            "basis",
        )
        require(
            all(getattr(r, k) == getattr(prior, k) for k in fields)
            and all(
                r.original[k] == prior.original[k]
                for k in (
                    "temperature",
                    "temperature_unit",
                    "value",
                    "unit",
                    "uncertainty",
                )
            )
            and r.holds.keys() == prior.holds.keys()
            and r.condition.material == prior.condition.material
            and r.condition.route == prior.condition.route
            and r.condition.orientation in prior.condition.orientation
            and all(
                "95% confidence interval half-width" in s
                for s in (r.uncertainty_kind, prior.uncertainty_kind)
            ),
            f"Disagreement between local reports and archive at {r.row_id}",
        )
    print("Reproduced 30 Graham and King records with both review holds intact.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work" / "evidence.sqlite"
    )
    parser.add_argument(
        "--write", action="store_true", help="Refresh reviewed counts and IDs"
    )
    parser.add_argument(
        "--raw", type=Path, help="Also check the four archived PDF editions"
    )
    parser.add_argument(
        "--graham-king",
        type=Path,
        nargs=2,
        metavar=("THERMAL", "COMPANION"),
        help="Compare two local OSTI reports to the archived transcription (requires pypdf)",
    )
    args = parser.parse_args()
    db = observations.reviewed_research(args.database)
    if args.raw is not None:
        check_raw(db, args.raw)
    if args.graham_king:
        check_graham_king(db, *args.graham_king)
    body = render(db)
    if args.write:
        OUTPUT.write_bytes(body)
    if OUTPUT.read_bytes() != body:
        raise SystemExit("Review queue differs. Check source, route and hold changes.")
    rows = read_csv(OUTPUT.name)
    print(
        f"Checked {len(rows)} priority gaps and {sum(int(r['archive_rows']) for r in rows)} local observations."
    )
    print("Review revision", db.revision)


if __name__ == "__main__":
    main()
