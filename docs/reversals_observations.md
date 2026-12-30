# Axial fatigue of LPBF AlSi10Mg

The [Mendeley Data v2 workbooks](https://data.mendeley.com/datasets/w4vsnk9z6w/2) give 72 tested specimens across nine combinations of parent geometry and final thickness. **53 specimens separated and 19 reached the stop limit.** Each reported count uses reversals. The 19 runouts establish lower bounds only. The catalog provides no endurance limit, fitted curve or life prediction.

```python
from opensolids import observations as obs

db = obs.reversals()
events = db.find(property="fatigue_reversals", event_observed=True)
runouts = db.find(right_censored=True)
assert (len(events), len(runouts)) == (53, 19)

r = db.get(specimen_id="T3w")
assert r.life_unit == "reversal" and r.right_censored
assert r.value == 10_000_000 and r.history["failure_reversals"] is None
assert r.history["max_stress_Pa"] == 100_000_000

failure = db.get(specimen_id="T1W_2 (5)")
assert failure.event_observed and failure.value == 321_770
assert failure.history["parent_geometry"] == "Wall"
assert failure.history["thickness_mm"] == 1
```

## Reading the counts

`value` and `value_SI` preserve the worksheet’s **2Nf** count with dimensionless unit `1`. Use `life_unit="reversal"` to distinguish this study from records in cycles. Two reversals make one cycle. A runout at 10,000,000 reversals means the specimen survived 5,000,000 cycles. Retain `right_censored=True` if converting the count. The actual failure count remains unknown.

| Maximum stress (MPa) | Separations | Right-censored runouts | Tested |
| ---: | ---: | ---: | ---: |
| 100 | 5 | 11 | 16 |
| 110 | 12 | 8 | 20 |
| 125 | 27 | 0 | 27 |
| 150 | 9 | 0 | 9 |

The [results workbook](https://data.mendeley.com/public-files/datasets/w4vsnk9z6w/files/6cb06a62-f77c-4d56-b7a1-292c0e8f3d13/file_downloaded) records the specimen ID, maximum stress and reversal count in columns C–E of `AlSi10Mg Test Results`. Its second sheet, `Based on Condition`, summarizes each group. In the [mapping workbook](https://data.mendeley.com/public-files/datasets/w4vsnk9z6w/files/12b85b96-19f4-4099-9301-441e013ca6d5/file_downloaded), H identifies fatigue-tested specimens. Column G **calculates** runout status from H and the count in F. The stored flag and formula agree for every row. These two workbooks describe the same tests. The flag supplies no independent measurement of the stopping time.

Use `locator` for the count, `loading["status_locator"]` for the mapping and `history["workbook_row"]` and `history["mapping_row"]` for the original row numbers. The `history["end_reversals"]` field always records an integer. `history["failure_reversals"]` is populated only at separation.

## Geometry and loading

The condition ID starts with `dur-al-`. The letter identifies the parent geometry and the digit gives the final specimen thickness in mm. Each cell below shows **tests / runouts**.

| Parent geometry | 1 mm | 2 mm | 3 mm |
| --- | --- | --- | --- |
| Wall | `w1` 7 / 3 | `w2` 10 / 2 | `w3` 8 / 2 |
| Small block | `s1` 7 / 3 | `s2` 8 / 1 | `s3` 8 / 1 |
| Large block | `l1` 7 / 2 | `l2` 8 / 2 | `l3` 9 / 3 |

Parent size varies with final thickness, so these results cannot isolate thickness effects. No unique parent identity or build-axis direction is inferred. Use the exact short IDs `T1S`, `T1L` and `T3w`. The last has a lowercase w.

The [protocol citation, §4](https://doi.org/10.1016/j.dib.2026.113449) corroborates the study-level context in each observation’s `loading` fields. The specimens were stress relieved, cut by wire EDM and polished. The axial tests used force control, a sinusoidal waveform at 5 Hz and minimum-to-maximum stress ratio 0.1. Complete separation defines failure. `loading["max_stress_MPa"]` is the peak stress. Each record has `n=1`. The two workbooks supply no individual temperature, calibration trace or uncertainty on life. Query `temperature="RT"` for the reported room-temperature condition. No numerical temperature is assigned.

Columns I and J of the mapping file record X-ray CT and fractography status. Four of the tested specimens have `history["xct_scanned"]` set. Five additional CT specimens have no fatigue test and are excluded. Of 53 separations, 45 have `history["fractography"]` set. A missing image cannot determine whether a specimen failed. No scans, defect measurements or images are included.

## Attribution and review

Keivan Rahmdel, [*PartGeometry_17-4PHSS&AlSi10Mg*, Mendeley Data, version 2](https://doi.org/10.17632/w4vsnk9z6w.2), 13 October 2026. The [repository](https://data.mendeley.com/datasets/w4vsnk9z6w/2) and [DataCite record](https://api.datacite.org/dois/10.17632/w4vsnk9z6w.2) identify [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). OpenSolids selected the tested AlSi10Mg rows, joined the two workbooks, added case IDs and censoring fields, and converted peak stress to Pa. No contributor endorsement is implied.

`dur-al-life` and `dur-al-map` identify the two workbook files. Each row carries their URLs and SHA-256 digests in `support`. The [companion publication](https://pubmed.ncbi.nlm.nih.gov/43146253/) by Rahmdel, Pegues, Lowney, Gagnier, Shao and Shamsaei, *Data in Brief* 69 (2026), 113449, is a methods citation only (`dur-al-method`). Its [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) terms are separate. The pack includes no article tables, prose, figures or third-party files. All 72 workbook IDs also occur in the [historical index](observations.md#optional-local-research-database). Count each once.

## Offline verification

From a checkout with the pinned research database, run the first command for the archive and pack comparison. For the second, put `Fatigue results AlSi10Mg.xlsx` and `Specimen_Mapping.xlsx` under `.research-work/durability/` and use an environment with openpyxl.

```sh
python -B tools/reversals_observations.py
python -B tools/reversals_observations.py --raw .research-work
```

Both commands verify without writing. Only `--write` regenerates the digest-pinned `reversals.json`. The raw check verifies file digests, reads all 72 tests, resolves merged labels, checks group summaries and validates all 77 AlSi10Mg mapping rows, including the formulas and their cached results. If present in the same directory, `runout-public.json` and `runout-meta.json` supply additional checks against the archived Mendeley file manifest and DataCite rights record. No network request or article file is needed.
