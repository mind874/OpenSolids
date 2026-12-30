"""Regenerate the evaluation controls from the original CSVs, independently of the library.

Only required by maintainers with the pinned research inventory. The release
check uses the resulting small, attributable transcription without any PDFs.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "research"
TARGET = ROOT / "tests/fixtures/verification/point_controls.csv"
INVENTORY = "48f6c24b70a685e391d15456137ddfdf57dc3083545be9c03aea883ea0a5219c"
TRACKS = ("nickel", "conductivity", "grcop", "light_copper", "conventional")
EXPECTED = {
    "kt-bhandari": 226,
    "ni-bhandari": 44,
    "ni-718-surface": 18,
    "ni-718-waam": 12,
    "ni-718-thermal": 40,
    "ni-625-fe": 24,
    "lc-zheng": 4,
    "lc-lehmhus": 24,
    "gc-cortis": 46,
    "cv-naca": 16,
}
KEY = (
    "source_id",
    "condition_id",
    "locator",
    "property",
    "temperature",
    "temperature_unit",
    "statistic",
)
DATA = (*KEY, "value", "unit", "basis", "n", "uncertainty", "uncertainty_kind")


def selected(r: dict) -> bool:
    if not r["temperature_unit"] or r["temperature"] == "RT":
        return False
    prop, sid = r["property"], r["source_id"]
    if sid in ("kt-bhandari", "ni-bhandari"):
        return prop == "k" and r["locator"].startswith("Table 2,")
    if sid == "gc-cortis":
        return prop in {"E", "nu", "k", "sigma_y", "sigma_uts"}
    if sid == "lc-lehmhus":
        return prop in {"E", "sigma_y", "sigma_uts"}
    if sid == "lc-zheng":
        return prop == "k"
    if sid == "ni-718-thermal":
        return prop in {"rho", "diffusivity", "cp", "k"}
    if sid == "ni-718-waam" and r["condition_id"] not in {
        "ni-718-waam-hd",
        "ni-718-waam-vd",
    }:
        return False
    return sid in (
        "ni-718-surface",
        "ni-718-waam",
        "cv-naca",
        "ni-625-fe",
    ) and prop in {"sigma_y", "sigma_uts"}


def build():
    manifest = (ARCHIVE / "manifest.sha256").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != INVENTORY:
        raise ValueError("Unexpected research version")
    files = {
        path: digest
        for digest, path in (
            line.split("  ", 1) for line in manifest.decode().splitlines()
        )
    }

    def read(name):
        data = (ARCHIVE / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != files[name]:
            raise ValueError(f"Unexpected original transcription {name}")
        return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))

    rules = read("holds.csv")

    def held(r):
        return any(
            all(
                not rule[key] or rule[key] == r[key]
                for key in ("source_id", "condition_id", "property", "temperature")
            )
            and rule["locator_contains"] in r["locator"]
            for rule in rules
        )

    rows = []
    for track in TRACKS:
        conditions = {c["condition_id"]: c for c in read(f"{track}/conditions.csv")}
        sources = {s["source_id"]: s for s in read(f"{track}/sources.csv")}
        for r in read(f"{track}/observations.csv"):
            if not selected(r) or held(r):
                continue
            condition = conditions[r["condition_id"]]
            fields = [r[k] for k in KEY]
            row_id = hashlib.sha256(
                json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest()[:24]
            rows.append(
                {
                    "row_id": row_id,
                    **{k: r[k] for k in DATA},
                    "sha256": sources[r["source_id"]]["sha256"],
                    **{
                        k: condition[k]
                        for k in (
                            "material",
                            "grade",
                            "route",
                            "orientation",
                            "state",
                            "form",
                        )
                    },
                }
            )
    counts = Counter(r["source_id"] for r in rows)
    if counts != EXPECTED or len({r["row_id"] for r in rows}) != len(rows):
        raise ValueError(f"Unexpected selection {counts}")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda r: r["row_id"]))
    return output.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    data = build()
    if parser.parse_args().write:
        TARGET.write_bytes(data)
    elif data != TARGET.read_bytes():
        raise ValueError(
            "Printed controls changed. Check the original CSV files and review the edition."
        )
    print(hashlib.sha256(data).hexdigest(), TARGET.name)


if __name__ == "__main__":
    main()
