# Retrieve a recorded observation

Use `opensolids.observations` to inspect a source value, its condition, measurement method and limitations. **No result in this catalog is a design allowable.** The catalog never selects a provider, fits a curve, interpolates, clips a temperature, substitutes a grade or supplies a missing measurement. Loading it leaves material evaluation unchanged.

The separate [profile interface](profiles.md) uses selected unheld observations to make estimates. Follow `estimate.row_ids` back to the original group, specimen or pair of interpolation endpoints. An observation remains an individual record even when a profile combines it with others.

For [CuCrZr, IN718 and 316L in the cold](low_temperature.md), use `obs.low_temperature()` or `opensolids observations --low-temperature`. The [CuCrZr thesis reader](low_temperature.md#read-the-optional-cucrzr-thesis) and [IN718 thesis reader](low_temperature.md#read-the-optional-lpbf-thesis) each read an original local PDF into a separate research catalog. The `cryogenic` pack covers printed aluminum alloys.

The [thermomechanical guide](thermomechanical_observations.md) covers the five added series and the optional [local report reader](thermomechanical_observations.md#read-local-reports). The latter requires two original PDFs and contributes no records to the installed catalog.

## Search all twenty-five installed packs

```python
from opensolids import observations as obs

all_tests = obs.bundled()
assert len(all_tests) == 4566 and len(all_tests.find(held=True)) == 294
for group in all_tests.discover(material="C110"):
    print(group.pack_id, group.condition_id, group.properties, group.held_count)
assert len(all_tests.find(pack_id="reports", material="C110", held=True)) == 3
```

A temperature filter of `"unknown"` matches records without an isothermal setpoint or RT label. For a varying temperature check `row.loading` for reported extrema. Results keep their original pack ID and revision. The combined view covers 59 source records and 234 conditions. It includes holds by default. Specify `held=False` to omit them. A row can be a test output, chart reading, fit evaluation or derived quantity. Multiple rows can belong to one specimen.

| Python call | Pack ID | Records | Held | Main contents |
| --- | --- | ---: | ---: | --- |
| [`obs.pilot()`](fatigue_observations.md) | `bam-pilot` | 234 | 1 | IN718 dynamic elastic measurements and 14 LPBF SS316L fatigue results |
| [`obs.bending()`](bending_observations.md) | `bending` | 54 | 1 | NIST LPBF IN718 rotating beam fatigue, including 16 runouts |
| [`obs.compression()`](compression_observations.md) | `compression` | 57 | 0 | Six LPBF IN625 cylinders, offset compressive yield and true compression stress |
| [`obs.cryogenic()`](cryogenic_observations.md) | `cryogenic` | 64 | 20 | Printed AlSi10Mg and A6061-RAM2 tensile, strain and fitted conductivity. Exact process unknown |
| [`obs.surface_tests()`](studies.md#surface-tests) | `surface-tests` | 58 | 0 | Individual CuCrZr infrared readings and two thermal fatigue panel endpoints |
| [`obs.copper_fatigue()`](studies.md#cucrzr-cyclic-holds) | `copper-fatigue` | 117 | 0 | Unirradiated CuCrZr, load and strain control, three heat treatments |
| [`obs.nasa_nickel()`](mechanics.md#in718-rupture-and-thermal-fatigue) | `nasa-nickel` | 32 | 0 | IN718 rupture times and in-phase thermomechanical fatigue |
| [`obs.cold_fatigue()`](studies.md#cryogenic-fatigue-of-in718) | `cold-fatigue` | 25 | 0 | Forged IN718, including 20 K and one censored ambient test |
| [`obs.dlr_tension()`](studies.md#dlr-copper-tests-and-model) | `dlr-tension` | 413 | 0 | Experimental tensile markers at 800 and 1000 K after three exposure times |
| [`obs.nasa_rods()`](studies.md#nasa-copper-rod-tests) | `nasa-rods` | 252 | 0 | Strength, ductility and constant-load creep before and after a simulated braze cycle |
| [`obs.elevated_aluminum()`](studies.md#elevated-temperature-aluminum) | `elevated-aluminum` | 508 | 0 | 5083-H116 and 6061-T651 tensile tests and paired secondary creep rates |
| [`obs.low_temperature()`](low_temperature.md) | `low-temperature` | 568 | 43 | CuCrZr, IN718 and 316L. LPBF heat treatments, transport, heat capacity, free strain, tension, ultrasonic properties, fracture toughness and ambient comparisons |
| [`obs.reversals()`](reversals_observations.md) | `reversals` | 72 | 0 | LPBF AlSi10Mg axial fatigue in reversals, including 19 runouts |
| [`obs.creep()`](creep_observations.md) | `creep` | 36 | 7 | LPBF and EB-PBF IN718 creep at 12 load cases |
| [`obs.cucrzr()`](cucrzr_observations.md) | `cucrzr` | 75 | 9 | Directional LPBF CuCrZr tension, thermal transport and calorimetry |
| [`obs.expansion()`](expansion_observations.md) | `expansion` | 192 | 96 | Cycled LPBF GRCop-42 and GRCop-84, mean and provisional local expansion |
| [`obs.thermomechanical()`](thermomechanical_observations.md) | `thermomechanical` | 184 | 16 | GRCop diffusivity and derived strain, 316L thermal and tensile tests, deposited IN625 |
| `obs.experimental()` | `experimental` | 451 | 61 | Six sources on stainless steel, nickel, aluminum and copper alloys |
| [`obs.reports()`](report_observations.md) | `reports` | 78 | 10 | 6061 tempers, C110 and separate studies with unresolved identity |
| [`obs.ambench()`](ambench.md) | `ambench` | 744 | 8 | LPBF IN625, eight scan and orientation groups |
| [`obs.steel()`](steel_observations.md) | `steel` | 61 | 2 | Type 316 wrought bars, two heats |
| [`obs.service()`](service_observations.md) | `service` | 90 | 1 | LPBF and hot-rolled 316L tensile and creep tests |
| [`obs.supplement()`](supplement_observations.md) | `supplement` | 4 | 1 | 6061-T6511 extrusion and C11000 wire deposit, unspecified test temperatures |
| [`obs.tensile()`](tensile_observations.md) | `tensile` | 92 | 2 | AM tension in IN718, AlSi10Mg, CuCrZr and GRCop-42 and -84, including 12 fitted exponents |
| [`obs.thermal()`](thermal_observations.md) | `thermal` | 105 | 16 | LPBF AlSi10Mg density, diffusivity, specific heat and derived conductivity |

See the [method chart](assets/plots/observation_methods.png) and [counts by study](assets/data/observation_methods.csv). The three held ETP copper indentation pressures in the reports require grade confirmation. The C11000-H2 tensile sheet observations are a separate experiment.

## One bar at one temperature

The pilot includes 220 dynamic elastic measurements from ten IN718 bars, plus [14 SS316L fatigue tests](fatigue_observations.md), one held. The pilot opens offline. Importing the module reads no dataset.

```python
from opensolids import observations as obs
from opensolids.units import UREG

db = obs.pilot()
hot = UREG.Quantity(800, "degC")
bars = db.discover(material="IN718", route="LPBF", property="E", temperature=hot)
assert len(bars) == 6
for group in bars:
    print(group.condition_id, group.condition.orientation, group.methods)

bar = db.get(
    source_id="el-bam-in718",
    condition_id="el-bam-in-a-v-1",
    property="E",
    method="dynamic_flexural",
    temperature=hot,
)
assert bar.row_id == "bab966693dc6049f26be27b1"
assert (bar.value, bar.unit, bar.T_K) == (142, "GPa", 1073.15)
assert (bar.value_SI, bar.unit_SI) == (142e9, "Pa")
assert bar.uncertainty == 4.26 and bar.uncertainty_SI == 4.26e9
assert db.get(bar.row_id).locator == "IN_A_V_1!L14"
```

One bar contributed a mean of two flexural modes. The 3% method limit is an upper bound. It provides no estimate of specimen scatter or confidence level. The method paper gives no exact transition between temperature regimes. We used the room-temperature bounds at 24 °C and the elevated limits at every higher setpoint. At 800 °C the two vertical LPBF bars average 141 GPa, while the two transverse bars average 176 GPa. Keep the build direction and thermal history attached. Neither test establishes static tensile properties or a full elastic tensor.

## A held fatigue result

```python
life = db.get(specimen_id="004A11f")
assert life.held and "bam-interruption" in life.holds
assert life.event_observed and life.life_unit == "cycle"
h = life.history
assert (h["strain_range_pct"], h["strain_amplitude_pct"]) == (0.4, 0.2)
assert (h["criterion_cycles"], h["end_cycles"], h["broken"]) == (41106, 44976, False)
assert h["nominal_temperature_degC"] == 600
cycles = {sample["cycle"]: sample for sample in h["cycles"]}
assert cycles[7001]["min_radius_degC"] == 46.4
assert cycles[7002]["min_radius_degC"] == 13.7
```

The signed limits were −0.2% and +0.2%. The source summary labels the full difference as amplitude. Here amplitude is half that difference. The reported life marks a maximum-stress criterion. The specimen remained unbroken at test end. A separate calibration specimen reached 600 °C at mid-gauge with 533 °C at its radius. On the test bar the **radius** thermocouple recorded drops in two cycles lasting over 522 s each. The seven selected cycles preserve sensor extrema and do not establish cycle-by-cycle gauge temperatures. The cause remains unresolved. Treating this as uninterrupted isothermal life is unsupported.

## Requests and results

| Call | Result |
| --- | --- |
| `db.discover(**filters)` | Tuple of matching source, condition and pack groups. Includes row IDs, explicit method labels, reported temperatures, counts of unknown and RT labels and hold counts. |
| `db.find(**filters)` | All matching observations in stable ID order. Empty tuple if there are none. |
| `db.get(row_id=None, **filters)` | Exactly one observation. Zero matches raise `ObservationNotFound`. More than one raises `AmbiguousObservation` with `row_ids`. Additional filters apply even with an ID. |
| `db.evaluate(**filters)` or `db.allowable(**filters)` | Raises `UnsupportedRequest`. No evaluation or allowable is authorized in any pack. |

Filters combine by exact, case-sensitive equality. Use `pack_id`, `material`, `grade`, `route`, `state`, `orientation`, `form`, `source_id`, `condition_id`, `row_id`, `track`, `locator`, `specimen_id`, `property`, `method`, `basis`, `statistic`, `temperature`, `reference_temperature`, `expansion_kind`, `life_unit`, `review_status`, `held`, `hold_id`, `flag`, `event_observed` or `right_censored`. `hold_id` and `flag` match a single attached entry. Unknown names fail. The three status switches require booleans. Route labels in this API match the recorded string. The broader umbrella filters such as `route="AM"` apply to `opensolids.coverage` and `opensolids.search`.

- `condition.material` uses the ledger’s separated family label. The raw material label is `condition.reported_material`. For example `SS316`, `SS316L` and `SS316/316L dual` remain distinct. Inspect `condition.grade`, `state`, `details` and `form` before comparing results. Method labels include `dynamic_flexural`, `dynamic_torsional`, `total_strain_fatigue` and reported loading modes. Missing structured method or specimen labels remain absent. Consult the statistic and notes.
- Use a scalar numerical kelvin value or a scalar absolute Pint temperature. Numerical kelvin queries compare exactly to the stored kelvin field, which the ledger groups to 12 decimal places. Celsius and Fahrenheit compare the requested magnitude with the published setpoint converted to that scale, using the original decimal value for offset temperatures. This avoids rounding a nearby request onto a test point. For converted values with recurring decimals, pass the original unit or the stored `T_K` directly. `temperature="RT"` and `temperature="unknown"` match separate nonnumeric cases. A numerical reference temperature is independent of the test temperature.
- `original` preserves source strings as transcribed. `value` and `uncertainty` use `unit`. Their SI counterparts use `unit_SI`. Missing uncertainty remains `None`. Inspect `uncertainty_kind` before any combination. Disputed source units can leave `value_SI` absent. Check `flags`, `holds`, `basis`, `statistic`, `n` and `notes` even for unheld rows.
- `event_observed` is true at the stated endpoint, false for right censoring, and `None` for unknown or inapplicable status. Neither boolean filter matches unknown status. For example, 53 compiled cycle lives in the local database have unverified censoring. Preserve `life_unit` and the string fields of `loading`. A reversal and a cycle count different events. `history` retains study-specific reading, protocol and comparison details. `support` lists supporting file digests. A byte-range digest covers only that fragment.
- Results are frozen. `row.as_dict()` returns an independent JSON-safe copy with query, IDs, locator, original values, source rights, condition, transformations, holds, software and data revisions. An ID survives a correction to a numeric value. Save the revisions with it. `db.sources` resolves dependency IDs. `split_block` and `db.source_links` in the local catalog help identify related studies. They do not prove common specimens.

## Six additional experimental sources

`obs.experimental()` opens a **separate** offline pack of 451 observations across 41 conditions. It shares no rows with the pilot. All 61 held rows remain visible with their reasons. The 390 others have no automatic approval for evaluation.

```python
extra = obs.experimental()
steel = extra.get(
    specimen_id="St_W_50_h_1", property="E",
    method="dynamic_flexural", temperature=1073.15,
)
assert steel.value == 157 and steel.unit == "GPa"
assert steel.uncertainty is None
assert steel.history["high_temperature_method_limit_pct"] == 3

sheet = extra.get(condition_id="cp-pacheco-rd", property="E", temperature="unknown")
assert sheet.value == 108 and sheet.T_K is None
assert extra.find(material="C110", temperature="RT") == ()
```

| Attribution and selected records | Scope and cautions |
| --- | --- |
| [Rehmer, Bayram, Ávila Calderón, Mohr and Skrotzki, BAM 316L v1.1](https://doi.org/10.5281/zenodo.14616480) · 387 | 185 flexural E, 184 torsional G and 18 initial densities for 15 LPBF and 3 wrought bars. Preserve the single-mode point at 900 °C and absent torsion at 800 °C for the two respective tower specimens. Two vertical walls repeat columns A–L at all ten setpoints while torsion frequencies differ. All 42 wall-group rows for this pair remain held. Another 18 hot modulus values from `St_C_3` are held for [unchanged specimen dimensions](studies.md#bam-resonance-bars). The [methods paper](https://doi.org/10.1038/s41597-023-02387-6) gives upper bounds by regime. They remain separate from the unreported per-row uncertainty. |
| [Pacheco, García-Herrera, Celentano and Ponthot, Table 1](https://doi.org/10.3390/ma13225193) · 9 | C11000-H2 sheet in three directions. Retain the reported H2 designation and unspecified test temperature. No inferred temper equivalent or yield offset. |
| [Lehmhus, Rahn, Struss, Gromzig, Wischeropp and Becker, Table A2](https://doi.org/10.3390/ma15207386) · 16 | LPBF AlSi10Mg stress-relieved on the plate. RT surface and orientation groups. Turned yield is held because Tables A2 and 3 differ. |
| [Zheng, Yan, Zhao, Deng, Bai and Peng, discussion of Figs. 9 and 11](https://doi.org/10.3390/coatings16060705) · 9 | Horizontal CuCrZr RT tensile tests in four states. Only printed numbers. The 25 °C thermal tests do not establish the tensile temperature. |
| [Hosseini, Asad and Yakout, Tables 1 and 4](https://doi.org/10.3390/jmmp8060288) · 18 | As-fabricated LPBF Al6061 without intentional additions. Temperature and sample counts unknown. Defects and brittle failures were reported. Samples 1 and 8 share an energy density but differ in laser settings. No T6 or T6511 claim. |
| [Sarafan, Wanjara, Pelletier, Atabay, Gholipour, Soost, Amos and Patnaik, Table 6](https://doi.org/10.3390/jmmp8060297) · 12 | Vertical IN718 RT tests with three surface histories. Only original tests. Modulus of toughness integrates tensile work per volume and cannot supply fracture toughness. |

These six sources use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We selected and regrouped measurements, normalized decimal commas, linked treatment and specimen information, converted to SI and retained review flags. Raw papers and workbooks remain outside the wheel. The separate [AlSi10Mg fatigue pack](reversals_observations.md) uses the CC BY 4.0 workbooks. Its methods article serves as a separate citation.

### Command line

The command prints matching observations as a JSON array by default. Use `--discover` for grouped candidates and `--get` for one identified record. The default `--bundled` searches all installed packs. Use `--pilot`, `--experimental`, `--reports`, `--tensile`, `--ambench`, `--steel`, `--thermal`, `--service`, `--supplement`, `--bending`, `--compression`, `--cryogenic`, `--reversals`, `--creep`, `--cucrzr`, `--low-temperature`, `--thermomechanical`, `--elevated-aluminum`, `--surface-tests`, `--copper-fatigue`, `--nasa-rods`, `--dlr-tension`, `--cold-fatigue`, `--nasa-nickel` or `--expansion` for one, or `--database PATH` for the matching local database. Numerical CLI temperatures use kelvin by default. To match the original units, supply `--temperature-unit degC` or `--temperature-unit degF`. A strain reference uses `--reference-temperature` in kelvin. The `--event-observed` and `--right-censored` filters require a defined endpoint status. In the bending data, check `history["status_basis"]` to distinguish explicit and inferred runouts.

```sh
opensolids observations --get bab966693dc6049f26be27b1
opensolids observations --bundled --discover --material C110
opensolids observations --steel --specimen-id 3A --property k --temperature 33 --temperature-unit degF
opensolids observations --reports --held --material Al6061-T6
opensolids observations --experimental --discover --material SS316L --route LPBF --property E
opensolids observations --experimental --condition-id ss-bam-st-w-50-h-1 --property E --temperature 1073.15
opensolids observations --experimental --source-id lc-lehmhus --held
opensolids observations --bending --right-censored --discover
opensolids observations --cucrzr --hold-id xie-inputs
```

## Optional local research database

The full research tables are separate from the wheel. From a matching project checkout with OpenSolids dependencies, build the index without downloading source files.

```sh
python -B research/verify.py --database .research-work/evidence.sqlite
python -B tools/observations_pilot.py --database .research-work/evidence.sqlite
python -B tools/observations_experimental.py --database .research-work/evidence.sqlite
python -B tools/report_observations.py --database .research-work/evidence.sqlite
```

```python
from opensolids import observations as obs

local = obs.open_research(".research-work/evidence.sqlite")
assert len(local) == 5720
assert len(local.find(held=True)) == 1103
assert len(local.find(right_censored=True)) == 41
print(local.get("bab966693dc6049f26be27b1").as_dict())
```

**Keep the archive separate.** The local index shares 2,402 row IDs with the installed packs. Three ETP copper entries, four supplemental tensile records, 184 thermomechanical rows, 508 elevated-temperature aluminum results, 252 NASA copper results, 413 DLR stress–strain readings, 117 copper fatigue cases, 25 forged 718 high-cycle tests, 32 IN718 rupture and thermomechanical fatigue tests, 58 surface tests and 568 low-temperature pack rows are outside the original index. The archive preserves its original review state. In particular, the [report review](report_observations.md#aerojet-tensile-measurements) reclassified four Aerojet plate yields as estimated from head travel and held all four. Two also carry the earlier extensometer hold. The [AlSi10Mg review](thermal_observations.md) adds 16 holds. The [Type 316 review](steel_observations.md) adds two density holds and removes two assumed replicate counts. The [316L service review](service_observations.md) resolves the source-file hold on 90 observations and adds a narrower hold on one fitted creep rate. The [CuCrZr review](cucrzr_observations.md) adds eight holds and refines one existing conflict. The [cryogenic review](cryogenic_observations.md) flags the geometry basis of twenty fitted conductivity entries, including two with prior holds. The [AM tensile review](tensile_observations.md) holds two CuCrZr ultimate strengths where the written results and plotted curves differ. The [resonance review](studies.md#bam-resonance-bars) holds 18 hot modulus values for one sheet specimen. Use the bundled packs for all 161 revised decisions. A separate [copper decision](decisions/c101.md) excludes 15 disputed stock records from distribution. Avoid summing overlapping rows or treating the absence of an archive hold as approval.

For current review decisions use `obs.reviewed_research(path)` or `opensolids observations --reviewed-database PATH`. This view joins by stable observation ID and has 7,884 results with 1,205 holds. It combines only the observation archive and packaged observations. Some historical records also appear in the numerical reference table. Check row IDs before combining datasets. The current pack takes precedence on shared IDs. An undocumented change of measurement identity or removal of a hold fails the join. Local-only rows have `pack_id="local-review"` and remain research or held records. The 15 cold-drawn copper rows are held under `Copper grade unresolved` and retain their original material label in `reported_material`. All 31 entries for the recovered H02 conductor carry `bnl-conductor-identity` because [BNL’s Figure 4](https://technotes.bnl.gov/PDF?publicationId=228249#page=7) conflicts with the specimen description and there is no certificate. The [local review table](decisions/research_review.md) identifies 19 further holds for GRCop-42, Type 316 and 316L. Scope notes for SS-P2 heat capacity and the CuCrZr density input also follow this review. Electrical resistivity is a separate quantity. OpenSolids does not convert it into conductivity.

Only open a trusted, closed local SQLite file. The read-only reader rejects journal, WAL and shared-memory sidecars. Close the writer and checkpoint the database before retrying. The reader validates schema objects, checks integrity, hashes the normalized evidence tables and closes the file before returning a snapshot. A missing database, changed evidence or unsupported schema raises `IntegrityError`. The digest covers sources, conditions, observations, screening, holds, hold links, loading, chemistry and source links. Provider selection and target reports are outside this catalog. Each bundled pack has its own byte digest. These checks detect drift against the reviewed snapshot. They do not authenticate an external database or establish permission to redistribute the full ledger. Each builder’s optional `--write` regenerates only its pinned file. With a local source cache, `python -B tools/observations_experimental.py --raw .research-work` also checks seven source digests and compares all 387 BAM cells directly to workbook XML.

## Pilot attribution

The source datasets remain under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The wheel includes creator names, credits, links, versions and changes in the pilot and its exported source records.

- Birgit Rehmer, Faruk Bayram, Luis Alexander Ávila Calderón, Gunther Mohr and Birgit Skrotzki, BAM [IN718 Young’s and shear modulus data, v1.1](https://doi.org/10.5281/zenodo.14617176). We reorganized the workbook by specimen, added SI conversions, method bounds from the [methods paper](https://doi.org/10.1038/s41597-023-02387-6) and review flags.
- Luis Ávila and Birgit Skrotzki, BAM [316L low-cycle fatigue dataset, v1.0](https://doi.org/10.5281/zenodo.23694926). We selected all 14 tests, reorganized workbook and cycle data, checked the strain conventions, converted units and documented the thermal excursion for 004A11f.
