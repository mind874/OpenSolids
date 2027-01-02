"""Export the values and provenance for the low-temperature field guide.

Use --printed to compare LPBF CuCrZr treatments, --nickel for 718 conductivity
or --slm for the aged 718 build and --tension for the cold tensile comparison. The default is conventional
CuCrZr conductivity. Temperatures are kelvin.
"""

import argparse
import csv
import sys

import opensolids as osl

NIST = "nist-cryo-src:inconel-718"


def conductivity(nickel=False):
    """Each trace has one source. Never connect temperatures across conditions."""
    sources = (
        ((NIST, "ref:in718-nist"), ("lt-hust", "obs:lt-in718-age-hardened"))
        if nickel
        else (
            ("vonka-x", "table:vonka-x"),
            ("vonka-h", "table:vonka-h"),
            ("vonka-a", "table:vonka-a"),
            ("lt-umezawa", "obs:lt-cucrzr-cr20"),
        )
    )
    for source, ident in sources:
        metal = osl.get(ident)
        curve = next(d for d in metal.datasets if d.key == "k")
        temperatures = curve.temperatures
        if source == NIST:
            start, end = temperatures
            temperatures = list(range(int(start), int(end) + 1))
        for point in metal.sweep("k", temperatures, source=source):
            if point.proxy or point.source.identifier != source:
                raise ValueError("Unexpected substitution")
            yield {
                "material": metal.id,
                "source": source,
                "condition": point.source.condition,
                "T_K": f"{point.temperature_K:g}",
                "k_W_mK": f"{point.value:.10g}",
                "basis": point.input_basis[0],
                "method": point.method,
                "row_id": "|".join(point.row_ids),
                "url": point.source.url,
                "revision": point.revision,
                "version": point.code_version,
            }


def printed():
    """Export the four shared comparison temperatures and the 77 K tensile means."""
    for treatment in ("saa", "sa", "da", "ab"):
        metal = osl.get("obs:lt-cucrzr-lpbf-" + treatment)
        for prop, temps in (
            ("k", (20, 40, 77, 90)),
            ("sigma_y", (77,)),
            ("sigma_uts", (77,)),
        ):
            for t in temps:
                result = metal.estimate(prop, t)
                (r,) = result.records()
                if r.held or r.source_id != "lt-kim" or result.proxy or r.T_K != t:
                    raise ValueError("Unexpected input to the LPBF comparison")
                yield {
                    "profile": metal.id,
                    "treatment": r.history["treatment_code"],
                    "condition_id": r.condition_id,
                    "T_K": t,
                    "property": prop,
                    "value": r.original["value"],
                    "unit": r.unit,
                    "statistic": r.statistic,
                    "n": r.n,
                    "reported_error": r.original.get("uncertainty"),
                    "error_kind": r.original.get("uncertainty_kind"),
                    "basis": r.basis,
                    "source": r.source_id,
                    "row_id": r.row_id,
                    "locator": r.locator,
                    "url": r.source.url,
                    "revision": result.revision,
                    "version": result.code_version,
                }


def tension():
    """Follow selected points to chart readings, batch results or individual tests."""
    for name, source, t in (
        ("obs:lt-cucrzr-cr20", "lt-umezawa", 4),
        ("obs:lt-cucrzr-cr20", "lt-umezawa", 77),
        ("obs:lt-cucrzr-21017", "lt-han", 77),
        ("obs:lt-in718-forged-transverse", "lt-tobler", 4),
        ("obs:lt-in718-ams5663-20k", "lt-ono-2006", 20),
        ("obs:lt-in718-forged-transverse", "lt-tobler", 76),
        ("obs:lt-in718-hot-forged", "lt-ono", 77),
        ("obs:lt-in718-lp-ded", "lt-ahmad", 78.15),
    ):
        metal = osl.get(name)
        for key in ("sigma_y", "sigma_uts"):
            result = metal.estimate(key, t, source=source, units="MPa")
            for r in result.records():
                if r.held or r.T_K != t or r.property != key or result.proxy:
                    raise ValueError("Unexpected evidence in strength comparison")
                yield {
                    "material": metal.id,
                    "condition_id": r.condition_id,
                    "T_K": t,
                    "temperature": r.original["temperature"],
                    "scale": r.original["temperature_unit"],
                    "property": key,
                    "value": r.original["value"],
                    "unit": r.unit,
                    "basis": r.basis,
                    "statistic": r.statistic,
                    "profile_MPa": f"{result.value:.8g}",
                    "row_id": r.row_id,
                    "source": r.source_id,
                    "url": r.source.url,
                    "locator": r.locator,
                    "version": result.code_version,
                }


def slm():
    """Export each of the thermal profile inputs with its original units."""
    metal = osl.get("obs:in718-lpbf-aged-weiss")
    for key, unit in (("k", "W/(m*K)"), ("cp", "J/(kg*K)"), ("eps_th", "um/m")):
        (series,) = [s for s in metal.describe()["series"] if s["key"] == key]
        for point in metal.sweep(
            key, series["temperatures"], units=unit, source="lt-weiss"
        ):
            (r,) = point.records()
            if r.held or point.proxy or r.T_K != point.temperature_K:
                raise ValueError("Expected one unheld profile input")
            yield {
                "property": key,
                "T_K": r.T_K,
                "value": f"{point.value:.10g}",
                "unit": unit,
                "original_value": r.original["value"],
                "original_unit": r.unit,
                "reference_K": r.reference_K,
                "basis": r.basis,
                "method": r.method,
                "orientation": r.condition.orientation,
                "condition_id": r.condition_id,
                "row_id": r.row_id,
                "source": r.source_id,
                "locator": r.locator,
                "url": r.source.url,
                "revision": r.revision,
                "version": point.code_version,
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--nickel", action="store_true", help="IN718 thermal conductivity"
    )
    mode.add_argument(
        "--tension", action="store_true", help="Cold tensile tests on both alloys"
    )
    mode.add_argument(
        "--printed", action="store_true", help="LPBF CuCrZr by heat treatment"
    )
    mode.add_argument("--slm", action="store_true", help="Aged LPBF 718 thermal inputs")
    args = parser.parse_args()
    if args.slm:
        data = slm()
    elif args.printed:
        data = printed()
    elif args.tension:
        data = tension()
    else:
        data = conductivity(args.nickel)
    rows = list(data)
    out = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)


if __name__ == "__main__":
    main()
