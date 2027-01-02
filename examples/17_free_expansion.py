"""Estimate free extension from mean CTE. Run with > extension.csv to save.

The published mean coefficients refer to 20 °C and selected cycled LPBF
specimens. This does not model constraint, stress, creep or a local CTE.
"""

import csv
import sys

import opensolids as osl
from opensolids.units import UREG


def main():
    initial_mm = 100
    endpoints = UREG.Quantity(list(range(100, 851, 50)), "degC")
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(
        [
            "profile",
            "T_C",
            "T_K",
            "reference_K",
            "alpha_mean_per_K",
            "initial_mm",
            "extension_mm",
            "source",
            "row_ids",
            "version",
        ]
    )
    for grade in ("obs:sx-42-1", "obs:sx-84-1"):
        rows = osl.get(grade).sweep("alpha_mean", endpoints, source="sx-chen")
        for celsius, row in zip(endpoints.magnitude, rows, strict=True):
            if (
                row.reference_K != 293.15
                or row.units != "1/K"
                or row.method != "point"
                or row.proxy
            ):
                raise ValueError("Check the coefficient definition and specimen group")
            strain = row.value * (row.temperature_K - row.reference_K)
            output.writerow(
                [
                    grade,
                    celsius,
                    row.temperature_K,
                    row.reference_K,
                    row.value,
                    initial_mm,
                    initial_mm * strain,
                    row.source.url,
                    "|".join(row.row_ids),
                    row.code_version,
                ]
            )


if __name__ == "__main__":
    main()
