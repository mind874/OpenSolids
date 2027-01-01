# Find a metal and call a property

[OpenSolids](../README.md) · [Browse the gallery](../materials/profiles/README.md) · [Compare by property](../materials/profiles/properties.md) · [Temperature sweep](../examples/README.md#build-a-temperature-table) · [Reference examples](lookups.md) · [Inspect exact references](../materials/material_sources.md)

Install once with `python -m pip install opensolids` on Python 3.11 or newer. For a first comparison, use `osl.get`. Give the alloy a name, add `AM` for a printed part, then ask for a number or a whole row of properties.

```python
import opensolids as osl

metal = osl.get("CuCrZr AM")
print(metal.k(500))  # W/(m·K)
print(metal.k([400, 500, 600]))
keys = metal.available_properties(500)
print(keys)
```

Pass a list of temperatures for a NumPy array. Plain temperatures use kelvin. `metal.at(500)` returns the available values and their sources at 500 K.

All profiles are **preliminary estimates**. One profile can describe several builds, treatments or simulations. Its properties may come from different specimens and need not satisfy a common material model. No value supplies a design allowable.

[Choose a profile](#pick-the-level-of-detail) · [Units](#know-the-units) · [Gaps](#check-availability) · [Sweep](#trace-a-temperature-sweep) · [One dataset](#stay-with-one-dataset) · [JSON](#use-with-scripts-and-assistants) · [Offline plots](#browse-offline)

## Pick the level of detail

| Goal | Python or example |
| --- | --- |
| List profiles | `osl.profiles()` |
| Browse an alloy | `osl.get("6061")` |
| Printed part | `osl.get("6061 AM")` |
| Specific temper | `osl.get("6061-T6511")` |
| Test condition | [Select a treatment](lookups.md#check-an-exact-condition) |
| Specimen | [Inspect a test](lookups.md#check-availability-before-calculating) |

**Conventional** groups wrought products, supplier data, models and records with an unspecified manufacturing route. Use `osl.profiles(process="conventional")` to list them. The older `process="stock"` filter still works and the `process` field still returns `"stock"` for compatibility. A piece of stock might be bar, sheet or plate. The label alone cannot tell you how it was made.

For a printed product, try `osl.get("Aluminum 6061", process="AM")` or name the formulation and treatment, such as `osl.get("A6061-RAM2 HIP T62")`. Use `osl.search("IN625", route="wrought")` when the manufacturing route matters. In profile searches, `machined` and `wrought` are broad aliases for Conventional.

- **Choosing a branch.** If both groups have a match, an unqualified name chooses Conventional. `6061` starts at [6061-T6](../materials/profiles/6061-t6.md). `copper` starts at [C11000](../materials/profiles/c11000.md). A name unique to the printed group, such as `GRCop-42`, selects that group.
- **Alloy identity.** [C10100](../materials/profiles/c10100.md) and C11000 refer to UNS grades. Use [316](../materials/profiles/ss316.md) and [316L](../materials/profiles/ss316l.md) separately. A bare `T6511` does not identify the alloy. Use the full [6061-T6511](../materials/profiles/6061-t6511.md) name.
- **Cryogenic copper.** Only the C10100 profile can borrow specific heat from the [NIST OFHC fit for C10100/C10200](https://trc.nist.gov/cryogenics/materials/OFHC%20Copper/OFHC_Copper_rev1.htm). No profile chooses a residual resistivity ratio (RRR) from the grade. For low-temperature conductivity, look up a [specific RRR](nist.md) after identifying the material.
- **Printed CuCrZr.** `CuCrZr AM` uses the direct-aged LPBF conductivity from 8–293 K. Choose [as-built](../materials/profiles/cucrzr-as-built.md), [direct aged](../materials/profiles/cucrzr-direct-aged.md), [solution annealed](../materials/profiles/cucrzr-solution-annealed.md) or [solution + aged](../materials/profiles/cucrzr-solution-aged.md) to stay with one treatment. These four profiles refuse gaps. [CuCr1Zr powder and test conditions](low_temperature.md#printed-cucrzr) are documented separately. A family alias like `C18150` does not confirm a UNS grade for these specimens.
- **Hot copper.** The [C11000 profile](../materials/profiles/c11000.md) keeps [CDA ETP room properties](https://alloys.copper.org/alloy/C11000) separate from [Su et al., §2.2, Table 4](https://doi.org/10.3390/met11010061). These [Cu-ETP](https://kupfer.de/wp-content/uploads/2019/11/Cu-ETP.pdf#page=10) welding inputs cover 20–600 °C. They carry a proxy label because the paper gives no verified C11000 heat or temper. The model holds density and Poisson’s ratio constant. Its yield values are excluded.
- **Stainless steels.** [Type 316](../materials/profiles/ss316.md) uses the original Fahrenheit grid and million psi column for [tensile modulus](https://nickelinstitute.org/media/8da00e0d350e3e1/2980_nickelpubincoausteniticchromiumnickel.pdf#page=17). [Poisson’s ratio](https://nickelinstitute.org/media/8d91ba68dc288de/ni_inco_2978_austeniticchromium_nickelstainlesssteelsatambienttemperaturesmechanicalandphysicalproperties.pdf#page=39) comes from a separate compilation. Both run from 75 to 1500 °F. The [ASSDA table](https://www.assda.asn.au/images/2015/Technical_Pages/Typical_Physical_Properties_Annealed_Condition.pdf#page=1) gives mean expansion from 20 °C to 100, 300 and 500 °C. The annealed S31600 and S31603 rows agree at this precision. [Printed 316L](../materials/profiles/ss316l-am.md) borrows only the S31603 row for `alpha_mean` and marks that estimate as a proxy.
- **Printed aluminum.** [6061 AM](../materials/profiles/6061-am.md) represents unmodified material. The [A6061-RAM2](../materials/profiles/a6061-ram2.md) formulation has its own [as-built](../materials/profiles/a6061-ram2-as-built.md), [T6](../materials/profiles/a6061-ram2-t6.md) and [HIP + T62](../materials/profiles/a6061-ram2-hip-t62.md) profiles. The combined RAM2 profile exposes all three histories and selected [cryogenic points](cryogenic_observations.md). Ordinary 6061 never fills a RAM2 gap.
- **RAM2 estimates.** The general and as-built profiles flag the [Rosito et al. cube density](https://www.mdpi.com/2075-4701/13/6/1128) as an approximate [chart reading](../tests/fixtures/verification/README.md#ram2-cube-density). Effective bulk density remains unresolved. The HIP + T62 and T6 profiles leave density blank. The [supplier T6 sheet](https://www.elementum3d.com/wp-content/uploads/2024/10/MKT-EXT-00466-A6061-RAM2-Web-Data-Sheet.pdf) reports a theoretical maximum and relative density. Its 22.4 ppm/K expansion input appears only as a room proxy under `alpha_model`, since the reference temperature and interval are unspecified.
- **Printed 718 in the cold.** [IN718 LPBF aged](low_temperature.md#printed-inconel-718) keeps one SLM study for conductivity, specific heat and strain. `IN718 AM` also uses these estimates. Its free strain now starts from **290 K**, while the conventional NIST proxy uses **293 K**. Pin `source="lt-weiss"` to stay with the build or `source="nist-cryo-src:inconel-718"` to reproduce the earlier equation.
- **Handbook estimates.** [NASA handbook fits](decisions/handbook.md) supply grade-level estimates for 718 and GRCop-84. They assume theoretical density and appear as proxies for printed materials. The profile keeps printed data first. GRCop-42 never uses the 84 fit.
- **Process-specific evidence.** For LPBF, DED, wire arc, forging or other specific routes, use `osl.search` with the relevant route or search the [observation catalogs](observations.md). An unsupported condition can have no matching rows.

## Read an estimate

```python
from opensolids.units import UREG

part = osl.get("6061 AM")
T = UREG.Quantity(100, "degC")
r = part.estimate("E", T, units="GPa")
print(r.value, r.units, r.method)
print(r.source.material, r.source.condition)
print(r.source.locator, r.source.url)
print(r.proxy)
print(r.as_dict())
```

At this temperature the profile uses [Hu et al., Table 2](https://doi.org/10.3390/ma17051039), an input to a T6 welding model. The printed density in the room estimate comes from a separate [LPBF study by Yilmaz et al.](https://doi.org/10.1016/j.msea.2025.149574). The printed process, porosity and orientation are unresolved for the borrowed modulus. A nonempty `r.proxy` explains that mismatch. An empty one still permits interpolation, source-derived values, models or an ambient assumption.

For a calculation, `part.E(T, units="GPa")` returns a plain number. Numerical calls emit `osl.EstimateWarning` when they discard proxy information, a simulation input, a room assumption or a source change within an array. Use `estimate` or `at` to keep the source information without a warning. For values from multiple temperatures, check the trace at each temperature before using a continuous curve.

## Know the units

Temperatures default to **298.15 K (25 °C)**. Bare numbers are kelvin. Use an absolute Pint quantity for another temperature scale. Quantities such as `delta_degC` describe a difference and cannot stand for an absolute temperature.

| Method and unit | Meaning |
| --- | --- |
| `k`<br>W/(m·K) | Thermal conductivity. Some studies derive this from other measurements. |
| `cp`<br>J/(kg·K) | Mass-specific heat capacity. |
| `rho`<br>kg/m³ | Density. A room value may describe a porous print or a supplier typical. |
| `diffusivity`<br>m²/s | Thermal diffusivity. Use the unit option below for mm²/s. |
| `E`<br>Pa | Young’s modulus. Check for tensile, compression or model basis. |
| `E_dynamic`<br>Pa | Dynamic modulus. The trace identifies flexural resonance or ultrasound. |
| `nu_dynamic`<br>1 | Dynamic Poisson ratio from the [ultrasonic 718 study](low_temperature.md#tensile-and-elastic-properties). |
| `nu`<br>1 | Poisson’s ratio. Check for assumed isotropy or a constant model parameter. |
| `alpha`<br>1/K | Expansion derivative with the length normalization in the source. |
| `alpha_mean`<br>1/K | Mean expansion from `reference_K` to the requested endpoint. |
| `alpha_model`<br>1/K | Expansion input with an unspecified tangent or interval convention. |
| `eps_th`<br>1 | Thermal strain relative to the stated reference length. |
| `sigma_y`, `sigma_uts`<br>Pa | Yield and ultimate tensile strengths for the particular test condition at a reported point only. |

For laser-flash units, try `osl.get("RAM2").diffusivity(300, units="mm^2/s")`. The shorthand methods return SI units by default. Profile pages use display units such as GPa or MPa and show the conversion in the example when needed.

The profile does not turn dynamic stiffness into static stiffness, a model coefficient into a local expansion slope, or conductivity from one build into diffusivity using another build's density. In the [copper profiles](../materials/profiles/c11000.md), the conversion from conventional heat units assumes International Table Btu, written `Btu_it` in Pint.

## Check availability

```python
alloy = osl.get("RAM2 HIP T62")
print(alloy.available_properties())       # All keys with any support
print(alloy.available_properties(300))    # Keys supported at 300 K
print(alloy.at(500))                      # Empty dict beyond the last point
try:
    alloy.k(500)
except osl.NoEstimateError as error:
    print(error)
```

`at(T)` returns a dictionary of `osl.Estimate` values for one temperature. Absent keys mean there is no supported estimate there. Individual property calls refuse unsupported temperatures, including a single unsupported element of an array. Invalid units, malformed inputs and withdrawn reference data propagate as errors.

## How values are selected

Selection runs independently for each property and each temperature. The order within a tier follows `metal.describe()["series"]` and the source numbers on the material page.

1. Use a direct series that covers this temperature numerically.
2. If a direct source allows a room estimate, use it inside **293.15–303.15 K**.
3. Check the explicitly listed proxies with numerical support.
4. Check the explicitly listed room proxies in the same window.

The room window is an OpenSolids convenience assumption. A nominal value has no numeric test coordinate. An ambient approximation reuses the source coordinate nearest 298.15 K. The original temperature, the label `RT` or the missing temperature stays intact in the source record. This rule never applies to strength.

The [cryogenic guide](low_temperature.md) lists source IDs for CuCrZr sheet treatments, the age-hardened 718 table and individual tensile conditions. For conventional 718 strength use `lt-tobler` at 4, 76 and 295 K, `lt-ono` at 4, 77 and 293 K or `lt-ono-2006` at 20 K. At 4 K the default is `lt-tobler`. Strength and the CuCrZr conductor modulus are point-only. At 77 K a conventional CuCrZr estimate can use a sheet for conductivity and a conductor for modulus. Read each source before treating properties as a set.

An individual table can interpolate between adjacent points within that series. A single point and a strength table support only their stated coordinates unless a non-strength point explicitly allows the room assumption. An analytical fit uses its own domain. There is no extrapolation across gaps or interpolation from the last point of one source to the first of another. A source change can still produce a jump. Plots show each input separately, including overlapping alternatives.

For a mean expansion coefficient, check the temperature at which the interval begins. The [Chen measurements](expansion_observations.md) define this mean as thermal strain divided by the change from 20 °C. For both GRCop grades, use `eps_th(T)` for estimated free strain from 20 °C to endpoints between 100 and 850 °C. The `secant` method interpolates the mean expansion coefficient between adjacent endpoints and multiplies by the temperature interval. Interpolating the strain values themselves would give a different result.

```python
mean = osl.get("GRCop-42").estimate("alpha_mean", 773.15)
assert mean.units == "1/K" and mean.reference_K == 293.15
strain = mean.value * (mean.temperature_K - mean.reference_K)
print(strain, mean.basis_K, len(mean.records()))

cu = osl.get("GRCop-42 AM")
print(cu.eps_th(773.15))  # 0.0083412, derived from expansion data
estimate = cu.estimate("eps_th", 800)
assert estimate.method == "secant" and estimate.reference_K == 293.15
print(estimate.records()[0].history["parent_row_id"])
```

This relationship uses the specified reference length and a secant mean. A local coefficient or `alpha_model` does not supply the same information.

The [diffusivity example](../examples/plots.md#grcop-diffusivity) shows how to inspect the three GRCop-42 and two GRCop-84 build groups. Those HIP groups differ from the cycled specimens above. For [316L AM](../examples/plots.md#316l-diffusivity), diffusivity uses only the three numerical setpoints for LENS coupons. Its interpolation range is 313.35–353.35 K. Ambient filament measurements remain available as observations. See [test conditions and holds](thermomechanical_observations.md).

The [GRCop-42 profile](../materials/profiles/grcop-42-am.md) illustrates a fixed-group mean. The hot conductivity series averages seven numbered series at shared temperatures, with equal weights. The trace retains all contributing IDs. The number of rows gives no assurance of statistical independence. The [expansion study](expansion_observations.md) uses its own specimen group.

## Trace a temperature sweep

Use `metal.k(T)` for a numeric array. Use `metal.sweep("k", T)` for a tuple containing one [estimate](#read-an-estimate) per temperature. The order and duplicates in the input are preserved. Pass a one-dimensional list, NumPy array or absolute temperature quantity.

```python
import opensolids as osl

cu = osl.get("GRCop-42 AM")
T = [200, 250, 400, 200]
rows = cu.sweep("k", T, missing="none")
assert rows[1] is None
assert rows[0].value == rows[3].value == 291.6
print(rows[0].source.identifier, rows[2].source.identifier)
print(rows[2].method, rows[2].basis_K)

cold = cu.sweep("k", T, source=rows[0].source.identifier, missing="none")
assert cold[2] is None
```

By default an unsupported temperature raises `osl.NoEstimateError` for the whole sweep. With `missing="none"`, a gap occupies its original position. The library still rejects invalid input, unavailable property keys, incompatible units and unknown sources. Specify `units=` for the output and `source=` to restrict the whole sweep to one dataset.

The [plotting example](../examples/plots.md#grcop-42-conductivity) breaks the line across gaps and at changes of source. Keep the same checks when sampling a sparse grid. Two valid endpoints alone cannot establish support between them. The [source table](../materials/profile_sources.csv) lists each series and its temperature support.

## Stay with one dataset

Two studies can overlap and still give different results. To compare temperatures within one dataset, pass its exact `source` ID. The source table on each profile page lists the IDs. In the explorer, open **Datasets** and select the Python link for a series to copy its call.

```python
import opensolids as osl

metal = osl.get("6061 AM")
preferred = metal.estimate("k", 300)
alternate = metal.estimate("k", 300, source="rong-6061")
for value in (preferred, alternate):
    print(value.value, value.units, value.source.identifier, value.proxy)

# Keep one conventional model across the sweep.
for t in (300, 400, 500):
    print(metal.estimate("k", t, source=alternate.source.identifier))
```

Numeric calls accept the same selector, for example `metal.k([300, 400, 500], source="rong-6061")`. They warn when a plain number would hide an approximation. An unsupported temperature, a mismatched property or a source outside the profile raises `NoEstimateError`. A source can supply several properties with different limits or test specimens. Check the trace and condition. Save the version and revisions as well as the ID to reproduce the result.

## Use with scripts and assistants

```sh
opensolids profiles --process AM
opensolids get "6061 AM" --temperature 300
opensolids get "A6061-RAM2" --temperature 100 --temperature-unit degC --property cp
opensolids get "SS316L AM" --describe
opensolids get "718 AM" --property k --temperature 500 --source snp-718
```

The CLI writes JSON to standard output. A failed lookup exits with status 2 and a JSON error on standard error. The [offline profile index](../materials/profiles.json) lists aliases, units, source coordinates, revisions and evaluation methods. Use the library to evaluate fits. Never fill absent fields with zero.

Keep `purpose`, `temperature_K`, `units`, `source`, `proxy`, `method`, `basis_K`, `input_basis` and both revision fields with a reported value. Check `reference_K` for strain and expansion. `input_basis` distinguishes original measurements, digitized values, derived values, source fits and model inputs. Where available, `row_ids` identify each contributing record. A profile has no general uncertainty model. Retrieve original records for published scatter and review decisions.

```python
r = osl.get("CuCrZr AM").estimate("cp", 473.15)
print(r.family, r.process, r.series_number)
print(r.basis_K, r.input_values, r.input_unit)
for row in r.records():
    print(row.value, row.unit, row.locator, row.uncertainty_kind, row.holds)
```

The one-based `series_number` links back to the numbered source on the profile page. `input_values` holds the table values in `input_unit` before conversion or interpolation, including any fixed-group means. Equations have no tabulated inputs. `records()` returns the underlying observations or exact reference results in endpoint order. It returns an empty tuple for literature sources and equations without catalog row IDs. Use `source.url`, `source.locator` and `material_ids` to investigate those. The [reference catalog](../materials/material_sources.md) keeps exact setpoints and [NIST fits](nist.md) separate from profile choices. The [priority matrix](../materials/priority_coverage.csv) always describes the reference and observation layers alone.

## Browse offline

Use `osl.explore()` to open the gallery or `osl.explore("CuCrZr AM")` to go straight to a material. Pick a property, choose a preview temperature, then open **Datasets** to inspect the source and inputs. Expand **Compare** to see how the same property varies across related profiles at that temperature. A dash leaves missing data visible. Switching to a related profile keeps that temperature whenever possible. The page tells you when the property or temperature changes.

Search the gallery by alloy, temper or process. For [metals with exact records only](../materials/profiles/README.md#more-metals-with-exact-records), such as Haynes 230, open the matching link to inspect the tests or equations directly. In Python, use `osl.explore("Haynes 230")` to open the family or `osl.explore("haynes-230-lpbf-bhandari")` to go straight to a test series. Use `osl.search("Haynes 230", route="LPBF")` for a list of matching IDs. Choose **All metals** to include records where the process is unspecified.

The plots use a bundled snapshot. They do not reflect providers added in your Python session. You can copy the [standalone HTML](../materials/explorer.html) to another computer. To get the local file URL on a machine without a browser, use `osl.explore("CuCrZr AM", open_browser=False)` or run

```sh
opensolids explore "CuCrZr AM" --url-only
```
