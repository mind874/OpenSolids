"""Recheck units and recover each published numerical point from the installed API."""

import numpy as np

import opensolids as osl
from opensolids.units import CANONICAL_UNITS, UREG


def main() -> None:
    curves = points = 0
    for hit in osl.search():
        mat = osl.material(hit.id)
        for key in mat.available_properties():
            curve = mat.curve(key)
            unit = CANONICAL_UNITS[key]
            UREG.Quantity(1, curve.units).to(unit)
            curves += 1
            if curve.temperatures is None:
                # Sample both valid bounds of a fit without extrapolation.
                result = mat.evaluate(
                    key,
                    [curve.valid_T_min, curve.valid_T_max],
                    units=unit,
                    purpose="reference",
                )
                if not np.all(np.isfinite(result.value)):
                    raise ValueError(f"Invalid endpoints for {mat.id} {key}")
                continue
            result = mat.evaluate(
                key, curve.temperatures, units=unit, purpose="reference"
            )
            expected = [
                UREG.Quantity(float(r["value"]), r["unit"]).to(unit).magnitude
                for r in result.evidence
            ]
            np.testing.assert_allclose(
                result.value, expected, rtol=1e-12, atol=0, err_msg=f"{mat.id} {key}"
            )
            for index, row in enumerate(result.evidence):
                t = UREG.Quantity(float(row["temperature"]), row["temperature_unit"])
                np.testing.assert_allclose(
                    result.temperature_K[index], t.to("K").magnitude, rtol=0, atol=1e-10
                )
                if row["uncertainty"]:
                    error = UREG.Quantity(float(row["uncertainty"]), row["unit"])
                    np.testing.assert_allclose(
                        result.uncertainty[index]["value"],
                        error.to(unit).magnitude,
                        rtol=1e-12,
                        atol=0,
                    )
            points += len(expected)
    print(
        f"Checked {curves} property models and converted {points} source points to SI."
    )

    # Compare with the reported conductivity using rounded inputs from Table A1.
    sample = osl.material("in718-lpbf-as-deposited")
    t = sample.curve("k").temperatures
    calculated = sample.diffusivity(t) * sample.rho(t) * sample.cp(t)
    reported = sample.k(t)
    print(
        "Maximum relative difference using D × ρ × cp",
        f"{np.max(np.abs(calculated / reported - 1)):.3%}",
    )
    print("Only released setpoints are checked. See the source notes for exclusions.")


if __name__ == "__main__":
    main()
