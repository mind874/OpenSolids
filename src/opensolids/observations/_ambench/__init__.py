"""Matched individual NIST AM Bench 2022 Alloy 625 results."""

from .._load import _catalog, _pack

AMBENCH_SHA256 = "a52f0bc963707354eaefd35320d29c2efc38c59160340acc1166c563ad19db07"


def ambench():
    """Open eight LPBF 625 scan and orientation groups from a single build."""
    pack = _pack("_ambench/ambench.json", AMBENCH_SHA256)
    details = {}
    for row in pack["tables"]["observations"]:
        engineering = row["property"] == "sigma_uts"
        fields = row["locator"].split(" | ")
        specimen = fields[1].split("/")[1] if engineering else fields[-1]
        steps = (
            "Engineering UTS from peak force in N divided by original width and thickness in mm. Rounded to 0.001 MPa."
            if engineering
            else "Individual NIST workbook result on the true stress-strain basis. No conversion to engineering stress."
        )
        details[row["row_id"]] = {
            "method": "uniaxial_tensile",
            "specimen_id": specimen,
            "history": pack["specimens"][specimen],
            "transformations": [
                steps,
                "Compared engineering UTS with true UTS times exp(-true strain at UTS). All rows held for discrepancies above 0.001 MPa.",
            ],
        }
    pack["row_details"] = details
    return _catalog(pack, AMBENCH_SHA256, "ambench")
