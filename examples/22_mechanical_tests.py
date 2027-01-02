"""Inspect actual loading records without fitting a material law."""

import opensolids as osl


def main():
    build = osl.get("obs:ni-625-b2-x-0")
    (curve,) = build.stress_strain("RT", specimen_id="0-X.01-1")
    print(curve.specimen_id, curve.loading, curve.nominal_rate_per_s)
    for strain, stress, plastic in zip(
        curve.strain, curve.stress_Pa, curve.plastic_strain()
    ):
        print(
            "True strain, true stress (MPa), true plastic strain",
            strain,
            stress / 1e6,
            plastic,
        )

    for hours in (0, 10, 20):
        plate = osl.get(f"obs:dlr19-cucrzr-800k-{hours}h")
        (trace,) = plate.stress_strain(800)
        print(plate.id, trace.specimen_id, len(trace.strain), trace.notes)

    strip = osl.get("obs:dur-al-l1")
    for result in strip.fatigue_tests("RT"):
        status = "runout" if result.right_censored else "failure"
        print(
            result.specimen_id,
            status,
            result.count,
            result.count_unit,
            result.cycles,
            "cycles",
        )

    # Explicit power-law fit, with different stress bounds in each treatment.
    for name, stress in [("ar", 170e6), ("935", 73e6)]:
        rod = osl.get("obs:degroh07-cucrzr-" + name)
        fit = rod.creep_rate_fit(773.15)
        print(rod.id, fit.stress_range_Pa, "Pa", fit.rate(stress), "1/s")
    bar = osl.get("obs:dur-718-lpbf-x")
    for test in bar.creep_tests(863.15):
        print(
            test.specimen_id, test.initial_stress_Pa / 1e6, "MPa", test.rupture_s, "s"
        )
    # A rupture test does not supply a time-dependent creep law.
    print(
        bar.check_coverage((863.15, 863.15), ["creep"])["properties"]["creep"][
            "reasons"
        ]
    )


if __name__ == "__main__":
    main()
