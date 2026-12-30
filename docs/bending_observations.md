# Rotating bending of LPBF IN718

The [NIST logbook](https://data.nist.gov/od/ds/ark:/88434/mds2-3044/fatigue_data/RBF_Results_30um.xlsx) contains **54 counted specimens**. Thirty-eight reached the study's 50% load-drop criterion, including one disputed count on hold. Sixteen were right-censored at 10 million cycles. Keep the event flag with every count. These data do not establish fracture life, endurance limits, engine service predictions or design allowables.

```python
from opensolids import observations

db = observations.bending()
assert len(db.find(held=False)) == 53
assert len(db.find(event_observed=True, held=False)) == 37
assert len(db.find(right_censored=True, flag="inferred runout")) == 4
case = db.get(specimen_id="6.2")
assert case.right_censored and case.value == 10_000_000
assert case.history["end_cycles"] == 304_730_636
assert case.history["criterion_cycles"] is None
assert db.get(hold_id="ni-cycles").specimen_id == "6.4"
```

The bundled catalog uses the same row IDs. Filter by `pack_id="bending"` or `source_id="nl-kafka-log"`. Specimen numbers are strings. Digits before the decimal indicate the build subregion. Each result records a single test with `life_unit="cycle"` and dimensionless unit `1`. All four conditions share one study and one dependence block.

| Gauge surface | Condition | Nominal stress amplitude (MPa) | Events | Explicit runouts | Inferred runouts |
| --- | --- | ---: | ---: | ---: | ---: |
| Hatch only | `nl-718-zero` | 250–490 | 13 | 1 | 0 |
| One contour | `nl-718-one` | 280–490 | 12 | 3 | 1 |
| Two contours | `nl-718-two` | 280–490 | 8 | 6 | 0 |
| Machined and polished | `nl-718-polished` | 370–700 | 5 including one hold | 2 | 3 |

## What each count means

On sheet `30um Layer Height`, B identifies the specimen, C the surface group and I the recorded end count. The same measurements appear in a [CSV export](https://data.nist.gov/od/ds/ark:/88434/mds2-3044/fatigue_data/RBF_Results_30um.csv). Both formats describe one experiment. We omitted all 16 blank counts in rows 2–71, including 9.1 and 23.2, which lack the usual red highlighting. The workbook heading for I includes failures and runouts alike. `history["end_cycles"]` preserves I as an integer. `loading["end_cycles"]` preserves it as text.

The [test protocol on pp. 9–10](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=936456#page=10) and [Figure 8 classification](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=936456#page=18) distinguish three bases in `history["status_basis"]`.

- `load_drop_by_protocol` identifies an event by the study's stop rule. The count is in `value` and `history["criterion_cycles"]`. Specimen 5.3 reached the criterion without separating. Separation remains unknown for the others.
- `explicit_runout` means column K identifies a runout. Filter with `flag="explicit runout"`.
- `inferred_runout` applies to 3.4, 4.4, 10.4 and 20.2. Column K is blank. Each exceeded the protocol threshold and the group, stress and censored count agree with the plotting rule. Filter with `flag="inferred runout"`.

Both kinds of runout have `basis="derived"`, `event_observed=False` and a common lower bound of 10,000,000 cycles in `value`. The criterion count stays unset. Specimen 6.2 underwent several restarts at the same stress. Its two partial captures cannot establish a continuous history. Their counts are never summed.

**Hold 6.4 at 700 MPa.** Cell I25 gives 396,119 cycles in both logbook formats. The [plotting script](https://data.nist.gov/od/ds/mds2-3044/fatigue_data%2FFig8_SN_plotting.m) gives 396,199 in column six of the polished series. The first count is retained on hold and the second in `history["plot_cycles"]`. The plotting series have no specimen IDs. After accounting for repeated stress and count pairs, this is the only discrepancy. The last sampled force for 6.4 was 76.78 N at 4,040 s, still about 83.6% of the target. A documented terminal counter or author correction is needed to release the hold.

## Specimen condition and loading

[Kafka et al., §§2.1–2.5](https://doi.org/10.1016/j.ijfatigue.2023.107872) describe vertical specimens from one powder lot, made with 30 µm layers. All received stress relief, hot isostatic pressing, solution treatment and two aging steps. Three groups retained their printed gauge surfaces. The polished specimens were machined after heat treatment and have a different fillet radius, 20 mm versus 10.15 mm. Surface finish alone cannot explain group differences.

Four-point force-controlled rotating bending at 6,000 rpm gives 100 cycles/s at a material point. Column G is nominal stress in MPa. At the nominal stress ratio of −1 the maximum and amplitude coincide. The pack gives `loading["max_stress_MPa"]` and `history["nominal_stress_amplitude_Pa"]`. Warping and roughness can alter actual stresses. The reported specimen temperatures of about 28–32 °C in laboratory air are a study-wide range. Query `temperature="unknown"` for individual tests. No scalar temperature was assigned.

The mean of the three caliper readings D–F is rounded to six decimal places in mm solely for reproducibility. Where present, column N equals G × M / (2H), with M the force spread and H the target force. This is stress variability in MPa. No life uncertainty was supplied. Specimen 1.1 may have experienced force bias. The logbook questions 1.4, whose stress variability is missing, and flags possible fillet involvement or warping in 3.2, 8.2 and 17.2.

## Offline checks

From a project checkout with the pinned local evidence database, run the following commands. The second requires openpyxl and PyMuPDF. Both verify without rewriting. Only `--write` regenerates `bending.json`, and only if its digest already matches the reviewed pin.

```sh
python -B tools/bending_observations.py
python -B tools/bending_observations.py --raw .research-work
```

Place unchanged archived inputs under `.research-work/ni_life/`. Use `RBF_Results_30um.xlsx`, `RBF_Results_30um.csv`, `Fig8_SN_plotting.m`, [kafka.pdf](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=936456), [nist.json](https://data.nist.gov/od/id/mds2-3044), [fatigue_data_readme.txt](https://data.nist.gov/od/ds/ark:/88434/mds2-3044/fatigue_data/readme.txt) and [logs.zip](https://data.nist.gov/od/ds/mds2-3044/fatigue_data%2FIN718_30um_RBF_test_logs.zip). Each row's `support` records the URLs and SHA-256 digests. A changed edition or metadata response requires review.

The raw check verifies attribution and hashes, cross-checks workbook cells and classifications, reads the plot series as text and inspects 56 instrument CSVs for 54 IDs. One 1.1 file is duplicated byte for byte. Two different captures belong to 6.2. The instrument files contain at most 14,999 samples each and the Cycle field always reads 1. Variable polling and partial captures prevent endpoint verification. No estimate based on frequency, elapsed time or instrument channels replaces the logbook.

## Attribution and scope

Orion Landauer Kafka, Jake Benzing, Nicholas Derimow, Philipp Schumacher, Lucas Koepke, Chad Beamer, Donald Godfrey and Nikolas Hrabe. [NIST dataset mds2-3044, version 1.0.3](https://doi.org/10.18434/mds2-3044), 2023, accessed 2026-12-29. The [federal catalog](https://catalog.data.gov/dataset/effects-of-as-built-surface-with-varying-number-of-contour-passes-on-high-cycle-fatigu-718) links to [NIST data terms](https://www.nist.gov/open/license). Republished courtesy of the National Institute of Standards and Technology.

On 2026-12-29 OpenSolids selected NIST logbook measurements, calculated mean diameters, converted nominal stress units, recorded status and common censoring bounds, and added review flags. The workbook identifies a federal NIST creator and editor. The [authorship statement on pp. 27–28](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=936456#page=27) distinguishes data curation from external build and treatment contributions. The manuscript and software are cited for methods and status checks only. Original articles, plots, software, raw archives, vendor files and HIP logs are excluded. No endorsement or warranty by NIST is implied. Keep applicable source notices with extracts.
