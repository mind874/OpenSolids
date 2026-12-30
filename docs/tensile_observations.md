# Additive tensile measurements by condition

`observations.tensile()` supplies **92 records** from **17 conditions** in four studies. The pack has 80 measured results and 12 fitted exponents. Two CuCrZr strengths carry review holds. Numerical temperatures retrieve 26 results. The other 66 require the `"RT"` label when filtering by temperature. Every result retains a stable row ID, condition, source, method, original quantities, conversion and review status.

```python
from opensolids import observations
from opensolids.units import UREG

db = observations.tensile()
slope = db.get(specimen_id="PBF-LB/M 17", property="E",
               temperature=UREG.Quantity(650, "degC"))
assert slope.method == "tensile_elastic_slope"
assert (slope.value, slope.unit, slope.value_SI) == (155, "GPa", 155e9)
assert slope.n == 1 and slope.uncertainty is None

yield_s9 = db.get(condition_id="gc-mahtabi-s9", property="sigma_y", temperature="RT")
assert (yield_s9.value, yield_s9.unit, yield_s9.n) == (261, "MPa", 12)
assert not db.find(condition_id="gc-mahtabi-s9", temperature=298.15)
assert len(db.find(hold_id="biffi-curve")) == 2
```

```sh
opensolids observations --tensile --material IN718 --specimen-id "PBF-LB/M 17"
opensolids observations --tensile --material GRCop-84 --temperature RT --property sigma_y
opensolids observations --tensile --held --discover
```

## GRCop-42 and GRCop-84

[Mahtabi et al., Table II, p. 9979](https://doi.org/10.1007/s11837-025-07787-0) give one row per tensile group. The 60 entries represent five quantities per group. They share the same specimens. Machined flat specimens were tested at room temperature along the build direction. The authors used ASTM E8, specifying an initial strain rate of 0.015 s⁻¹ up to the 0.2% offset yield determination and then 0.01 in/min. Post-build heat treatment is unspecified.

| Group IDs | Alloy and process | Specimens per group | Rows |
| --- | --- | ---: | ---: |
| S1–S8 | GRCop-42, LPBF | 12 | 40 |
| S9, S10 | GRCop-84, LPBF | 12 | 10 |
| S11, S12 | GRCop-42, laser powder DED | 4 | 10 |

- `sigma_y`, `sigma_uts`, `E` and `elongation` retain the 48 reported ± quantities. The statistical definition is unspecified. Table I labels builds numerically. The association with Table II groups is inferred by order and process. No coupon-level chemistry is established.
- `strain_hardening_exponent` uses `method="hollomon_fit"`. This dimensionless exponent relates true stress and strain in Eq. 1. Here `row.n` is the group size and `row.value` is the exponent. The fit window and the number of specimens contributing to that fit are unknown.
- LPBF GRCop-42 group means have equal reported sample sizes. The eight elongations average 38.02375% and the exponents average 0.20025. The adjacent prose reports 37.4% and 0.198. Both pooled summaries are excluded. The S5 elongation remains 19.83 ± 10.41%. No indentation-based prediction is included.

## Inconel 718

[Sonntag et al., §§2.1–2.2 and Table 5](https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/adem.202302122) give two vertical LPBF specimens each at **20 and 650 °C**. They were annealed on the plate, solution treated and aged. `condition.state` retains the sequence, and `notes` records test rate and extensometer length. The specimen ID includes the PBF-LB/M prefix. Specimen 20 has a separate hot-rolled namesake. Only LPBF measurements are included.

`E` here is the slope of the elastic portion of stress versus percentage extension, `m_E`. Keep it separate from the [BAM dynamic measurements](observations.md#one-bar-at-one-temperature). The remaining columns give 0.2% proof strength, engineering UTS, elongation after fracture and reduction of area. The original IN718 property key is `reduction_area`. The [316L service study](service_observations.md) uses `reduction_of_area`. The explorer identifies the alloy next to each label. The two 20 °C proof strengths match the two reported hot-rolled values exactly. Both LPBF values are retained as printed. No uncertainty is assigned.

The stated 10–45 µm powder range conflicts with d90 of 57.07 µm. Nominal powder and measured bulk Nb differ (5.19 and 4.38 mass%). Treat IN718 as the authors’ identification. The publisher HTML and [version-of-record license metadata](https://api.crossref.org/works/10.1002/adem.202302122) were checked. The [transcription](../tools/data/sonntag2024.json) stores specimen number, temperature in °C, slope in GPa, proof stress and UTS in MPa, then elongation and reduction of area in percent. Its SHA-256 covers these four rows including the final newline. The original article file was unavailable and the `file unverified` flag remains.

## CuCrZr

[Biffi et al., pp. 146–149](https://d-nb.info/1330136861/34#page=6) describe XY LPBF dogbones tested at room temperature and 3.3 × 10⁻⁴ s⁻¹. Heat treatment comprised 1 h at 1000 °C, a water quench, 5 h at 580 °C and air cooling. No yield offset, tensile replicate count or aggregation basis is assumed. The optimization settings discussed for microstructure and thermal work are not assigned to these specimens.

| Condition | Printed yield (MPa) | Printed elongation | Printed UTS (MPa) | Fig. 6 peak, approximate (MPa) |
| --- | ---: | ---: | ---: | ---: |
| `lc-biffi-ab` | 167 | 31% | 230 | 243 |
| `lc-biffi-ht` | 141 | 22% | 265 | 260 |

Both UTS rows retain `biffi-curve`. Each plotted curve might show a single specimen. The paper does not explain the relationship between the plot and printed strengths. Peaks were checked on the 0–400 MPa axis, away from the crossing. The numerical peak readings are diagnostics only. The separate conductivity plot has a directional conflict and is excluded.

## AlSi10Mg

[Di Egidio, Morri and Ceschini, METAL 2022, Figure 1a–c](https://doi.org/10.37904/metal.2022.4433) supply six printed mean results for two LPBF conditions at 200 ± 5 °C. A 30-minute ramp and 30-minute hold preceded testing at 0.0033 s⁻¹. There were at least four tests per group, with no exact count, orientation or yield offset specified. The ±5 °C describes temperature control. Retrieval uses the nominal setpoint.

| Condition | Heat treatment | Yield (MPa) | UTS (MPa) | Elongation |
| --- | --- | ---: | ---: | ---: |
| `as-di-t5` | Age 4 h at 160 °C | 144 | 160 | 6.2% |
| `as-di-t6r` | Solution 10 min at 510 °C, water quench, age 6 h at 160 °C | 129 | 133 | 11.4% |

[Di Egidio, Ceschini, Morri and Zanni, Metals 2023, Figure 8](https://www.mdpi.com/2075-4701/13/2/263) repeat these means and label the bars as standard deviations. Five SDs are **approximate digitizations**. T5 UTS is withheld only for the SD because the bar is too short. The `history` field retains the axis calibration, pixel positions and reading allowance. That allowance describes figure reading precision, separately from the experimental spread. The 2023 results contribute no additional tests.

## Reproduction and attribution

The [builder](../tools/tensile_observations.py) compares source fields against independent controls and the reviewed database. Using the original local inputs, run `python tools/tensile_observations.py --raw .research-work`. It checks Table II cells, the CuCrZr graph, aluminum bar geometry, repeat uncertainty caps and the IN718 license record. The [release guide](release.md) describes the optional archive. All four studies and the supporting figure use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain the [full author credits, original sources and adaptation notes](../NOTICE.md). No article, source image or external laboratory dataset is required at runtime.
