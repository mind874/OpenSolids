"""Compare the twelve GRCop-42 builds in NASA MPFR-22-008.

Run as a script for descriptive statistics or add --csv for the individual
build summaries. Each summary describes four tests. The powder charges
overlap, so the builds cannot be treated as independent random samples.
"""

import argparse
import csv
import statistics
import sys

import opensolids as osl

UNITS = {"sigma_y": "MPa", "sigma_uts": "MPa", "elongation": "%"}


def builds():
    for build in range(1, 13):
        metal = osl.get(f"study:barnes22-42-tension-{build}")
        for key, unit in UNITS.items():
            # Preserve the published RT label without assigning a temperature.
            value = metal.nominal(key, units=unit)
            (evidence,) = value["evidence"]
            yield {
                "version": osl.__version__,
                "condition_id": value["condition_id"],
                "build": build,
                "temperature": evidence["original_temperature"],
                "property": key,
                "value": value["value"],
                "units": unit,
                "original_value": evidence["original_value"],
                "original_unit": evidence["original_unit"],
                "statistic": evidence["statistic"],
                "specimens_per_build": evidence["n"],
                "yield_definition": evidence["yield_definition"],
                "locator": value["locator"],
                "source": value["url"],
                "source_sha256": value["source_sha256"],
                "dataset_hash": value["dataset_hash"],
                "condition_revision": value["condition_revision"],
            }


def summarize(rows):
    """Describe variation between printed builds, with equal weight per build."""
    rows = list(rows)
    for key, unit in UNITS.items():
        group = [r for r in rows if r["property"] == key]
        if (
            sorted(row["build"] for row in group) != list(range(1, 13))
            or len({row["condition_id"] for row in group}) != 12
            or any(
                row["units"] != unit
                or row["statistic"] != "build summary"
                or row["temperature"] != "RT"
                or row["specimens_per_build"] != 4
                for row in group
            )
        ):
            raise ValueError(f"Expected one RT {key} summary per build")
        values = [row["value"] for row in group]
        yield {
            "property": key,
            "units": unit,
            "builds": len(values),
            "min": min(values),
            "median": statistics.median(values),
            "max": max(values),
            "sample_sd": statistics.stdev(values),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="Print individual reports")
    rows = list(builds())
    if parser.parse_args().csv:
        writer = csv.DictWriter(
            sys.stdout, fieldnames=list(rows[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    else:
        print("GRCop-42 · M2 · room temperature · 12 sequential build summaries")
        print(
            f"{'Reported property':<22} {'Min':>8} {'Median':>8} {'Max':>8} {'SD':>8}"
        )
        for s in summarize(rows):
            label = f"{s['property']} ({s['units']})"
            print(
                f"{label:<22} {s['min']:8.2f} {s['median']:8.2f} "
                f"{s['max']:8.2f} {s['sample_sd']:8.2f}"
            )
        print("The SD describes these 12 reports. Within-build scatter is unavailable.")


if __name__ == "__main__":
    main()
