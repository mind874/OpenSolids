"""Export every contributor to a diffusivity profile at its original test temperatures.

Run python examples/18_diffusivity_inputs.py or add --steel for the 316L table.
Each build retains its own identity. The steel readings share one condition and setpoint.
"""

import argparse
import csv
import sys

import opensolids as osl
from opensolids.units import UREG


def inputs(steel=False):
    if steel:
        profiles = ("obs:tm-lens-316l",)
        temperatures = [40.2, 60.2, 80.2]
    else:
        profiles = tuple(
            "obs:tm-lpbf-" + code for code in ("42-6", "42-7", "42-8", "84-1", "84-2")
        )
        temperatures = [25, 100, 200, 300, 400, 500, 600, 700]

    grid = UREG.Quantity(temperatures, "degC")
    for name in profiles:
        metal = osl.get(name)
        traces = metal.sweep("diffusivity", grid, units="mm^2/s")
        for t, trace in zip(temperatures, traces, strict=True):
            if trace.method != "point" or trace.proxy:
                raise ValueError("Expected a value at the test temperature")
            for row in trace.records():
                if (
                    row.unit != trace.units
                    or row.T_K != trace.temperature_K
                    or row.held
                ):
                    raise ValueError(
                        "Check original units, coordinate and review status"
                    )
                yield {
                    "profile": metal.id,
                    "T_C": t,
                    "T_K": row.T_K,
                    "condition_id": row.condition_id,
                    "table_row": row.history.get("table_data_row", ""),
                    "basis": row.basis,
                    "input_mm2_s": row.original["value"],
                    "profile_value_mm2_s": trace.value,
                    "chart_allowance_mm2_s": row.history.get("figure", {}).get(
                        "reading_allowance_mm2_s", ""
                    ),
                    "row_id": row.row_id,
                    "source": "https://doi.org/" + row.source.doi,
                    "locator": row.locator,
                    "version": trace.code_version,
                }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--steel", action="store_true", help="Use the LENS 316L coupons"
    )
    rows = list(inputs(parser.parse_args().steel))
    out = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)


if __name__ == "__main__":
    main()
