"""Check support before comparing exact conductivity references at a common T."""

import opensolids as osl


def main() -> None:
    # Test temperatures in kelvin. Do not substitute a nearby result for a gap.
    temperatures = (200, 298.15, 323.15, 700.0, 873.15)
    conditions = (
        "cucrzr-lpbf-bhandari",
        "cucrzr-lpbf-sat-zheng",
        "in718-lpbf-as-deposited",
        "in625-lpbf-bhandari",
        "grcop-42-lpbf-ab-k",
        "alsi10mg-lpbf-sr-0deg",
    )
    print("Conductivity in W/(m·K) at the indicated K, for reference only")
    print(f"{'Condition':26}", *(f"{t:>9g}" for t in temperatures))
    for name in conditions:
        mat = osl.material(name)
        if "k" not in mat.available_properties():
            print(f"{name:26}  property unavailable")
            continue
        support = mat.curve("k").temperatures
        cells = []
        for t in temperatures:
            if t not in support:
                cells.append("—")
                continue
            result = mat.evaluate("k", t, purpose="reference")
            basis = result.evidence[0]["basis"]
            cells.append(f"{result.value:.3f}{basis[0].upper()}")
        print(f"{name:26}", *(f"{cell:>9}" for cell in cells))
    print("D = source-derived, M = measured, — = no point at that temperature.")
    print(
        "Use example 03 to inspect processing and source uncertainty before comparison."
    )


if __name__ == "__main__":
    main()
