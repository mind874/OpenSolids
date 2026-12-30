# Wrought Type 316 stainless steel observations

`observations.steel()` returns 59 thermal conductivity observations and two held density measurements. They come from **two specimens**, one per heat of AISI Type 316. The records do not establish properties of 316L, an AM build or another heat. They cannot be evaluated as a curve or a design allowable.

```python
from opensolids import observations
from opensolids.units import UREG

steel = observations.steel()
groups = steel.discover(material="SS316", grade="AISI Type 316", route="wrought")
point = steel.get(specimen_id="3A", property="k", temperature=UREG.Quantity(33, "degF"))
assert point.original["value"] == "7.50"
assert point.history["heat"] == "38514"
assert point.history["equilibrium"] == 2
assert round(point.value_SI, 6) == 12.980510
densities = steel.find(property="rho", held=True)
```

The filters are exact and case-sensitive. Querying a printed Fahrenheit temperature as a Pint quantity avoids rounding a repeating kelvin conversion. A numeric kelvin input must equal the recorded `T_K` value. Rows include the printed temperature, value and unit, method, heat, scan locator, stable observation ID and source hash. All rows share the study block `ss-nasa65`.

| Specimen and condition | Heat | Nominal square stock, inches | Observed conductivity temperatures | Count |
| --- | --- | --- | --- | ---: |
| 3A, `ss-nasa-3a` | 38514 | 1½ × 1½ × 12 | 33–1675 °F, [Table B-1](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=29) | 30 |
| 4A, `ss-nasa-4a` | 18227 | 1¼ × 1¼ × 12 | 31–1734 °F, [Table B-2](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=30) | 29 |

## Measurement and interpretation

Both bars were hot rolled, annealed and pickled. Battelle tested the material as received after machining a 0.900 in diameter, 5.715 in long measuring section. The longitudinal direction refers to heat flow along the specimen. Its relation to the rolling direction is unspecified. [Specimen details and method, PDF pp. 7–9](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=7).

- The longitudinal steady-state comparison used Armco iron as reference and a vacuum of approximately 2 × 10⁻⁵ Torr. Each point corresponds to the mean temperature of one section between adjacent thermocouples. One specimen produced five section measurements per equilibrium. The six equilibria follow test order. Equilibrium 6 was a lower-temperature repeat after high-temperature exposure. Treat the observations as related. [Apparatus and sequence, PDF pp. 9–12](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=9) and [Appendix B](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=28).
- The authors estimate absolute conductivity error within ±5% and reproducibility using the same reference within ±2%. These method estimates are stored in `history`. No point-specific uncertainty was reported. The authors discuss changes of slope near 800 °F, so the pack retains the individual values without smoothing. [Report pp. 6–8](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=12) and [Appendix A](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=25).
- Tables B-1 and B-2 express conductivity in Btu·ft/(h·ft²·°F). The Btu variant is unspecified. The ledger assumes International Table Btu and marks every conversion with `IT Btu assumed`. The SI factor is approximately 1.73073466637 W/(m·K) per printed unit. The Fahrenheit interval in the denominator is 5/9 K. The section temperature instead uses the absolute conversion (°F − 32) × 5/9 + 273.15. Compare the rounded factors for different Btu conventions in [NIST SP 811, Appendix B.8](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8).
- Table B-2 footnote (b) rejects 4A at 879 °F for loss of precision. That point, blank cells, grouped or interpolated values, supplier strengths and electrical resistivities are excluded. The title's 0 and 1800 °F limits are outside the actual conductivity measurements.
- [Table 1, footnote (c)](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=8) identifies both densities as Battelle measurements. Each is 7.95 g/cm³ at 20 °C, or 7950 kg/m³ at 293.15 K. The source gives no density method, replicate count or uncertainty. Both have the hold `matolich-density-method` and `n=None`. The ledger statistic “single test” identifies one reported entry per specimen. Query with `held=False` to exclude these rows.

## Attribution and verification

J. Matolich, Jr., Battelle Memorial Institute, *Thermal Conductivity and Electrical Resistivity of Type 316 Stainless Steel from 0 to 1800 F*, September 15, 1965, NASA CR-54151, BATT-7096. OpenSolids selected individual measurements, organized them by heat and equilibrium, converted to SI and added review notes. The [report notice on PDF p. 2](https://ntrs.nasa.gov/api/citations/19650024830/downloads/19650024830.pdf#page=2) disclaims warranties and liability. No NASA endorsement or validation is implied.

On 2026-12-29, the [NASA catalog](https://ntrs.nasa.gov/citations/19650024830) marked the work for public use. The [NTRS API record](https://ntrs.nasa.gov/api/citations/19650024830) lists `PUBLIC`, `DOCUMENT_AND_METADATA`, `GOV_PUBLIC_USE_PERMITTED` and `CONTRACTOR_REPORT` in Materials, Metallic. The nested third-party flag is false and the top-level flag absent. The owner field is absent and the ownership flags are all false. This supports the project's numeric extraction screen. No blanket grant for redistribution of the report is inferred. The pack contains selected facts and provenance, with no scan, figures or original report text. See [NASA STI usage guidance](https://sti.nasa.gov/disclaimers/) and [U.S. Copyright Office guidance on factual information](https://www.copyright.gov/help/faq/faq-protect.html).

The installed catalog checks its digest locally. Rebuilding requires the matching frozen research database. From the checkout, run `python -B tools/steel_observations.py` to compare every selected cell, temperature, equilibrium, unit and SI conversion with independent scan transcriptions and the pinned payload. Add `--raw .research-work` to verify the reviewed bytes in `stainless/nasa.pdf` and `steel-review/19650024830.json`, including NTRS distribution and ownership checks. The latter is the original private review capture of the public API response. Later responses can differ. The optional `--write` flag restores only content matching the reviewed pack digest. The builder makes no network requests.
