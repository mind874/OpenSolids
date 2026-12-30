"""Rebuild four observations from reviewed transcription controls, optionally checking both original PDFs."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

OBS = Path(__file__).resolve().parents[1] / "src/opensolids/observations"
PACK = OBS / "_supplement/supplement.json"
sys.path.insert(0, str(OBS))
from _storage import _ROW_KEY, canonical, checked_id
from _supplement import SUPPLEMENT_SHA256

LICENSE = "https://creativecommons.org/licenses/by/4.0/"
AL, CU = "sup-wright", "sup-osipovich"
BARE, CENTRE, TOP = "sup-6061-unnotched", "sup-c110-centre", "sup-c110-top"
HOLD = "sup-cu-direction"
TRACK = "supplement"

SOURCES = {
    AL: {
        "title": "Tensile and Flexural Behavior of CFRP-Reinforced Notched Aluminum Produced by Wet Layup and Vacuum Bagging",
        "year": "2026",
        "doi": "10.3390/fib14110132",
        "url": "https://mdpi-res.com/d_attachment/fibers/fibers-14-00132/article_deploy/fibers-14-00132.pdf",
        "sha256": "218af6c698c893d8fbf01b544dea4646ae770ea8f8879589842ccc250b126ea2",
        "notes": "Unnotched bare aluminum control only. The 25 °C cure applies to reinforced specimens.",
    },
    CU: {
        "title": "Features of Microstructure and Texture Formation of Large-Sized Blocks of C11000 Copper Produced by Electron Beam Wire-Feed Additive Technology",
        "year": "2022",
        "doi": "10.3390/ma15030814",
        "url": "https://mdpi-res.com/d_attachment/materials/materials-15-00814/article_deploy/materials-15-00814.pdf",
        "sha256": "fd2cd3eb82946308c40cefa7a0c84f7bd153f03a5c04986ca81e8464bb3d35ec",
        "notes": "C11000 refers to wire. The substrate can introduce steel constituents into the deposit.",
    },
}
CREDITS = {
    AL: {
        "authors": "Jacey Wright, John Weatherford, Morgan Sikes and Siavash Sattar",
        "version": "Fibers 14(11), 132, 9 November 2026",
        "locator": "§§2.1–2.3, pp. 3–5, Table 1 and §3.1, p. 8, including Fig. 4 caption.",
        "changes": "Selected the bare unnotched tensile means and standard deviations. Added SI equivalents, method and temperature flags.",
    },
    CU: {
        "authors": "Kseniya Osipovich, Andrey Vorontsov, Andrey Chumaevskii, Evgeny Moskvichev, Ivan Zakharevich, Artem Dobrovolsky, Alexander Sudarikov, Anna Zykova, Valery Rubtsov and Evgeny Kolubaev",
        "version": "Materials 15(3), 814, 21 January 2022",
        "locator": "Abstract, p. 1, §2, pp. 3–5, §3.4, pp. 15–16, and §4, p. 17.",
        "changes": "Selected two UTS results from the text. Classified the process as EB-DED, converted to SI and flagged direction and grade limitations.",
    },
}

AL_TEST = {
    "specimen_mm": [127, 25, 5],
    "unnotched": True,
    "reinforced": False,
    "protocol": "Adapted from ASTM E8/E8M",
    "machine": "Shimadzu AGS-X, 50 kN",
    "crosshead_mm_per_min": 1,
    "extensometer_gauge_mm": 25,
    "gross_area_mm2": 125,
    "reported_scatter": "Fig. 4 caption, one standard deviation, n = 5",
}
CU_TEST = {
    "wire_diameter_mm": 1.6,
    "substrate": "AISI 304",
    "block_mm": [150, 40, 80],
    "layer_mm": 1,
    "voltage_kV": 30,
    "scan": "Type C, perimeter then infill. Current and speed vary during the build.",
    "post_build_heat_treatment": "unreported",
    "working_section_mm": [12, 2.7, 1.5],
    "machine": "UTS 110M",
    "strain_rate_as_printed": "1.4 × 10−3 c−1",
    "axis_in_section_3_4": "OY, scan direction 2, transverse to growth OZ",
}
POSITIONS = {CENTRE: "18–20 mm from substrate", TOP: "upper part, height unspecified"}
CONDITIONS = [
    {
        "condition_id": BARE,
        "family": "Al6061-T6511",
        "material": "Aluminum 6061-T6511",
        "grade": "6061",
        "route": "wrought",
        "state": "T6511",
        "orientation": "unknown",
        "form": "extruded flat bar",
        "details": "Bare unnotched control from Metals Depot flat bar. No reinforcement. Loading axis relative to extrusion unspecified.",
        "track": TRACK,
    },
    *[
        {
            "condition_id": cid,
            "family": "C110",
            "material": "C11000 copper",
            "grade": "C11000 feed wire",
            "route": "EB-DED",
            "state": f"as deposited, {position}",
            "orientation": "transverse",
            "form": "type C block",
            "details": (
                "Electron beam wire-feed additive manufacturing on AISI 304. "
                "Section 3.4 transverse series. The grade identifies the feedstock only. "
                "No local composition certification or post-build heat treatment reported."
            ),
            "track": TRACK,
        }
        for cid, position in POSITIONS.items()
    ],
]

# Contiguous text anchors from the PDFs. Verify captions and identity independently of the numerical entries.
ANCHORS = {
    AL: {
        4: (
            "Aluminum 6061-T6511 Extruded flat bar",
            "Tensile modulus 70.72 ± 2 GPa Tensile strength 295.31 ± 3 MPa",
        ),
        5: (
            "adapted from ASTM E8/E8M",
            "1 mm/min",
            "gauge length of 25 mm",
            "Five specimens",
            "125 mm2",
            "slope of the initial linear region",
        ),
        8: (
            "(n = 5)",
            "one standard deviation",
            "unnotched aluminum exhibited a mean apparent tensile modulus of 70.72 ± 2 GPa",
            "295.31 ± 3 MPa for the unnotched aluminum",
        ),
    },
    CU: {
        1: ("In the growing direction, the tensile strength is 145 ± 10 MPa",),
        3: (
            "technical grade C11000 copper wire",
            "AISI 304",
            "1.6 mm",
            "fed through a nozzle into the melt pool",
        ),
        4: ("In type C blocks, perimeter formation", "height of 80 mm"),
        5: ("UTS 110M", "1.4 × 10−3 c−1"),
        15: ("from C-type blocks", "mixing of the steel"),
        16: (
            "transverse samples cut in the scanning direction 2 along the OY axis",
            "18–20 mm from the substrate",
            "σUTStrans to 249 ± 10 MPa",
            "σUTStrans in further samples decreases gradually (to 145 ± 10 MPa) in the upper part",
        ),
    },
}


def check_pdfs(raw):
    import pymupdf

    for sid, src in SOURCES.items():
        path = raw / src["url"].rsplit("/", 1)[1]
        content = path.read_bytes()
        if sha256(content).hexdigest() != src["sha256"]:
            raise ValueError(f"Unexpected PDF digest for {path.name}")
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            if LICENSE not in {link.get("uri") for link in doc[0].get_links()}:
                raise ValueError(f"Review the license for {sid}")
            for page, anchors in ANCHORS[sid].items():
                text = " ".join(doc[page - 1].get_text().split())
                for anchor in anchors:
                    if anchor not in text:
                        raise ValueError(f"Review {sid} p. {page}: {anchor}")


def build():
    tables = {
        "sources": [
            dict(
                src,
                source_id=sid,
                publisher="MDPI",
                accessed="2026-12-29",
                rights="CC BY 4.0",
                rights_url=LICENSE,
                track=TRACK,
            )
            for sid, src in SOURCES.items()
        ],
        "conditions": CONDITIONS,
        "observations": [],
        "chemistry": [],
        "source_links": [],
        "loading": [],
        "screening": [],
        "row_holds": [],
        "holds": [
            {
                "rule": HOLD,
                "reason": (
                    "The abstract assigns 145 ± 10 MPa to the growth direction. "
                    "Section 3.4 assigns the upper result to the transverse series. "
                    "Retain the section label for retrieval only. Verify the axis with the authors."
                ),
            }
        ],
    }
    details = {}

    def add(cid, prop, value, unit, spread, locator, notes, history, flags):
        al = cid == BARE
        sid = AL if al else CU
        scale = {"GPa": 10**9, "MPa": 10**6}[unit]
        row = {
            "condition_id": cid,
            "source_id": sid,
            "track": TRACK,
            "csv_row": None,
            "property": prop,
            "value": value,
            "unit": unit,
            "uncertainty": spread,
            "uncertainty_kind": "standard deviation"
            if al
            else "reported ±, definition unspecified",
            "statistic": "mean" if al else "reported strength, statistic unspecified",
            "n": "5" if al else "",
            "basis": "measured",
            "temperature": "",
            "temperature_unit": "",
            "T_K": None,
            "value_SI": float(Decimal(value) * scale),
            "unit_SI": "Pa",
            "uncertainty_SI": float(Decimal(spread) * scale),
            "reference_K": None,
            "expansion_kind": "",
            "locator": locator,
            "notes": notes,
            "flags": "temperature unknown|" + flags,
            "hold_ids": HOLD if cid == TOP else "",
        }
        row["row_id"] = sha256(canonical([row[key] for key in _ROW_KEY])).hexdigest()[
            :24
        ]
        uid = checked_id(row)
        tables["observations"].append(row)
        tables["screening"].append({"row_id": uid, "split_block": sid})
        if row["hold_ids"]:
            tables["row_holds"].append({"row_id": uid, "rule": HOLD})
        details[uid] = {
            "method": "uniaxial_tensile"
            if prop == "sigma_uts"
            else "apparent_tensile_slope",
            "history": history,
            "transformations": [
                "Table 1 and §3.1 describe one control group. No chart digitization."
                if al
                else "Section 3.4 text. Preserved printed ± without a statistical interpretation. No chart digitization."
            ],
        }

    add(
        BARE,
        "sigma_uts",
        "295.31",
        "MPa",
        "3",
        "Table 1 p. 4, tensile strength. §3.1 p. 8, unnotched mean.",
        "Maximum load divided by original gross area. Adapted tensile procedure.",
        AL_TEST,
        "extrusion axis unknown",
    )
    add(
        BARE,
        "apparent_tensile_modulus",
        "70.72",
        "GPa",
        "2",
        "Table 1 p. 4, tensile modulus. §3.1 p. 8, unnotched mean.",
        "Initial linear slope of nominal engineering stress versus extensometer strain. Fit interval unspecified. Specimen response only.",
        AL_TEST,
        "extrusion axis unknown|apparent modulus",
    )
    for cid, value in ((CENTRE, "249"), (TOP, "145")):
        position = POSITIONS[cid]
        add(
            cid,
            "sigma_uts",
            value,
            "MPa",
            "10",
            f"§3.4 p. 16, transverse UTS, {position}.",
            "No sample count or scatter definition. "
            + (
                "The abstract uses ambiguous language relative to growth. Section 3.4 identifies transverse UTS and Fig. 18 supports that assignment."
                if cid == CENTRE
                else "Direction disputed. The abstract identifies the growth axis, whereas §3.4 reports transverse UTS."
            ),
            {**CU_TEST, "position": position},
            "feed wire grade only|uncertainty definition unknown|"
            + (
                "abstract direction ambiguous"
                if cid == CENTRE
                else "direction disputed"
            ),
        )
    if len(details) != 4 or len(tables["row_holds"]) != 1:
        raise ValueError("Unexpected supplementary observation controls")
    return {
        "tables": tables,
        "row_details": details,
        "support": {},
        "credits": {
            sid: dict(
                credit,
                license="CC BY 4.0",
                license_url=LICENSE,
                doi=SOURCES[sid]["doi"],
            )
            for sid, credit in CREDITS.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw", type=Path, help="Check both cached article PDFs with PyMuPDF"
    )
    parser.add_argument(
        "--write", action="store_true", help="Restore the reviewed pack only"
    )
    args = parser.parse_args()
    if args.raw:
        check_pdfs(args.raw)
    content = (
        json.dumps(
            build(), indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
        )
        + "\n"
    ).encode()
    digest = sha256(content).hexdigest()
    print("Supplement SHA-256", digest)
    if digest != SUPPLEMENT_SHA256:
        raise ValueError("Review the supplementary controls and pin")
    if args.write:
        PACK.write_bytes(content)
    if PACK.read_bytes() != content:
        raise ValueError("Pack differs from the reviewed supplementary controls")
    print("Verified four supplementary tensile results, including one direction hold")


if __name__ == "__main__":
    main()
