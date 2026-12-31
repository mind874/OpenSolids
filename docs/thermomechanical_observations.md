# Heat transport, free expansion and tension

[OpenSolids](../README.md) · [GRCop plot](../examples/plots.md#grcop-diffusivity) · [316L plot](../examples/plots.md#316l-diffusivity) · [All observations](observations.md) · [Source controls](../tools/data/thermomechanical.json)

The `thermomechanical` pack contains **184 records** across 26 conditions. Of these, 29 are measurements reported in text or tables, 56 are readings from figures and 99 are derived quantities. **16 records are on hold**. The two original-report inputs described [below](#read-local-reports) are optional and separate.

For a preliminary estimate, use a material profile. For individual reported values, use `observations`. For example, at 500 °C the GRCop-42 diffusivity estimate averages three digitized build groups. This call returns all three.

```python
import opensolids as osl

value = osl.get("GRCop-42 AM").estimate("diffusivity", 773.15, units="mm^2/s")
for row in value.records():
    print(row.condition_id, row.value, row.basis, row.locator)
assert len(value.records()) == 3

pack = osl.observations.thermomechanical()
assert len(pack.find(held=False)) == 168
for row in pack.find(material="IN625", property="diffusivity"):
    print(row.original, dict(row.holds))
```

```sh
opensolids observations --thermomechanical --discover
opensolids observations --thermomechanical --condition-id tm-lens-316l --temperature 60.2 --temperature-unit degC
opensolids observations --thermomechanical --held --discover
```

| Condition | Property and reported units | Test temperature | Profile use |
| --- | --- | --- | --- |
| GRCop-42 and GRCop-84, LPBF after HIP | 40 diffusivities, mm²/s | 25 °C, then 100–700 °C by 100 | Two means over fixed groups |
| GRCop-42 and GRCop-84, cycled LPBF | 96 free strains, mm/mm, calculated from mean expansion | Endpoints 100–850 °C by 50 from 20 °C | Two means over fixed specimen sets |
| 316L and IN625, powder-fed laser deposition | 18 individual diffusivities, mm²/s | 40.2, 60.2 and 80.2 °C | Only the nine 316L readings |
| Sintered 316L filament, three print settings | 3 densities in g/cm³, 3 diffusivities in mm²/s, 1 heat capacity, 3 conductivities and 3 tensile strengths | Ambient or unspecified | None. Seven held |
| Unwelded 316L plates | 4 each of modulus in GPa, proof stress and ultimate strength in MPa, and dimensionless Poisson ratio | Unspecified | None |
| IN625 laser deposit | One density in g/cm³ | Unspecified | None |

These profiles do not extend the strict reference catalog. Each property can use a different specimen group. Do not assume that a row of properties describes one coupon or that `k = diffusivity × rho × cp` closes for independently selected inputs. Never treat the reported spread, a chart-reading allowance or the variation between builds as a design allowable.

## Copper diffusivity

[Chen et al. (2023), Table 1, §§2.3–2.4 and Fig. 3](https://doi.org/10.1016/j.mtcomm.2023.106665) report xenon-flash tests on graphite-coated disks. The authors describe three disks per block, three readings per temperature and two cycles. The [publisher figure](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) gives group markers. The aggregation across cycles is unclear. Each marker is one catalog row. The count of three refers to disks.

- The series for GRCop-42 blocks 6, 7 and 8 and GRCop-84 blocks 1 and 2 can be followed across all eight temperatures. Other GRCop-42 traces overlap. Selecting only readable groups can bias the mean.
- The plotted axes were calibrated independently for the two panels. Test coordinates come from the authors’ schedule. Vertical marker centers were mapped linearly and rounded to 0.1 mm²/s. The ±0.4 mm²/s reading allowance corresponds to roughly four pixels. It is a review choice, separate from measurement uncertainty. A second extraction using three color thresholds disagreed by at most 0.124 mm²/s.
- Each profile averages the selected groups with equal weights at each setpoint. The profile interpolates only between these means. From 20 °C up to but excluding 25 °C, it flags the nearby 25 °C value as `ambient`. Observation lookup has no such substitution.
- The catalog records the test preparation separately from the printing conditions. Individual HIP schedules and disk orientations remain unresolved. Keep the common `split_block` when dividing related records for validation.

[Inspect all 40 inputs](../docs/assets/tables/grcop-diffusivity.csv) · [Export with Python](../examples/18_diffusivity_inputs.py)

## Free thermal strain

The [Chen supplement](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) provides mean expansion coefficients for six cycled specimens. Each strain row uses the printed mean for heating cycles 2 and 3. For a coefficient in ppm/K and an endpoint in degrees Celsius, the dimensionless free strain is `alpha_mean × 10⁻⁶ × (endpoint − 20)`. This calculation follows the interval definition in §2.6.

The GRCop-42 group uses labels 1, 4, 5 and 7. GRCop-84 uses 1 and 2. Prior thermal treatment is unresolved for these specimens. Matching numbers alone do not link them to the HIP diffusivity disks. [Local expansion slopes](expansion_observations.md) remain on hold.

```python
import opensolids as osl

metal = osl.get("GRCop-42")
result = metal.estimate("eps_th", 773.15)
print(result.value, result.reference_K)  # 0.0083412, 293.15 K
db = osl.observations.bundled()
for strain in result.records():
    parent = db.get(strain.history["parent_row_id"])
    assert parent.row_id in metal.estimate("alpha_mean", 773.15).row_ids
    assert strain.specimen_id == parent.specimen_id
    print(parent.value, parent.unit, strain.value)
```

The `secant` method interpolates the mean coefficient first, then multiplies by the interval from 293.15 K. The reference temperature defines the zero of length change. It does not extend the supported endpoints below 373.15 K. Strain inherits the precision of the published coefficient. Count each parent and its derived row as one experiment. For an unconstrained length change, see [example 17](../examples/17_free_expansion.py). Constraint, creep, plasticity and stress require a separate model.

## Laser deposition

[Adamczyk et al. (2022), Tables 1 and 3](https://doi.org/10.1016/j.measurement.2022.111955) give commercial flash readings for cylindrical LENS coupons. We used the [author-posted article](https://www.researchgate.net/publication/363643367_A_methodology_to_determine_the_thermal_diffusivity_of_additively_manufactured_jet_engine_blades_based_on_laser-induced_temperature_field) to transcribe Table 3. These are the reference experiments for the paper’s method, separate from blade predictions. Three entries occur at each temperature for each alloy. Table order is insufficient to assign specific disk thicknesses or distinguish independent specimens from repeat tests.

- **316L** uses three unweighted readings per temperature. There is no room-temperature fallback. The profile makes no assignment to LPBF, generic 316 or the filament tests. The pooled mean and standard deviation across all temperatures are checks only.
- **IN625** retains all nine readings under `tm-625-mean`. They average 3.8771 mm²/s, whereas the printed mean and the [Fig. 13 target](https://ars.els-cdn.com/content/image/1-s2.0-S0263224122011514-gr13_lrg.jpg) are 3.871. Rounding the inputs and mean to three places cannot explain the discrepancy. None of the nine contributes to the profile.

[Promakhov et al. (2021), §2 and Table 1](https://doi.org/10.3390/met11111796) report a single initial density of 8.422 g/cm³ by hydrostatic weighing for their IN625 deposit. The two cutting directions share this one result. The test temperature is unknown. The catalog excludes transient shock states and keeps this deposit separate from the LENS coupons.

## Sintered filament

[Tosto et al. (2026), pp. 977–980](https://doi.org/10.1007/s40436-026-00594-z) describe three print settings for 316L material extrusion (`MEX`), followed by debinding and sintering. The density tests use five cubes per setting. The flash tests use five samples per setting at ambient temperature. The source gives no numeric bath temperature or ambient setpoint. The following holds preserve the printed values.

| Hold | Records | What needs checking |
| --- | ---: | --- |
| `tm-tosto-cp` | 1 | The DSC mean is printed as 0.54 ± 0.01 J/(kg·K). The printed value, unit and spread remain visible. Both `value_SI` and `uncertainty_SI` are withheld. The 25–250 °C scan supplies no unique test temperature for the average. |
| `tm-tosto-k` | 3 | Using the printed heat capacity, density and diffusivity in SI gives roughly one thousandth of each Table 4 conductivity. All three derived values and their uncertainties depend on the disputed input. |
| `tm-tosto-uts` | 3 | Table 5 spreads differ from the accompanying text. The mean for the Quality setting also differs. |

There is no automatic factor-of-1,000 correction. Keep `held=False` on any query that should exclude disputed values.

## Unwelded 316L

[Chierici et al. (2024), Figs. 5a and 10](https://doi.org/10.1007/s40964-023-00466-z) compare unwelded hot-rolled plate and sandblasted LPBF specimens. Modulus, 0.2% proof stress and ultimate strength keep separate horizontal, inclined, vertical and rolled groups. Poisson ratios retain the four printed gauge codes `H`, `HV`, `Incl` and `VH`. The codes describe the gauge setup. They cannot be joined by a name match to the tensile groups.

The bar tops and standard-error cap positions come from vector paths in the publisher PDF. The tick positions define each axis independently. We checked the endpoint calibration against a fit over all ticks. The reading allowances are 1 GPa for modulus, 3 MPa for strength and 0.002 for Poisson ratio, in addition to the reported standard errors. The sample count and numeric test temperature remain unspecified. No joint measurements are included.

## Read local reports

For separate pre-irradiation results, supply the original [Graham and King thermal paper, OSTI 2396429](https://www.osti.gov/servlets/purl/2396429) and [Graham, Becquet and King companion paper, OSTI 2396436](https://www.osti.gov/servlets/purl/2396436). Redistribution terms for these extracts remain unverified. Neither report nor its measurements ships in OpenSolids. The reader checks both editions before parsing and runs offline.

```sh
python -m pip install 'opensolids[pdf]'
python -m opensolids observations --graham-king 2396429.pdf 2396436.pdf --unheld --discover
```

With both local files in the current directory, select a direction explicitly.

```py
from opensolids import observations as obs

local = obs.graham_king("2396429.pdf", "2396436.pdf")
rows = local.find(material="SS316L", property="diffusivity", orientation="parallel")
for row in sorted(rows, key=lambda x: x.T_K):
    print(row.T_K, row.value_SI, row.unit_SI, row.uncertainty_SI)
```

Thermal Table III supplies heat capacity and diffusivity at 100 °C for four 316L groups, three IN718 groups and one IN625 group. Results and companion Table 2 identify IN-P3 as IN625 despite the introductory wording. Table II adds 14 SS-P2 values from 100 to 400 °C at 50 °C steps. The paper defines parallel and perpendicular by the tested face relative to the build plate. The uncertainties are approximate 95% confidence half-widths.

The reader returns **28 research-only rows and two holds**. The IN-P2 heat-capacity spread differs between the text and Table III. The pooled SS-P2 diffusivity conflicts with the two equally sized directional groups at the common temperature. The reader excludes derived conductivities, wrought comparisons and inferred curves. These results never enter `bundled()`, profiles or reference evaluation.

| File | Required SHA-256 |
| --- | --- |
| 2396429.pdf | `f5e28dff3984407900507cd7649e3448516f0e610881885c124316cfd53307a2` |
| 2396436.pdf | `bb6bc4d5801de9ad5dcbde84f8a1792c13d7355d94ac21bae672b2a8af56be42` |

## Reproduce the checks

From the repository root, run `python tools/thermomechanical_observations.py` for an offline byte-for-byte rebuild from the pinned parent pack and [reviewed controls](../tools/data/thermomechanical.json). The [pack generator](../tools/thermomechanical_observations.py) refuses an unexpected digest. [NOTICE.md](../NOTICE.md) lists the original authors, adaptations and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms for the six source records.

The optional [source audit](../tools/thermomechanical_sources.py) uses NumPy and PyMuPDF. Put these inputs in a local directory called `originals` and run `python tools/thermomechanical_observations.py --raw originals`.

| File under `originals` | Source or preparation |
| --- | --- |
| `1-s2.0-S2352492823013569-gr3_lrg.jpg` | [Chen Fig. 3](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg), 2994 × 906 pixels |
| `ss_expansion/chen.docx` | [Chen supplementary tables](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) |
| `1-s2.0-S0263224122011514-gr13_lrg.jpg` | [Adamczyk Fig. 13](https://ars.els-cdn.com/content/image/1-s2.0-S0263224122011514-gr13_lrg.jpg), image digest only |
| `adamczyk-table3.txt` | In UTF-8, transcribe the header `M300 Ti5553 IN625 Ti6Al4V 316L`, then nine rows of temperature followed by five readings, then the five means and five standard deviations. Preserve trailing zeros. The source digest covers all 64 decimal fields in printed order separated by single spaces. There is no PDF digest for this paper. |
| `s40436-026-00594-z.pdf` | [Tosto article](https://link.springer.com/content/pdf/10.1007/s40436-026-00594-z.pdf) |
| `s40964-023-00466-z.pdf` | [Chierici article](https://link.springer.com/content/pdf/10.1007/s40964-023-00466-z.pdf) |
| `metals-11-01796.pdf` | [Promakhov article](https://mdpi-res.com/d_attachment/metals/metals-11-01796/article_deploy/metals-11-01796.pdf) |

With the optional [local research index](observations.md#optional-local-research-database), run `python tools/priority_review.py --graham-king 2396429.pdf 2396436.pdf`. This compares the independently parsed rows with the archived IDs, original fields, SI values, specimen routes, orientation groups, uncertainties and holds.
