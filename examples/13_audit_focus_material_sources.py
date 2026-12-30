"""Trace every bundled test family and its reference coverage by exact condition."""

from collections import defaultdict

import opensolids as osl


def reference_support(hit):
    if hit.unavailable_reason:
        print(hit.id, hit.unavailable_reason)
        return
    mat = osl.material(hit.id)
    print(mat.id, "reference data revision", hit.data_revision)
    for key in mat.available_properties():
        curve = mat.curve(key)
        if curve.temperatures is None:
            print(mat.id, key, "fit in K", curve.valid_T_min, curve.valid_T_max)
            continue
        result = mat.evaluate(key, curve.temperatures, purpose="reference")
        print(mat.id, key, result.units, result.sources[0].url_or_citation_id)
        for row in result.evidence:
            print(
                f"  {row['T_K']:g} K  {row['value_SI']:g}  "
                f"{row['basis']}  {row['row_id']}  {row['locator']}"
            )


def main() -> None:
    db = osl.observations.bundled()
    groups = defaultdict(list)
    for hit in db.discover():
        groups[hit.condition.material].append(hit)
    print("Combined observation revision", db.revision)
    for family in sorted(set(groups) | {"C101", "GRCop-42"}):
        print(f"\n{family}")
        for ref in osl.search(family=family, include_unavailable=True):
            reference_support(ref)
        for hit in groups[family]:
            condition = hit.condition
            print(hit.pack_id, hit.source_id, hit.condition_id, hit.methods)
            print(
                " ",
                condition.grade,
                condition.route,
                condition.state,
                condition.orientation,
                f"\n  {len(hit.row_ids)} observations including {hit.held_count} held",
                f"\n  {hit.room_temperature_count} RT and "
                f"{hit.unknown_temperature_count} unknown temperature across all rows",
            )
            rows = db.find(
                pack_id=hit.pack_id,
                source_id=hit.source_id,
                condition_id=hit.condition_id,
            )
            holds = {rule: why for r in rows for rule, why in r.holds.items()}
            for rule, reason in sorted(holds.items()):
                print("  Hold", rule, reason)

    # C11000 identifies the EB-DED feed wire. The deposit has no local grade certificate.
    for result in db.find(material="C110", route="EB-DED", property="sigma_uts"):
        print(
            result.condition_id,
            result.condition.grade,
            result.temperature_kind,
            result.value,
            result.unit,
            result.uncertainty,
            result.uncertainty_kind,
            result.review_status,
            result.flags,
            result.row_id,
        )


if __name__ == "__main__":
    main()
