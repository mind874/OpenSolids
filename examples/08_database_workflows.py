"""Find an observed result and inspect its method, temperature and review status."""

from collections import Counter

import opensolids as osl
from opensolids.units import UREG


def main() -> None:
    db = osl.observations.bundled()
    # Results retain the pack of origin. Multiple rows may come from one specimen.
    for pack, count in sorted(Counter(r.pack_id for r in db.find()).items()):
        print(f"{pack:14} {count:4} rows, {len(db.find(pack_id=pack, held=True))} held")

    # Keep the dynamic measurement method and bar ID attached to each value.
    for material in ("SS316L", "IN718"):
        bars = db.discover(
            material=material,
            route="LPBF",
            property="E",
            method="dynamic_flexural",
            temperature=1073.15,
        )
        for bar in bars:
            print(
                bar.pack_id,
                bar.condition_id,
                bar.condition.orientation,
                bar.held_count,
                "held",
            )
    row = db.get(condition_id="ss-bam-st-t-30-v-1", property="E", temperature=1073.15)
    print(row.specimen_id, row.method, row.T_K, "K", row.value, row.unit)
    print(row.source.url, row.locator, row.review_status)
    held = db.get(condition_id="ss-bam-st-w-50-v-1", property="E", temperature=1073.15)
    print("Held specimen", held.specimen_id, dict(held.holds))

    # This heat of wrought SS316 is separate from the SS316L experiment above.
    conductivity = db.get(
        pack_id="steel",
        specimen_id="3A",
        property="k",
        temperature=UREG.Quantity(33, "degF"),
    )
    print(
        conductivity.condition.grade,
        conductivity.history["heat"],
        conductivity.method,
        conductivity.value_SI,
        conductivity.unit_SI,
    )

    # The density used in this source calculation is a room-temperature measurement.
    thermal = db.get(condition_id="lc-akwaboa-7", property="k", temperature=473.15)
    print(thermal.history["equation"], thermal.uncertainty_kind)
    for key, uid in thermal.history["input_row_ids"].items():
        if uid is None:
            print(key, "No readable input marker")
            continue
        item = db.get(uid)
        print(item.method, item.temperature_kind, item.T_K, item.value, item.unit)

    # RT without a number and an unspecified temperature are different filters.
    for material, temperature in (("C110", "unknown"), ("CuCrZr", "RT")):
        for sample in db.find(
            material=material, temperature=temperature, property="sigma_y"
        ):
            print(
                sample.condition_id, sample.temperature_kind, sample.value, sample.unit
            )

    # AM Bench supplies distinct engineering and true-stress results on one specimen.
    for key in ("sigma_uts", "sigma_uts_true"):
        result = db.get(
            pack_id="ambench", specimen_id="90-XY.17-4", property=key, temperature="RT"
        )
        print(
            result.specimen_id,
            result.property,
            result.review_status,
            dict(result.holds),
        )

    # Reported compression flow stress depends on true strain and rate.
    for flow in db.find(pack_id="reports", condition_id="t6-casem-frame"):
        print(
            flow.condition.grade,
            flow.condition.state,
            flow.basis,
            flow.property,
            flow.value,
            flow.unit,
            flow.notes,
        )


if __name__ == "__main__":
    main()
