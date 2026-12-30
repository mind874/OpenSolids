"""Browse a metal, take a reading, then check which condition supplied it."""

import opensolids as osl
from opensolids.units import UREG


def main():
    print("Additive options", *osl.profiles(process="AM"), sep="\n  ")

    copper = osl.get("CuCrZr AM")
    print("CuCrZr conductivity at 500 K", copper.k(500), "W/(m·K)")

    heat = copper.estimate("cp", 473.15)
    for row in heat.records():
        print(row.value, row.unit, row.basis, row.locator)

    # Pick a broad profile when a single test condition lacks a property.
    aluminum = osl.get("6061 AM")
    for key, reading in aluminum.at(300).items():
        print(key, reading)
        if reading.proxy:
            print("  Approximation:", reading.proxy)

    # Keep one dataset across the sweep. This source is a conventional proxy.
    for t in (300, 400, 500):
        fixed = aluminum.estimate("k", t, source="rong-6061")
        print(fixed.temperature_K, fixed.value, fixed.units, fixed.proxy)

    # Keep provenance with the value. Request absolute temperature in another scale.
    printed = osl.get("A6061-RAM2 HIP T62")
    result = printed.estimate("k", UREG.Quantity(25, "degC"))
    print(result.value, result.units, result.method)
    print(result.source.condition, result.source.locator, result.source.url)

    # Each profile can have different coverage. Missing data never implies zero.
    for name in ("6061-T6", "6061-T6511", "6061 AM", "A6061-RAM2"):
        profile = osl.get(name)
        print(name, profile.available_properties(500))


if __name__ == "__main__":
    main()
