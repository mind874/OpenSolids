"""Find a specific processing route and trace conductivity back to its table."""

import opensolids as osl


def main() -> None:
    for hit in osl.search(family="CuCrZr", route="LPBF", required_properties=["k"]):
        print(hit.id, hit.state, hit.orientation)

    # Select a named condition. The first search result has no special status.
    result = osl.evaluate("cucrzr-lpbf-sat-zheng", "k", 298.15, purpose="reference")
    row = result.evidence[0]
    error = result.uncertainty[0]
    print(result.material_id, result.provenance["condition"])
    print(f"{row['basis']} k = {result.value:g} ± {error['value']:g} {result.units}")
    print(error["kind"], row["notes"])
    print(row["row_id"], row["locator"], row["flags"])
    for source in result.sources:
        print(source.title, source.url_or_citation_id)
        print(source.license_notes)
    print("Data revision", result.data_revision)

    # Requests without a suitable record stay visible on demand.
    for hit in osl.search(family="Al6061-T6511", include_unavailable=True):
        print(hit.id, hit.unavailable_reason or hit.property_coverage)


if __name__ == "__main__":
    main()
