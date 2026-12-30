"""Check or regenerate the NIST pack offline from the reviewed TRC transcription."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from opensolids.providers.nist_cryo.mapper import (
    ACCESSED,
    PAGES,
    encode_record,
    pack_files,
    records_from_parsed,
)

PACK = ROOT / "packages/opensolids_data_nist_cryo/src/opensolids_data_nist_cryo"
REFERENCE = ROOT / "research/checks/nist_reference.json"
if not REFERENCE.parent.exists():
    REFERENCE = ROOT / "tests/fixtures/verification/nist_reference.json"


def rebuild() -> dict[str, dict]:
    table = json.loads(REFERENCE.read_bytes())
    if (
        table["accessed"] != ACCESSED
        or table["publisher"] != "NIST Cryogenic Material Properties"
    ):
        raise ValueError("Unreviewed TRC edition")
    columns = {page.url: [] for page in PAGES}
    for row in table["fits"]:
        slug, _, rrr = row.pop("id").partition("-rrr")
        page = next(p for p in PAGES if p.slug == slug)
        if page.url != row.pop("url"):
            raise ValueError(f"Unexpected TRC URL for {slug}")
        if rrr:
            row["rrr"] = int(rrr)
        # Segment labels are OpenSolids annotations. Branches are compiled
        # directly from the printed equation limits, table and column order.
        row.pop("segment")
        columns[page.url].append(row)
    records = []
    for page in PAGES:
        records.extend(
            records_from_parsed(
                {
                    "name": page.title,
                    "url": page.url,
                    "revision": page.revision,
                    "fits": columns[page.url],
                }
            )
        )
    return pack_files(records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="Regenerate data files in the checkout"
    )
    args = parser.parse_args()
    files = rebuild()
    existing = {
        path.relative_to(PACK).as_posix()
        for directory in ("materials", "sources")
        for path in (PACK / directory).glob("*.json")
    }
    extras = existing.difference(files)
    if extras:
        raise ValueError(f"Unrecognized pack files: {sorted(extras)}")
    drift = []
    for name, value in files.items():
        path = PACK / name
        data = encode_record(value)
        if not path.exists() or data != path.read_bytes():
            if args.write:
                path.write_bytes(data)
            else:
                drift.append(name)
    if drift:
        print("Out of date:", ", ".join(drift), file=sys.stderr)
        return 1
    print(f"NIST {ACCESSED}: verified {len(files)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
