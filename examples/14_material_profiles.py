"""Choose a treatment and follow its evidence through a temperature sweep."""

import opensolids as osl
from opensolids.units import UREG


def main():
    for c in osl.conditions("CuCrZr", process="LPBF"):
        print(c.id, c.state, c.properties)

    copper = osl.get("obs:lt-cucrzr-lpbf-da")
    result = copper.estimate("k", UREG.Quantity(77, "K"))
    print(copper.id, result.value, result.units, result.method)
    for row in result.records():
        print(row.value, row.unit, row.basis, row.locator)

    coverage = copper.check_coverage((20, 293), ["k", "sigma_y"])
    print(coverage["analyses"]["steady_thermal"])
    print("Yield support in K", coverage["properties"]["sigma_y"]["points_K"])

    # Keep the same condition even if a different one has data above 293 K.
    temperatures = [200, 293, 293.01, 293.15]
    for t, item in zip(temperatures, copper.sweep("k", temperatures, missing="none")):
        print(t, item.value if item else "gap")

    # This is another experiment at a different aging temperature and time.
    other = osl.get("ref:cucrzr-lpbf-dat-zheng")
    print(other.id, other.estimate("k", UREG.Quantity(25, "degC")))


if __name__ == "__main__":
    main()
