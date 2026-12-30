# LPBF CuCrZr tensile and thermal data

`observations.cucrzr()` contains **75 observations from 19 conditions**. Nine have review holds. Direction, geometry, thermal history and test temperature are independent fields. The numerical [reference points](../materials/reference_points.csv) from other studies have different identities. These observations do not extend their ranges.

```python
from opensolids import observations as obs
from opensolids.units import UREG

db = obs.cucrzr()
strength = db.get(condition_id="lc-candela-1h", property="sigma_y")
assert (strength.value, strength.uncertainty, strength.unit, strength.n) == (377, 7, "MPa", 2)
assert strength.temperature_kind == "unknown" and strength.T_K is None

hot = UREG.Quantity(600, "degC")
test = db.get(condition_id="lc-xie-hot", property="sigma_uts", temperature=hot)
assert test.value_SI == 180e6 and "xie-conflict" in test.holds
assert not db.find(condition_id="lc-xie-hot", property="sigma_uts", temperature=hot, held=False)
```

## Candela and colleagues

[Tables 2 and 3, page 12](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf#page=12) cover horizontal and vertical specimens, as built or aged in nitrogen at 550 °C for 1, 3 or 6 h. **550 °C is a treatment temperature.** The test temperatures are unknown. Even a request for the label `RT` returns no rows from this source.

- Eight tensile groups give 32 means for UTS, yield, elongation and elastic modulus. The reported spread is a standard deviation across three specimens, except for two successful horizontal tests after one hour. The yield convention is unspecified.
- Eight separate thermal specimens give eight conductivity values in W/(m·K). Each averages three heat fluxes on one specimen. The reported ± type is unspecified.
- The two as-built directional UTS means are 258.36 and 212 MPa. Their mean is 235.18 MPa. The conclusion gives 253 MPa. Both table values retain `candela-average`. OpenSolids preserves each source number and creates no replacement mean.

## Xie and colleagues

[Sections 2 and 3, Figures 2, 3 and 11 and Table 4](https://www.sciencedirect.com/science/article/pii/S2238785425027139) describe an in-plane series after direct aging at 500 °C for 1 h and furnace cooling in nitrogen. Only markers for this study were selected. The three test arrangements have distinct condition IDs.

| Condition | Reported test setpoints in °C | Properties and limitations |
| --- | --- | --- |
| `lc-xie-rt` | 25 | EDM tensile bar. Laser extensometer. The figure supplies a numeric temperature. |
| `lc-xie-hot` | 100, 300, 500, 600, 700 | Machined bar in a Gleeble, five-minute hold, displacement measurement. Tensile results include four tests per group with unspecified aggregation. |
| `lc-xie-thermal` | 25, 100, 300, 500, 700, 900 | Laser flash diffusivity in mm²/s and derived conductivity in W/(m·K). DSC heat capacity in J/(g·K) starts at 100 °C. Heat-flow direction is unspecified. |

Of these 35 values, 18 are reported in the article and 17 are digitized. Each row gives the corresponding pixel coordinates, calibrated axes and comparison tolerance. The six yield values are digitizations with a ±10 MPa reading tolerance. Neither the offset convention nor experimental scatter can be recovered from that tolerance. Thermal rows distinguish the extraction method in `basis` from the physical basis in `history["underlying_basis"]`.

| Hold | Reason |
| --- | --- |
| `xie-peak` | The reported 25 °C UTS of 585 MPa agrees with the Figure 3 peak. The Figure 11a marker is near 566 MPa. |
| `xie-conflict` | The abstract and curve support 180 MPa at 600 °C. The recorded Table 4 comparison gives 199 MPa. Keep the conflict open for source clarification. |
| `xie-ablation` | The report describes ablation at 700 °C. All three tensile quantities are held. |
| `xie-extension` | The 700 °C elongation also has conflicting values, 3.8% in text versus about 8.7% in Figure 11c. |
| `xie-ambient` | The authors used a heat capacity from another source to calculate the 25 °C conductivity. That heat capacity is excluded. |
| `xie-inputs` | At 100 °C, the rounded inputs give about 329 W/(m·K) versus about 320 from Figure 2d. |

The thermal check uses the paper’s approximate Archimedes density of 8.85 g/cm³. Its test temperature is unspecified. It serves only as a check on the reported calculation. The inputs at 100 °C give 8,850 kg/m³ × 380 J/(kg·K) × 97.9 × 10⁻⁶ m²/s = 329.2377 W/(m·K). The additional digits show arithmetic, with no claim of measurement precision. For the four endpoints from 300 to 900 °C, the absolute differences are under 2 W/(m·K). No value is replaced by this calculation.

```python
k = db.get(hold_id="xie-inputs")
balance = k.history["thermal_balance"]
assert balance["density_control"]["temperature"] == "unspecified"
assert balance["implied_W_per_mK"] == 329.2377 and k.value == 320
assert not db.find(property="rho")
```

## Reproduction and credit

The source hashes cover the normalized [Candela transcription](../tools/data/candela2024.json) and [Xie controls](../tools/data/xie2025.json). The latter include individual SHA-256 hashes for the publisher images [2](https://ars.els-cdn.com/content/image/1-s2.0-S2238785425027139-gr2_lrg.jpg), [3](https://ars.els-cdn.com/content/image/1-s2.0-S2238785425027139-gr3_lrg.jpg) and [11](https://ars.els-cdn.com/content/image/1-s2.0-S2238785425027139-gr11_lrg.jpg). Full article bytes are unavailable. Every observation retains `file unverified` and the source specifies `attribution["sha256_basis"]`. Review the article when investigating a conflict.

With the [local research snapshot](observations.md#optional-local-research-database), `python -B tools/cucrzr_observations.py` compares the tables, figure coordinates, units, sample counts, diagnostics and holds. Adding `--raw .research-work` verifies the three image digests, locates 35 markers from their colors and checks six curve peaks and six final strain positions. These checks cannot resolve conflicting statements by the authors.

[Valentina Candela et al.](https://doi.org/10.1016/j.jnucmat.2024.155135), *Journal of Nuclear Materials* 597 (2024), 155135, and [Haofeng Xie et al.](https://doi.org/10.1016/j.jmrt.2025.10.172), *Journal of Materials Research and Technology* 39 (2025), 5468–5479. © the respective authors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). OpenSolids selected, transcribed, digitized and regrouped results, converted units and added checks and holds. See [full author lists and adaptation notices](../NOTICE.md).
