"""Verify the AM Bench IN625 cylinder results offline against the reviewed index.

Pass --raw .research-work to check NIST's original workbooks, catalog metadata,
calibration readme and challenge protocol. Only this option needs openpyxl and PyMuPDF.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from opensolids.observations._compression._compression_pin import COMPRESSION_SHA256
from opensolids.observations._pins import RESEARCH_SHA256
from opensolids.observations._storage import checked_id, snapshot

OUT = ROOT / "src/opensolids/observations/_compression/compression.json"
SOURCE = "ni-nist-2681"
BLOCK = (
    "ni-nist-2588"  # Shared AM Bench challenge family, not a measurement dependency.
)
DOI = "10.18434/mds2-2681"
TERMS = "https://www.nist.gov/open/license"
NIST = "National Institute of Standards and Technology"
AUTHORS = "Robert Carson and Lyle Levine"
METADATA, ANSWERS, CAL, GUIDE, PROTOCOL = (
    "2681.json",
    "2681ans.xlsx",
    "2681cal.xlsx",
    "2681.docx",
    "nist625.pdf",
)
BASE = "https://data.nist.gov/od/ds/mds2-2681/"
URLS = {
    METADATA: "https://data.nist.gov/od/id/mds2-2681",
    ANSWERS: BASE + "CHAL-AMB2022-04-MaCTO%20submission%20ANSWERS.xlsx",
    CAL: BASE + "AMB2022-04-MaCTO_calibration_data.xlsx",
    GUIDE: BASE + "README%20for%20AMB2022-04-MaCTO_calibration_data.docx",
    PROTOCOL: "https://www.nist.gov/system/files/documents/2022/06/17/AMB2022-04%20Measurement%20and%20Challenge%20Descriptions_1.02.pdf",
}
DIGESTS = {
    METADATA: "a5da1def45633509f2d57cd3719514f9f3132ae3e39d014d231344eb55c10df9",
    ANSWERS: "ddd45a7be9c87528369ec919226ce57c7038d7e9a7452f601d88a9fb97812ce4",
    CAL: "0da6d9bead767b732628412e0d743ec9c9c865a0ca234d0e5af2ab886ea085cc",
    GUIDE: "3f27be16d0584a142d282d155fba13bf9e4cbf61a8e5e45be69e3e2b4f3fe12e",
    PROTOCOL: "be39003b8180f4c8a4416b1f82ac16a23afa901eb04207820ba027d2065e69e9",
}
CREDIT = {
    "authors": AUTHORS,
    "version": f"{NIST} (NIST), AM Bench 2022, mds2-2681 v1.1.1",
    "doi": DOI,
    "license": "NIST terms for non-SRD data",
    "license_url": TERMS,
    "changes": (
        "OpenSolids, 2026-12-29. Selected experimental compression results, matched cylinders, "
        "recorded signed strain labels and converted MPa to Pa. Republished courtesy of the "
        "National Institute of Standards and Technology. NIST terms apply to NIST contributions. "
        "Other contributors retain their rights. No third-party content, predictions or grading tables included."
    ),
    "affiliations": f"Carson, Lawrence Livermore National Laboratory. Levine, {NIST}.",
    "disclaimer": "No NIST endorsement or warranty. Check accuracy, currency, terms and suitability.",
}
# Protocol Table 3 order. The letter labels are experimental specimen suffixes.
TESTS = (
    ("BD", 298, "V3"),
    ("BD", 523, "V1"),
    ("BD", 773, "V2"),
    ("TD", 298, "TT3"),
    ("TD", 523, "TT1"),
    ("TD", 773, "TT2"),
)
ORIENTATIONS = {"ni-625-b3-bd": "build Z", "ni-625-b3-td": "transverse Y"}
STRAINS = (None, -1, -2, -5, -10, -15, -20, -25, -30, -35)
MISSING = {"K5", "K6", "K9"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def raw_inputs(folder):
    files = {}
    for key, digest in DIGESTS.items():
        data = (folder / key).read_bytes()
        require(sha256(data).hexdigest() == digest, f"Changed compression input {key}")
        files[key] = data
    (record,) = json.loads(files[METADATA])["ResultData"]
    require(
        (record["doi"], record["version"], record["license"])
        == ("doi:" + DOI, "1.1.1", TERMS)
        and record["status"] == "available"
        and record["accessLevel"] == "public"
        and record["publisher"]["name"] == NIST
        and " and ".join(" ".join(a["fn"].split()) for a in record["authors"])
        == AUTHORS
        and [a["affiliation"][0]["title"] for a in record["authors"]]
        == ["Lawrence Livermore National Laboratory", NIST],
        "Review source edition, authors and rights",
    )
    entries = {item["downloadURL"]: item for item in record["components"]}
    for name in (ANSWERS, CAL, GUIDE):
        source = entries[URLS[name]]
        require(
            source["checksum"]["algorithm"]["tag"] == "sha256"
            and source["checksum"]["hash"] == DIGESTS[name]
            and source["size"] == len(files[name]),
            f"Check NIST digest for {name}",
        )
    return files


def check_protocol(files):
    import pymupdf

    with ZipFile(io.BytesIO(files[GUIDE])) as z:
        doc = ElementTree.fromstring(z.read("word/document.xml"))
    text = "".join(e.text or "" for e in doc.iter() if e.tag.endswith("}t"))
    require(
        "build-direction compression tests conducted at 298 K and 773 K" in text
        and "AMB2022-04-MaCTO_calibration_data.xlsx" in text,
        "Check calibration scope",
    )
    with pymupdf.open(stream=files[PROTOCOL], filetype="pdf") as doc:
        require(len(doc) == 13, "Unexpected challenge protocol")
        pages = [" ".join(page.get_text().split()) for page in doc]
    ids = " ".join(f"{d}-{t}K" for d, t, _ in TESTS)
    subjects = " ".join(s for _, _, s in TESTS)
    require(
        "laser powder bed fusion (LPBF) builds of IN625" in pages[1]
        and "no residual stress anneal" in pages[1]
        and "EOS M270" in pages[1]
        and "AMB2018-625-CBM-B3-P3-V3" in pages[5]
        and "wire electrical discharge machining" in pages[5]
        and "0.001/s" in pages[9]
        and "15 min to 20 min" in pages[9]
        and "constant crosshead displacement rate" in pages[9]
        and "V3 and TT3 were tested in strain control" in pages[9]
        and "build direction (Z-axis)" in pages[11]
        and "transverse-build direction (Y-axis)" in pages[11]
        and f"Sample ID {ids} Experimental Sample ID {subjects}" in pages[11],
        "Review B3 preparation, test method and specimen mapping",
    )


def check_workbooks(files, answers):
    from openpyxl import load_workbook

    with closing(load_workbook(io.BytesIO(files[ANSWERS]), read_only=True)) as book:
        (sheet,) = book.worksheets
        cells = {
            c.coordinate: c.value for row in sheet for c in row if c.value is not None
        }
        require(
            sheet.title == "Sheet1"
            and "True macroscopic stress response of as-built IN625" in cells["A1"]
            and "true strain values" in cells["A1"]
            and "experimentally measured values" in cells["M4"]
            and cells["B2"] == "0.2% offset yield strength"
            and "did not reach 35% true strain after accounting for machine compliance"
            in cells["A11"],
            "Check stress and strain definitions",
        )
        for column, strain in zip("BCDEFGHIJK", STRAINS, strict=True):
            require(cells[column + "3"] == "(MPa)", column)
            if strain is not None:
                require(
                    cells[column + "2"].replace(" ", "") == f"{strain}%strain", column
                )
        for i, (direction, t, _) in enumerate(TESTS, 4):
            require(cells[f"A{i}"] == f"{direction}-{t}K", "Test order")
            for column in "BCDEFGHIJK":
                cell = f"{column}{i}"
                expected = "N/A" if cell in MISSING else answers[cell]
                require(cells[cell] == expected, f"Check Sheet1!{cell}")

    with closing(
        load_workbook(io.BytesIO(files[CAL]), read_only=True, data_only=True)
    ) as book:
        summary = list(book["Summary "].values)
        require(summary[0][2] == ".2% Offset Yield (MPa)", "Calibration header")
        for name, i, cell, temp in (("V2", 3, "B6", 500), ("V3", 4, "B4", "RT")):
            row = summary[i - 1]
            require(
                (row[0], row[2], row[7]) == (name, answers[cell], temp),
                "Check calibration yield",
            )
            # The raw strain and the compliance-adjusted estimate are different axes.
            rows = book[name].values
            heading = next(rows)
            require(
                heading[7] == "True Stress (MPa)"
                and heading[9] == "True Strain (%)"
                and heading[19] == "Estimated True Strain (%)",
                "Calibration columns",
            )
            peak = max(row[19] for row in rows if isinstance(row[19], (float, int)))
            require(
                (33 < peak < 34) if name == "V2" else (35 < peak < 36),
                "Review compliance-adjusted strain limits",
            )


def annotate(row, direction, temperature, specimen, strain):
    prop = (
        "compressive_yield"
        if strain is None
        else f"stress_compressive_true_{abs(strain):02}"
    )
    value = int(row["value"])
    require(
        row["condition_id"] == f"ni-625-b3-{direction.lower()}"
        and row["property"] == prop
        and row["temperature"] == str(temperature)
        and row["temperature_unit"] == "K"
        and row["T_K"] == temperature
        and value > 0
        and row["unit"] == "MPa"
        and row["unit_SI"] == "Pa"
        and row["value_SI"] == value * 1_000_000
        and row["basis"] == "derived"
        and row["statistic"] == "NIST experimental benchmark answer"
        and not any(
            row[k]
            for k in ("n", "uncertainty", "uncertainty_kind", "flags", "hold_ids")
        )
        and row["uncertainty_SI"] is None
        and row["reference_K"] is None,
        row["locator"],
    )
    history = {
        "sample_id": f"{direction}-{temperature}K",
        "full_specimen_id": "AMB2018-625-CBM-B3-P3-" + specimen,
        "nominal_strain_rate_per_s": 0.001,
        "control": "strain, faster displacement before yield"
        if temperature == 298
        else "constant crosshead displacement rate",
        "lubricant": "molybdenum disulfide" if temperature == 298 else "boron nitride",
        "stress_sign": "positive compression magnitude",
        "stress_basis": "offset yield, stress convention unspecified"
        if strain is None
        else "true",
        "offset_pct": 0.2 if strain is None else None,
        "true_strain_pct": strain,
        "true_strain": None if strain is None else strain / 100,
        "temperature_basis": "published nominal benchmark K",
    }
    return {
        "specimen_id": specimen,
        "method": "uniaxial_compression",
        "history": history,
        "transformations": [
            "Matched the experimental specimen using AMB2022-04 Table 3. Kept the answer sheet's positive stress magnitude."
        ],
    }


def build(database, raw=None):
    tables, digest = snapshot(database)
    require(digest == RESEARCH_SHA256, "Review changed research snapshot")
    data = {k: [] for k in tables}
    (source,) = [s for s in tables["sources"] if s["source_id"] == SOURCE]
    require(
        source["sha256"] == DIGESTS[ANSWERS]
        and source["url"] == URLS[ANSWERS]
        and source["doi"] == DOI
        and source["rights_url"] == TERMS
        and source["accessed"] == "2026-12-29",
        "Review source provenance",
    )
    data["sources"] = [dict(source, rights=CREDIT["license"])]
    data["conditions"] = [
        c for c in tables["conditions"] if c["condition_id"] in ORIENTATIONS
    ]
    require(
        len(data["conditions"]) == 2
        and all(
            c["grade"] == "Inconel 625"
            and c["material"] == c["family"] == "IN625"
            and c["route"] == "LPBF"
            and c["state"] == "as-built, no stress relief"
            and c["orientation"] == ORIENTATIONS[c["condition_id"]]
            and c["form"] == "wire EDM cylindrical compression specimens"
            for c in data["conditions"]
        ),
        "Review build conditions",
    )
    rows = data["observations"] = [
        r for r in tables["observations"] if r["source_id"] == SOURCE
    ]
    by_locator = {row["locator"]: row for row in rows}
    answers, details = {}, {}
    for i, (direction, temp, specimen) in enumerate(TESTS, 4):
        for column, strain in zip("BCDEFGHIJK", STRAINS, strict=True):
            cell = f"{column}{i}"
            if cell in MISSING:
                continue
            row = by_locator.pop(f"Sheet1!{cell} | {direction}-{temp}K")
            details[checked_id(row)] = annotate(row, direction, temp, specimen, strain)
            answers[cell] = int(row["value"])
    require(
        not by_locator and len(details) == len(rows) == 57,
        "Unexpected answer inventory",
    )
    data["screening"] = [
        {"row_id": r["row_id"], "split_block": r["split_block"]}
        for r in tables["screening"]
        if r["row_id"] in details
    ]
    require(
        {r["row_id"]: r["split_block"] for r in data["screening"]}
        == dict.fromkeys(details, BLOCK)
        and not any(r["row_id"] in details for r in tables["row_holds"])
        and not any(r["source_id"] == SOURCE for r in tables["loading"]),
        "Review split block, holds and event status",
    )
    if raw is not None:
        files = raw_inputs(raw / "nickel")
        check_protocol(files)
        check_workbooks(files, answers)
    references = [
        {"url": URLS[name], "sha256": DIGESTS[name], "locator": locator}
        for name, locator in (
            (
                ANSWERS,
                "Sheet1!A1:K11. See individual cell and signed strain header. A11 explains unavailable values.",
            ),
            (
                PROTOCOL,
                "AMB2022-04 §§1–2, 2.3.1, 3.4 and 4.3 Table 3. Specimen suffixes on pp. 6 and 12.",
            ),
            (
                CAL,
                "Build direction only. Summary C3:C4 for V2 and V3 offset yields. Estimated strain column T for endpoint checks.",
            ),
            (GUIDE, "Calibration scope and channel descriptions."),
            (
                METADATA,
                "NIST public metadata v1.1.1, authors, terms and component digests. Hash of archived JSON response.",
            ),
        )
    ]
    return {
        "tables": data,
        "credits": {SOURCE: CREDIT},
        "support": {SOURCE: references},
        "row_details": details,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=ROOT / ".research-work/evidence.sqlite"
    )
    parser.add_argument("--raw", type=Path, help="Archive root containing nickel/.")
    parser.add_argument(
        "--write",
        action="store_true",
        help="Restore only the reviewed compression.json",
    )
    args = parser.parse_args()
    data = (
        json.dumps(
            build(args.database, args.raw),
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n"
    ).encode()
    digest = sha256(data).hexdigest()
    print("Compression SHA-256", digest)
    require(digest == COMPRESSION_SHA256, "Review the compression pack and pin")
    if args.write:
        require(
            OUT.resolve() == OUT and (not OUT.exists() or OUT.stat().st_nlink == 1),
            "Refusing linked output",
        )
        OUT.write_bytes(data)
    require(OUT.read_bytes() == data, "Compression pack differs from reviewed evidence")
    print("Verified six compression cylinders, six offset yields and 51 true stresses")


if __name__ == "__main__":
    main()
