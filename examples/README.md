# OpenSolids examples

[OpenSolids](../README.md) · [Plot gallery](plots.md) · [Python guide](../docs/profiles.md) · [Material gallery](../materials/profiles/README.md) · [Choose a lookup](#choose-a-lookup) · [Recreate plots](#recreate-the-figures)

## Build a temperature table

Use a single study for conductivity, specific heat and density. This example reads the installed data offline and prints CSV for use in another program.

```sh
python -m pip install opensolids
python examples/15_temperature_sweep.py > wall.csv
```

Run the second command from the repository root or [save the script](15_temperature_sweep.py) and run it by filename. The same property calls work in a Python session. Temperatures use kelvin. The arrays hold conductivity in W/(m·K), specific heat in J/(kg·K) and density in kg/m³.

```python
import opensolids as osl

wall = osl.get("IN718 as-deposited")
T = [473.15, 500, 673.15, 873.15]
first = wall.estimate("k", T[0])
source = first.source.identifier
k = wall.k(T, source=source)
cp = wall.cp(T, source=source)
rho = wall.rho(T, source=source)
```

[![Conductivity for as-deposited Inconel 718 with the first CSV row highlighted](../docs/assets/plots/718-conductivity.svg)](../materials/profiles/in718.md#am)

Redrawn from [Arrizubieta et al., Table A1](https://doi.org/10.3390/app15031372) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The profile covers 323.15 to 1173.15 K, excluding the disputed 1000 °C row. The tests used different specimens. The first row is a published point. The 500 K row is an estimate between two points.

```python
reading = wall.estimate(
    "k",
    500,
    source=source,
)
print(reading.method)  # linear
print(reading.basis_K)  # two inputs
print(reading.source.url)
```

For a different process, [choose a profile](../materials/profiles/README.md) and check each property's sources and limits. The [CuCrZr treatment comparison](../docs/lookups.md#check-an-exact-condition) shows how to select an individual test instead.

## Work through a plot

[![Calculated free extension of 100 mm samples of GRCop-42 and GRCop-84 at reported temperatures up to 850 °C.](../docs/assets/plots/grcop-expansion.svg)](plots.md#free-expansion)

Compare two grades using [mean expansion coefficients](plots.md#free-expansion) from [Chen et al., Appendix A](https://doi.org/10.1016/j.mtcomm.2023.106665) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Run the calculation offline or open the [CSV](../docs/assets/tables/grcop-expansion.csv). The [plot gallery](plots.md) includes more examples with source links and Python calls.

```sh
python examples/17_free_expansion.py > extension.csv
```

## Choose a lookup

| Goal | Example |
| --- | --- |
| Check a solver mesh and restore the same conductivity curve | [21 · Solver integration](21_solver.py) |
| Compare 12 sequential builds without assuming independent batches | [23 · Build variation](23_build_variation.py) · [Plot](plots.md#grcop-build-variation) |
| Inspect true stress, fatigue and rupture by specimen | [22 · Mechanical tests](22_mechanical_tests.py) |
| Plot a conductivity sweep with two sources and a gap | [16 · Plot a sweep](16_plot_sweep.py) |
| Get all 568 cold and companion records with conditions, SI units and review holds | [20 · CSV and SQLite export](20_export_low_temperature.py) · [SQL example](../docs/low_temperature.md#csv-and-sqlite) · [CSV](../materials/low_temperature.csv) |
| Compare printed and conventional CuCrZr, IN718 conductivity and cold tensile tests | [19 · Cryogenic CSV export](19_cryogenic_properties.py) · [Guide](../docs/low_temperature.md) · [Plots](plots.md#printed-cucrzr) |
| Trace a diffusivity mean to its inputs | [18 · GRCop and 316L CSV export](18_diffusivity_inputs.py) · [Plots](plots.md#grcop-diffusivity) |
| Calculate free extension from the reference temperature | [17 · Free expansion](17_free_expansion.py) |
| Export conductivity, specific heat and density for a thermal model | [15 · Temperature sweep](15_temperature_sweep.py) |
| Find an alloy and compare individual treatments | [14 · Material profiles](14_material_profiles.py) |
| Evaluate a NIST fit and read a measured modulus with its reported spread | [01 · Quickstart](01_quickstart.py) |
| Supply absolute Celsius, change output units and inspect the temperature actually used | [02 · Units and policies](02_units_and_policies.py) |
| Select CuCrZr by route and trace a single conductivity to its table | [03 · Search and provenance](03_search_and_provenance.py) |
| Check which exact conditions support a comparison at the same temperature | [04 · Availability by temperature](04_regen_trade_study.py) |
| Inspect all twenty-five observation packs, compare test methods and follow the inputs of a derived result | [08 · Specimen observations](08_database_workflows.py) |
| Recheck numerical point units, temperatures, uncertainty conversions and fit endpoints | [11 · Verification](11_verify_units_and_sanity.py) |
| Export the reference catalog | [12 · Material catalog](12_export_material_catalog.py) |
| Trace every bundled observation family, hold reason and corresponding reference conditions, plus C101 and GRCop-42 | [13 · Source audit](13_audit_focus_material_sources.py) |

For a quick comparison, [choose a condition](../materials/profiles/README.md) and call `osl.get("obs:lt-cucrzr-lpbf-da").k(77)`. See [selection and support](../docs/profiles.md).

**For a reference, choose the condition before the temperature.** For example, a single AlSi10Mg condition has different support for yield strength and Young’s modulus.

```python
import opensolids as osl

part = osl.material("alsi10mg-lpbf-sr-45deg")
print(part.curve("sigma_y").temperatures)  # (398.15, 523.15, 723.15)
print(part.curve("E").temperatures)  # (398.15, 523.15)
test = part.evaluate("E", 523.15, units="GPa", purpose="reference")
print(test.value, test.uncertainty[0]["kind"], test.row_ids)
```

A discrete model accepts only its listed setpoints. A continuous fit has `temperatures is None` and its own `valid_T_min` and `valid_T_max`. The [numerical guide](../docs/numerics.md) covers units, failures and policy limits. These reference results supply no design allowables.

For an original experiment, use the [observation API](../docs/observations.md). Its catalogs preserve the specimen, method, original unit and review status. Room temperature (`"RT"`) and unknown temperature (`"unknown"`) remain distinct.

```python
from opensolids import observations

db = observations.bundled()
for group in db.discover(material="AlSi10Mg", route="LPBF", property="k"):
    print(group.pack_id, group.condition_id, group.temperatures_K, group.held_count)

sheet = db.get(condition_id="cp-pacheco-rd", property="E", temperature="unknown")
print(sheet.condition.grade, sheet.condition.orientation, sheet.value, sheet.unit)
print(sheet.T_K, sheet.held, sheet.locator)
```

Each match keeps its own pack ID and revision. The [thermal observations](../docs/thermal_observations.md) distinguish digitized AlSi10Mg conductivity from the room-temperature density used in the paper’s calculation. The [wrought steel observations](../docs/steel_observations.md) retain Type 316 heat IDs. AM Bench uses distinct keys for engineering UTS (`sigma_uts`) and true UTS (`sigma_uts_true`).

The separate [`reports()` pack](../docs/report_observations.md) preserves experimental endpoints that cannot be used as general property models. Explore the 6061-T6511 compression tests by apparatus. The quoted temperature is the initial test temperature. Use the rate and strain in each row's notes.

```python
reports = observations.reports()
for group in reports.discover(
    material="Al6061-T6511", property="compressive_flow_stress"
):
    print(group.condition_id, group.condition.form, group.methods)
for row in reports.find(condition_id="t6-casem-frame"):
    print(row.row_id, row.T_K, row.basis, row.value, row.unit, row.notes)
```

The [316L service pack](../docs/service_observations.md) keeps each tensile and creep test separate. The [supplement](../docs/supplement_observations.md) adds a bare 6061-T6511 extrusion control and two tests from blocks built with C11000 wire. Neither study in the supplement reports the test temperature.

```python
from opensolids import observations

db = observations.bundled()
for result in db.find(material="C110", route="EB-DED", property="sigma_uts"):
    print(result.condition.grade, result.condition.state, result.temperature_kind)
    print(
        result.value,
        result.unit,
        result.uncertainty_kind,
        result.flags,
        dict(result.holds),
    )

rates = db.find(condition_id="ht-hr-creep", property="minimum_creep_rate")
for rate in rates:
    print(rate.history["case_id"], rate.T_K, rate.loading["stress_MPa"], rate.holds)
```

The EB-DED grade identifies the **feed wire**. The paper gives no local grade certificate for the deposit. The upper copper result carries a direction hold. The rolled 316L minimum rate at 650 °C and 200 MPa carries an acquisition-gap hold. The measured rupture is retained. Querying the generic `c110-am` identity supplies no property model.

**Avoid double counting.** The twenty-five packs have 4,566 distinct row IDs including 294 held results, across 234 conditions from 59 source records. Of these, 2,402 also occur in the optional 5,720-row archive. The other 2,164 comprise three held ETP copper indentation pressures, four supplemental tests, 508 elevated-temperature aluminum results, 252 NASA copper results, 413 DLR stress–strain readings, 117 copper fatigue cases, 25 forged 718 high-cycle tests, 32 NASA nickel tests, 58 surface tests, 184 [thermomechanical results](../docs/thermomechanical_observations.md) and 568 [low-temperature and companion records](../docs/low_temperature.md). Use [`observations.reviewed_research(path)`](../docs/observations.md#optional-local-research-database) for a single view with 7,884 distinct IDs and current review decisions. The historical index retains its earlier holds. Preserve source and data revisions when exporting. Different row IDs can still refer to the same specimen or publication.

## Recreate the figures

Run the scripts from the repository root. The plotting scripts need the optional `viz` extra. Use `python -m pip install 'opensolids[viz]'` for the release or `python -m pip install -e '.[viz]'` to use this checkout.

```sh
python examples/07_generate_all_visuals.py
python examples/12_export_material_catalog.py
```

[07](07_generate_all_visuals.py) runs 05, 06, 09 and 10 with the current interpreter. It replaces the seven PNGs and eleven CSVs in [docs/assets](../docs/assets/) using the noninteractive Agg backend. Run 12 separately to refresh [materials](../materials/). Run `python examples/07_generate_all_visuals.py --check` to render to a temporary directory and compare all 18 files byte for byte without changing them. Use the same library revision, numerical dependencies, Matplotlib and font stack for this check.

| Plot and script | Supporting values |
| --- | --- |
| [Fitted, measured and derived conductivity](../docs/assets/plots/curve_k_regen.png)<br>Script [05](05_plot_property_curves.py) | [NIST, GRCop-42 and IN625](../docs/assets/data/k_comparison_regen.csv) |
| [AlSi10Mg yield by build orientation](../docs/assets/plots/curve_sigma_y_regen.png)<br>Script [05](05_plot_property_curves.py) | [Means, standard deviations and counts](../docs/assets/data/sigma_y_comparison_regen.csv) |
| [IN718 flash diffusivity and derived conductivity](../docs/assets/plots/curve_diffusivity_selected.png)<br>Script [05](05_plot_property_curves.py) | [Released setpoints](../docs/assets/data/diffusivity_comparison_selected.csv) |
| [Fit endpoints and gaps in discrete data](../docs/assets/plots/policy_cucrzr_k.png)<br>Script [06](06_plot_policy_behavior.py) | [Requests, adjustments and refusals](../docs/assets/data/policy_cucrzr_k.csv) |
| [Selected conditions and property coverage](../docs/assets/plots/focus_materials_properties.png)<br>Script [09](09_plot_focus_materials.py) | [Each cell and its exact support](../docs/assets/data/focus_material_plot_status.csv) |
| [All bundled observations by source and method](../docs/assets/plots/observation_methods.png)<br>Script [09](09_plot_focus_materials.py) | [Temperature labels, holds and counts](../docs/assets/data/observation_methods.csv) |
| [6061-T6 from two independent sources](../docs/assets/plots/al6061_multidatabase.png)<br>Script [10](10_plot_multidatabase_6061.py) | [NIST conductivity](../docs/assets/data/al6061_nist_k.csv) and [NACA rod yield](../docs/assets/data/al6061_naca_sigma_y.csv) |

- [Coverage](../docs/assets/data/focus_materials_coverage.csv) includes reference records, unavailable identities and twenty-five separate observation packs. Each line identifies a condition with its grade, route and revision. The 22 property columns show the model type, temperature kind of the unheld observations or a status of held or missing. `all_properties` includes additional properties and held records. `observation_count` includes `held_count`.
- The methods figure counts each observation once by source, family, route and method. Across the twenty-five packs, 3,192 unheld results have numeric temperatures, 933 have RT labels and 147 have no single numeric temperature or RT label. A row with multiple hold reasons contributes one held count and stays outside the unheld temperature columns. AM Bench’s 744 results come from 93 miniature bars with eight properties each. Results on the same bar are related. Both the methods and coverage CSVs store `hold_reasons` as a JSON object keyed by rule, or a blank for no holds.
- The [cell table](../docs/assets/data/focus_material_plot_status.csv) separates unheld counts and row IDs from held counts, IDs and reasons. Each cell retains its revision where available, and observations carry the applicable flags. `exact_K` lists distinct numerical setpoints. Multiple observations may share a temperature. RT and unknown test temperatures have their own counts. The reference panel distinguishes a missing T6511 extrusion model from observations on plate and flat bar. Slope is the bare coupon’s apparent tensile modulus. Life and Rate are creep rupture time and minimum creep rate. Cycles and Rev. include right-censored runouts. Rev. counts reversals. Comp. is compressive yield. IR ε is effective camera emissivity. TMF is the coated panel endpoint. True σ counts DLR marker readings on a curve. Counts can span multiple stresses. The α and α avg columns separate provisional local slopes from mean coefficients referenced to 20 °C.
- [Missing cells](../docs/assets/data/focus_materials_missing_data.csv) apply only to the selected conditions in 09. [Plot exclusions](../docs/assets/data/plot_exclusions_by_property.csv) separate omitted reference records from unavailable properties in 05.
- Empty uncertainty fields mean no per-point value was supplied. The numeric exports preserve the reported values alongside conversions. A fitted sample is a calculation. Marker counts and measurement counts can differ because a marker may represent a mean.

## Figure credits

The plots select and regroup reported points, convert units and preserve source definitions. Follow the source links in the CSVs for exact tables and the installed `SourceRef` records for author lists and usage notices.

- [NIST Cryogenic Material Properties](../docs/nist.md) supplies the published conductivity fits. [Stickley and Anderson, NACA Table II](https://ntrs.nasa.gov/citations/20040035594) supplies the separate 6061-T6 rod tests.
- The articles by [Cortis et al., Table 7](https://doi.org/10.3390/met15060604), [Bhandari et al., Table 2](https://doi.org/10.3390/jmmp7050160), [Lehmhus et al., Table A2](https://doi.org/10.3390/ma15207386), [Arrizubieta et al., Table A1](https://doi.org/10.3390/app15031372) and [Kreitcberg and Brailovski, Table 2](https://doi.org/10.3390/ma15196606) are credited to their respective authors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- The C10100 coverage count refers to the annealed comparison discs in [Chenna Krishna et al., Section 3](https://doi.org/10.5402/2012/580659), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The two discrete temperatures give no intermediate values.
- See the [pilot credits](../docs/observations.md#pilot-attribution) and [experimental credits](../docs/observations.md#six-additional-experimental-sources) for the BAM and article observations counted in 09.
- [Aerojet-General Corporation, Report 2712, Tables 22–23](https://ntrs.nasa.gov/citations/19660013527) supplies T6 plate and ring tensile records. Seven yield observations remain held. [Casem and Walter, ARL-TR-10325, Figure 3 and Table 3](https://arl.devcom.army.mil/arlreport/arl-tr-10325/) supplies digitized T6511 compressive flow stress and reported indentation pressures. The plate form needs lot verification. The three ETP copper pressures remain held for grade confirmation. Preserve the reported pressure units in MPa, separate from conventional Vickers hardness numbers and tensile yield strength.
- [Akwaboa, Zeng, Amoafo-Yeboah, Ibekwe and Mensah, Tables 2–3 and Figure 2](https://doi.org/10.3390/ma16144920), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The chart counts separate AlSi10Mg measurements and digitized markers with review holds.
- [J. Matolich Jr., Battelle, NASA CR-54151](https://ntrs.nasa.gov/citations/19650024830) supplies the two wrought Type 316 specimens. Measurements at different temperatures on one bar share its thermal history.
- [Benzing, Moser, Kafka, Weaver, Derimow and Hrabe, NIST AM Bench 2022, v1.1.1](https://doi.org/10.18434/mds2-2588), [NIST terms](https://www.nist.gov/open/license). These examples group the IN625 data by result basis and review status. OpenSolids derived engineering UTS from peak force and original area. No NIST endorsement or warranty is implied.
- [Ávila Calderón et al., Tables 1–4](https://doi.org/10.1016/j.msea.2021.142223), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [service review and attribution](../docs/service_observations.md#review-and-credit) cover 316L hot tensile and creep results. The plots count individual results once and exclude group summaries.
- [Borges and Palleda](../docs/creep_observations.md), [Chen](../docs/expansion_observations.md), [Candela and Xie](../docs/cucrzr_observations.md), [Ávila and Skrotzki](../docs/fatigue_observations.md) and [Kafka and colleagues](../docs/bending_observations.md) supply the additional observation groups. See their individual source notes and the [full attributions and changes](../NOTICE.md).
- The [AM tensile comparison](../docs/tensile_observations.md) adds results by Mahtabi, Sonntag, Biffi and Di Egidio and their coauthors. Their [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) studies provide 92 observations. Plots separate group fits, tensile slopes and review holds.
- [Carson and Levine](../docs/compression_observations.md), [Rahmdel and colleagues](../docs/reversals_observations.md), [Adams and Shenton](../docs/cryogenic_observations.md) provide the additional compression, reversal and cryogenic studies. The CSVs keep unresolved test variables separate.
- [Wright, Weatherford, Sikes and Sattar, §3.1](https://doi.org/10.3390/fib14110132) and [Osipovich et al., §3.4](https://doi.org/10.3390/ma15030814), © their respective authors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The plots group the selected bare control and wire-fed copper results by method and review status.
