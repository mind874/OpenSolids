"""Prepare a property for an external solver, check support and save a snapshot."""

import json

import numpy as np

import opensolids as osl


def main():
    metal = osl.get("IN718 as-deposited")
    T = np.linspace(400.0, 900.0, 10001)
    check = metal.check_coverage((T[0], T[-1]), ["k", "cp", "rho"])
    if not check["analyses"]["transient_thermal"]["supported"]:
        raise RuntimeError(check["common"]["missing_K"])

    conductivity = metal.curve("k")
    values = conductivity(T)
    print("W/(m K)", values[0], values[-1])
    print("dk/dT at 500 K", conductivity.derivative(500))
    print("Integrated conductivity in W/m", conductivity.integral(T[0], T[-1]))
    print("Specific enthalpy change in J/kg", metal.enthalpy(T[-1], reference_K=T[0]))

    payload = json.dumps(metal.snapshot(), allow_nan=False)
    restored = osl.restore(json.loads(payload))
    np.testing.assert_array_equal(restored.k(T), values)
    print(restored.id, restored.revision, conductivity.dataset_hashes)


if __name__ == "__main__":
    main()
