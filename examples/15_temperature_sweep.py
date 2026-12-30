"""Write an SI property table for a thermal model to stdout.

Run python examples/15_temperature_sweep.py > wall.csv to save the example.
The as-deposited 718 study used separate specimens for different methods.
Its profile linearly interpolates within 323.15–1173.15 K.
"""

import csv
import sys

import opensolids as osl


def main():
    wall = osl.get("Inconel 718 as-deposited")
    temperatures = [473.15, 500.0, 673.15, 873.15]  # K
    source = "curated-public-src:ni-718-thermal"

    # These arrays can go straight into a Python calculation. Selecting the
    # source keeps every call within the study, even if the profile grows.
    k = wall.k(temperatures, source=source)
    cp = wall.cp(temperatures, source=source)
    rho = wall.rho(temperatures, source=source)

    table = csv.writer(sys.stdout, lineterminator="\n")
    table.writerow(
        ["T_K", "k_W_mK", "cp_J_kgK", "rho_kg_m3", "k_method", "source", "version"]
    )
    for t, conductivity, heat, density in zip(temperatures, k, cp, rho, strict=True):
        # The 500 K row falls between two published temperatures.
        trace = wall.estimate("k", t, source=source)
        table.writerow(
            [
                t,
                conductivity,
                heat,
                density,
                trace.method,
                trace.source.url,
                trace.code_version,
            ]
        )


if __name__ == "__main__":
    main()
