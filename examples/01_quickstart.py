"""Read a published fit and inspect one orientation of a printed alloy."""

import opensolids as osl


def main() -> None:
    aluminum = osl.material("al-6061-t6")
    fit = aluminum.curve("k")
    print(
        f"{aluminum.name} · conductivity fit from {fit.valid_T_min:g} to {fit.valid_T_max:g} K"
    )
    print(f"At 77 K, k = {aluminum.k(77):.2f} W/(m·K)")
    print("Young's modulus at 77 and 293 K in GPa", aluminum.E([77, 293], units="GPa"))

    # The exact set of supported temperatures can differ by property.
    printed = osl.material("alsi10mg-lpbf-sr-0deg")
    print(printed.name, printed.condition)
    print("E setpoints in K", printed.curve("E").temperatures)
    print("Yield setpoints in K", printed.curve("sigma_y").temperatures)

    result = printed.evaluate("E", 398.15, units="GPa", purpose="reference")
    error = result.uncertainty[0]
    print(
        f"At {result.temperature_K:g} K, E = {result.value:g} ± {error['value']:g} "
        f"{result.units} ({error['kind']})"
    )
    print(result.sources[0].url_or_citation_id, result.evidence[0]["locator"])


if __name__ == "__main__":
    main()
