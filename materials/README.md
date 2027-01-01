[![OpenSolids · Materials field guide](../docs/assets/brand/opensolids.svg)](../README.md)

# Material inventory

[All materials](profiles/README.md) · [Additive](profiles/README.md#additive-manufacturing) · [Conventional](profiles/README.md#conventional) · [By property](profiles/properties.md) · [Plot gallery](../examples/plots.md) · [Exact records](material_sources.md)

The [gallery](profiles/README.md) opens plots, source tables and runnable examples directly on GitHub. To compare profiles at 25 °C, choose a property like [thermal conductivity](profiles/properties.md#thermal-conductivity) or [Young’s modulus](profiles/properties.md#youngs-modulus). Each source number links to the material, condition and temperature limits behind the estimate.

For interactive plots, run `opensolids explore` after installing this checkout, or download the [standalone explorer](explorer.html) and open it locally. Its data, charts and artwork work offline. Only an explicitly selected external citation leaves the file.

## Browse the field guide

- Press **/** to search by name, alloy or temper. Search covers both groups. Conventional includes products, alloy models and sources with no stated process. Try `6061`, `RAM2` or `machined copper`. Enter opens a unique result.
- Pick **All metals** and change **All properties** to a property. A temperature menu appears. Each card shows the estimate or a gap at that temperature. The comparisons use temperatures checked by Python across all profiles. An individual profile may offer more points.
- Open a card and use the arrows to step through matching profiles. **Material library** takes you back to the filters. Bookmark the local URL to save a comparison.
- Select a legend entry below a plot to open its inputs. Expand **Compare** for related grades and treatments. A **proxy** borrows a condition or model. Check the source and temperature basis in the [profile guide](../docs/profiles.md).

**Browse data** opens the separate reference and observation catalog. Its rows retain the original conditions. **Coverage** counts [distinct temperatures](../docs/coverage.md#priority-materials) for each property and route, excluding profile estimates.

## Data files

| File | Meaning |
| --- | --- |
| [profiles.json](profiles.json) | The 27 profile recipes with source IDs, URLs, coordinates, units, methods, aliases and revisions. No review holds enter the estimates. |
| [profile_sources.csv](profile_sources.csv) | 270 profile series. Each row gives one property and source, the actual route, units, method, limits, reference temperature where applicable, proxy reason and revisions. Use `profile` and `series_number` together. |
| [low_temperature.csv](low_temperature.csv) | 568 [cold and comparison records](../docs/low_temperature.md), including 43 held rows. Original and SI values, condition IDs, source credits and review decisions. [SQLite export](../docs/low_temperature.md#csv-and-sqlite). |
| [priority_coverage.csv](priority_coverage.csv) | 120 cells across twelve priority material and route combinations and ten properties. Counts include all reported temperatures. |
| [review_queue.csv](review_queue.csv) | The [next evidence checks](../docs/decisions/research_review.md) for the 62 missing and five held-only cells. Local research counts and identifiers never confer numerical support. |
| [canonical_materials.csv](canonical_materials.csv) | The 81 active public identities, their conditions, aliases, products, orientations and routes. |
| [material_catalog.csv](material_catalog.csv) | The same numerical identities with provider-qualified IDs. Do not count them twice. |
| [material_sources.md](material_sources.md) | Human-readable support, units, source links and credits by family. |
| [property_coverage.csv](property_coverage.csv) | 130 condition and property records. Check `support` before interpreting `support_K`. |
| [reference_points.csv](reference_points.csv) | 460 discrete rows with stable IDs, original test coordinates, printed values, SI conversions, uncertainties where available, flags and source locators. |
| [retired.csv](retired.csv) | Unsupported historical IDs, with reasons for withdrawal. |
| [observation_methods.csv](../docs/assets/data/observation_methods.csv) | Counts of observations by source and method, including hold reasons and source revision. |

For the [priority matrix](../docs/coverage.md#inspect-the-grid), compare `distinct_reference_temperatures` with `exact_points` to spot repeated temperatures. The `*_temperatures_K` columns contain lists separated by `|`. Held-only temperatures are separate from unheld temperatures. Room labels and unknown temperatures have their own counts. Empty lists supply no temperature interval.

Use a CSV reader that supports quoted fields and embedded line breaks. Profile sources retain their original notes. Interval limits, exact table temperatures and the optional assumed ambient window have separate columns. A `point` series supports only listed temperatures plus any explicitly marked ambient assumption. A `nominal` series has only the ambient window. The Conventional group keeps the `stock` process token for compatibility. Use `source_route` and `test_method` for the source’s own description. Where available, `row_ids_by_temperature` is a JSON array with one group of input IDs per table temperature, or one group for a nominal value with no recorded temperature. Use `osl.point(id, purpose="reference")` for a reference ID or `osl.observations.bundled().get(id)` for an observation. Equations and standalone tables may have no row IDs.

## Find a result

In **Browse data**, type an exact family, condition, source, specimen or row ID. Exact identifiers take priority over free text. For example, `SS316` excludes SS316L, and `3A` finds the single Type 316 specimen with 30 conductivity readings and one held density. To narrow a study, combine the dropdowns with a specimen ID. A partial word searches descriptions. A hexadecimal row ID prefix needs at least eight characters.

For temperature-dependent physical properties and strengths, two or more test temperatures produce a scatter plot. Select a marker to highlight the row, or focus a reading in the table and press Enter. Orange diamonds mark holds. Tests with the same value can overlap. The 21 NIST equations have separate plots sampled by Python. Where an equation switches branches, each section is drawn independently. Bookmark the local URL to reopen the same selection in this snapshot.

Use **Test temperature** for a single numeric setpoint in K, °C or °F. The scale menu also offers `RT` and `Unknown` as independent labels. Entering a temperature filters both discrete results and the closed intervals of the equations. It never evaluates a fitted curve. A selected equation includes a Python example at the requested temperature.

When replaying a Python `coverage()` query, keep `temperature_input_magnitude` and `temperature_input_unit`. Conversion to a rounded number in K can discard the original coordinate. The following observation was printed at 33 °F.

```python
import opensolids as osl
from opensolids.units import UREG

report = osl.coverage("SS316", property_key="k", route="wrought", temperature=UREG.Quantity(33, "degF"))
temperature = UREG.Quantity(report["temperature_input_magnitude"], report["temperature_input_unit"])
row = osl.observations.steel().get(specimen_id="3A", property="k", temperature=temperature)
assert row.original["temperature"] == "33"
assert report["properties"]["k"]["observations"]["matching_temperatures_K"] == [row.T_K]
```

A lower bound (≥) on a fatigue result denotes right censoring. Check the count unit and test endpoint first. A full cycle has two reversals. The load, strain or stress shown in the reading table belongs to that test case.

## Reading support

- `exact` means only the enumerated temperatures can be evaluated. The interval between the first and last point can contain large gaps. Retrieve an individual row with `osl.point(row_id, purpose="reference")`.
- `closed interval` denotes an equation over the complete closed domain. See the [NIST branch rules](../docs/nist.md). A fit error describes comparison to source data. A blank uncertainty field means no assigned uncertainty.
- The priority matrix filters routes before counting. `AM` includes the additive processes, including laser powder bed fusion, directed energy deposition and electron-beam wire deposition. The 718 wire arc tests have `route="DED"` and `process_variant="WAAM"`. `search` and `coverage` accept `DED` for the broader group or `WAAM`, `LP-DED` or `EB-DED` for a specific process. The route filter groups `LPBF` and `L-PBF` with [`PBF-LB/M`](https://www.iso.org/standard/72951.html), and `EB-PBF` with [`PBF-EB/M`](https://www.iso.org/standard/81137.html). It also recognizes `AFSD` or `AFS-D` and `MEX` as additive routes. Their [6061 studies](../docs/decisions/research_review.md) remain local research. `wrought` requires an explicit wrought classification. An unspecified manufacturing route cannot satisfy either filter.
- A `reference` cell has at least one applicable numerical identity. `observations_only` has at least one unheld experimental result. `held_only` means every matching observation has a review hold. `missing` means no matching record. `osl.coverage` can also return `temperature_unavailable` when the property exists but the requested temperature does not match.
- Each series keeps its originating condition. A positive count for both conductivity and strength in one family does not establish a common test specimen, manufacturing process or temperature. Keep the condition and data revision when comparing records.
- `RT` preserves a source label. `unknown` means no exact test temperature is available. A study may still describe a range in its test history. Neither represents a numerical temperature. `route="AM"` is a scope in `search` and `coverage`. The [observation API](../docs/observations.md) uses exact, case-sensitive process labels.

## Units and definitions

| Key | Default SI unit | Meaning |
| --- | --- | --- |
| `k` | W/(m·K) | Thermal conductivity |
| `cp` | J/(kg·K) | Mass-specific heat capacity |
| `rho` | kg/m³ | Density |
| `diffusivity` | m²/s | Thermal diffusivity |
| `alpha` | 1/K | Thermal expansion coefficient under the stated definition |
| `eps_th` | 1 | Engineering thermal strain relative to the stated length |
| `E` | Pa | Young’s modulus. Check the tensile or resonance method. |
| `nu` | 1 | Poisson’s ratio |
| `sigma_y` | Pa | Yield strength. Check offset and method. |
| `sigma_uts` | Pa | Engineering ultimate tensile strength |

Observation-only keys also include true stress, creep endpoints, hardness, shear modulus, fracture toughness, electrical transport and apparent tensile modulus. Preserve the reported definitions and loading history. See [AM Bench conventions](../docs/ambench.md), [316L hot tensile and creep methods](../docs/service_observations.md), [IN718 load cases](../docs/creep_observations.md), [fatigue runouts](../docs/bending_observations.md), [GRCop expansion definitions](../docs/expansion_observations.md) and [CuCrZr controls](../docs/cucrzr_observations.md).

## Rebuild

From the repository root with the current package installed, run

```sh
python examples/12_export_material_catalog.py
python tools/catalog_explorer.py
```

Append `--check` to either command to compare bytes without writing. The [release guide](../docs/release.md) explains how to verify source controls independently.
