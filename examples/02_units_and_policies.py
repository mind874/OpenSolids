"""Convert absolute temperatures and inspect the temperature used for evaluation."""

import opensolids as osl
from opensolids.units import UREG


def main() -> None:
    # Construct offset temperatures explicitly. Plain temperatures mean kelvin.
    sample = osl.material("in718-lpbf-as-deposited")
    t = UREG.Quantity(50, "degC")
    print(f"{sample.id} at {t} ({t.to('K')})")
    print(
        f"D = {sample.diffusivity(t):.6g} m²/s = "
        f"{sample.diffusivity(t, units='mm^2/s'):.6g} mm²/s"
    )

    # 320 K exceeds the 6061 fit and falls between CuCrZr setpoints.
    for name in ("al-6061-t6", "cucrzr-lpbf-bhandari"):
        material = osl.material(name)
        for policy in ("raise", "clamp", "extrapolate"):
            print(f"{name:24} {policy:12}", end=" ")
            try:
                result = material.evaluate("k", 320, purpose="reference", policy=policy)
            except ValueError as exc:
                print("Request refused.", exc)
            else:
                print(
                    f"{result.temperature_K:g} K requested, "
                    f"{result.evaluated_temperature_K:g} K evaluated, "
                    f"k = {result.value:.3f} {result.units}, clamped={result.clamped}"
                )


if __name__ == "__main__":
    main()
