# OpenSolids 0.9.0 local verification

[Machine-readable receipt](opensolids-0.9.0.json) · [Audit and plan](../docs/decisions/condition_plan.md) · [Upgrade from 0.8](../docs/migration/conditions.md) · [Study notes](../docs/studies.md) · [Reproduction steps](../docs/release.md)

This report covers a local build from the working tree based on [0.8.0](https://github.com/mind874/OpenSolids/tree/v0.8.0). The receipt pins both distribution files and the numerical catalog. It records software checks. **No entry is a qualified design allowable.**

## What changed for a simulation

The [audit](../docs/migration/profile-audit-0.8.0.csv) examined 270 series in all 27 legacy recipes. It found [74 switches](../docs/migration/transitions-0.8.0.csv) without an intervening gap in 16 recipes. This includes both sides of isolated points. A switch identifies a review location. The count alone cannot establish metallurgical incompatibility.

Replaying the audit with the installed 0.8.0 distribution reproduced both CSVs exactly. The [migration map](../docs/migration/condition-map-0.8.0.csv) identifies a single owner for 254 series, multiple distinct owners for 13, and no replacement for three pooled density series. Each mapped condition was checked for the named source and current property key.

An ambiguous selection now stops before the first evaluation. Resolve the condition once and reuse it. [Permanent tests](../tests/unit/test_conditions.py) reproduce the old behavior privately and check both public modes.

| Query | Result with the condition fixed |
| --- | --- |
| Direct-aged LPBF CuCrZr, Kim | `obs:lt-cucrzr-lpbf-da` gives 347.8 W/(m·K) at 293 K. At 293.01 and 293.15 K it reports missing conductivity. |
| As-fabricated AlSi10Mg, Akwaboa | `obs:lc-akwaboa-7` reports 118 W/(m·K) from a chart at 373.15 K. At 373.14 K the chart series is unavailable. The Wu model has a separate ID. |
| Stress-relieved AlSi10Mg, 0°, 398.15 K | `ref:alsi10mg-lpbf-sr-0deg` returns Young’s modulus and two tensile strengths. Conductivity and Poisson’s ratio remain missing. |

## How much of 80–900 K is covered?

| Matrix | Full | Partial | Unavailable | Total |
| --- | ---: | ---: | ---: | ---: |
| [774 conditions × 76 property keys](../materials/condition_coverage.csv) | 13 | 894 | 57,917 | 58,824 |
| [774 conditions × 11 analyses](../materials/analysis_coverage.csv) | 5 | 298 | 8,211 | 8,514 |

Full requires continuous support across the closed window. A partial result can be a single reported temperature. Nominal tests without a numerical temperature stay outside this calculation. The matrices include explicit model inputs, model requirements, and separate keys for general yield and confirmed 0.2% proof or offset strength. Counts describe queries, so the same observation can contribute to more than one column.

Only the GRCop-84 handbook conductivity model supports steady conduction over the entire window. Two GRCop-84 conditions support yield and its stricter offset check, giving the other four full analysis results. **No individual condition supplies the entire 80–900 K transient thermal, linear elastic or thermoelastic input set.** The one partial thermoelastic match is a DLR CuCrZr simulation model with an assumed Poisson’s ratio.

[![Shared thermal inputs by condition over 80–900 K. No row spans the whole window continuously.](../docs/assets/plots/transient-coverage.svg)](../materials/profiles/analyses.md)

Over **400–700 K**, 12 conditions supply continuous `k`, `cp` and `rho`, including model inputs. Three examples without a simulation-input flag illustrate how much the working interval matters.

| Condition ID | Common interval for these three inputs | Important limit |
| --- | --- | --- |
| `ref:in718-lpbf-as-deposited` | 323.15–1173.15 K | [As-deposited LPBF, Table A1](https://doi.org/10.3390/app15031372). This range depends on the selected interpolation. |
| `study:thiede19-cucrzr-plate` | 300–1000 K | [Cold-worked KME plate, pp. 47–54](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf#page=47). The heat capacity fit has R² = 0.14. |
| `study:pintsuk10-ic` | 373.15–773.15 K | [Aged forged bar, interlaboratory study](https://doi.org/10.1007/s10765-010-0857-y). The lower-temperature expansion experiment remains separate. |

```python
import opensolids as osl

choices = osl.conditions(analysis="transient_thermal", temperature_range=(400, 700))
wall = osl.get("ref:in718-lpbf-as-deposited")
report = wall.check_coverage((80, 900), ["k", "cp", "rho"])
assert not report["supported"]
assert report["common"]["intervals_K"] == [[323.15, 900.0]]
```

### Priority materials

Each cell counts **distinct conditions**. The first three columns count all identities, the AM subset, and identities with any numerical temperature anywhere. Subsequent columns count any support within 80–900 K, including individual points and model inputs. The last two require the inputs to overlap on a single condition at a common temperature. Counts cannot be pooled across builds. Use the [analysis browser](../materials/profiles/analyses.md) to inspect specific records.

| Grade | IDs | AM | Any T | k | cp | ρ | εth | E | ν | Yield | 0.2% | Transient | Thermoelastic |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [CuCrZr](../materials/profiles/cucrzr.md) | 129 | 43 | 42 | 23 | 6 | 4 | 4 | 5 | 2 | 15 | 6 | 4 | 1 |
| [IN718](../materials/profiles/in718.md) | 135 | 79 | 97 | 11 | 7 | 16 | 4 | 14 | 1 | 40 | 22 | 3 | 0 |
| [GRCop-42](../materials/profiles/grcop-42.md) | 95 | 93 | 31 | 13 | 1 | 0 | 4 | 2 | 2 | 5 | 1 | 0 | 0 |
| [GRCop-84](../materials/profiles/grcop-84.md) | 27 | 12 | 20 | 5 | 3 | 1 | 3 | 0 | 0 | 9 | 8 | 1 | 0 |
| [SS316L](../materials/profiles/ss316l.md) | 69 | 52 | 36 | 8 | 2 | 16 | 0 | 1 | 1 | 4 | 2 | 0 | 0 |
| [IN625](../materials/profiles/in625.md) | 42 | 27 | 27 | 8 | 4 | 1 | 1 | 1 | 0 | 9 | 1 | 1 | 0 |
| [AlSi10Mg](../materials/profiles/alsi10mg.md) | 112 | 97 | 27 | 7 | 8 | 1 | 0 | 5 | 1 | 8 | 0 | 1 | 0 |
| [Al6061](../materials/profiles/al6061.md) | 51 | 14 | 25 | 11 | 4 | 2 | 1 | 4 | 1 | 10 | 8 | 1 | 0 |
| [A6061-RAM2](../materials/profiles/a6061-ram2.md) | 17 | 17 | 5 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [SS316](../materials/profiles/ss316.md) | 9 | 0 | 9 | 6 | 3 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| [C10100](../materials/profiles/c10100.md) | 3 | 0 | 2 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [C11000](../materials/profiles/c11000.md) | 7 | 2 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |

## What the counts represent

- [Catalog](../materials/profiles.json) contains 774 identities across 43 designations, including pairs and model conditions. Of these, 465 have an AM process and 213 a conventional process. The other 96 include contacts, joints, model inputs and records with unspecified processes.
- 383 identities have numerical temperatures, including 51 that also have nominal properties. Another 335 have only nominal properties. The other 56 retain evidence, models or restrictions without a scalar property series. The 1,925 series include 965 nominal entries, 635 discrete tables, 243 linear tables and 82 other evaluators.
- The observation packs have 4,566 rows, including 294 on hold. Of all rows, 3,461 have numeric temperatures, 950 are labeled room temperature and 155 have unknown temperature. The BAM review flagged 18 elevated-temperature resonance results on a bar with duplicated workbook cells. Its measured observations and review reasons remain accessible. See the [workbook review](../docs/studies.md#bam-resonance-bars).
- [Mechanical data](../docs/mechanics.md) include 104 specimen stress–strain traces, 286 fatigue tests with 37 censored counts, and 146 creep tests. The [nine published fits](../materials/published_models.csv) retain their temperature, stress, rate or cycle limits. A specimen trace or a rupture time alone cannot supply a constitutive law.

## Evidence checks

- The [study verifier](../tools/verify_studies.py) used 89 hash-identified source files for 3,646 table checks, 1,027 chart readings and 134 fit checks. An additional 28 Poudel values used normalized table controls. The [legacy verifier](../tools/verify_legacy.py) checked 556 items against 19 files. Some checks reuse the same observations.
- The [handbook checks](../tools/handbook_tables.py) matched 305 cells in 11 columns against pinned transcriptions. [Source notes](../docs/studies.md#recheck-original-sources) distinguish original-file hashes from normalized values. A transcription digest verifies the stored reading only. It cannot detect a mistake shared with that transcription. No third-party source collection is included in the wheel.
- The [NASA yield comparison](https://ntrs.nasa.gov/citations/20190033311) preserves Fig. 9 as approximate, discrete readings. The [AlSi10Mg treatment study](https://www.nature.com/articles/s41598-021-85047-2) distinguishes four LPBF histories and labels the conductivity as derived. A chart reading allowance measures digitization precision. It does not estimate specimen scatter.
- MuPDF reported malformed optional layer configurations for [Oschwald Fig. 3](https://elib.dlr.de/53352/1/EUCASS_Osch_paper.pdf#page=3) and [Singh Tables A1–A2](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7710886/ris_r_1528.pdf#page=23). A separate Poppler rendering at 720 dpi confirmed dark marks in all four quadrants of all 21 expected marker centers. A second text extraction with pypdf matched all 117 unirradiated cases, including holds and the censored count.

### Physical consistency checks

The [condition verifier](../tools/condition_gate.py) screened 135,430 evaluations using nominal results, reported coordinates and 401 equally spaced samples per continuous dataset. The receipt counts each underlying sample once, including the 52 nominal results accessible under both yield keys. All sampled values were finite. Checks on signs, bounded fractions and Poisson’s ratios found no violations. At shared temperatures or matched nominal reports, yield did not exceed ultimate strength in 867 bulk and four joint comparisons. Uniform elongation did not exceed total elongation in 17 comparisons.

Two conditions supplied all four thermal transport quantities on overlapping sample grids. The largest observed absolute value of `diffusivity × rho × cp / k − 1` was 0.180% for as-deposited LPBF IN718 and 0.801% for Pintsuk CuCrZr. These checks include interpolated values. They test consistency between independently interpolated columns. They cannot establish measurement accuracy or uncertainty, particularly when one column was derived from the others.

## Reproducibility

[The archived 0.8.0 index](../docs/migration/profiles-0.8.0.json) matches the tagged file byte for byte, SHA-256 `67ec1b86803ddc900e064f27a6b270ab8d4d02b07df0223ad2b9f0fef71fe145`. Use the matching 0.8.0 environment to reproduce its historical selection behavior. For new runs, preserve the wheel, dependencies and `snapshot()` of the selected condition.

The 0.9.0 catalog SHA-256 is `f6df6d004c8ba4e7694456faabd954226d331ddcf52e245d4b8a8ef31805889a`. The [condition checks](../tools/condition_gate.py) exercised 774 snapshots, 4,830 knots, 2,769 source-specific replays, 12,540 accepted probes and 6,414 expected refusals. The [offline browser checks](../tools/gallery_check.py) matched 18,954 probes, 14,523 temperature conversions and 774 coverage reports against Python. They exercised 1,961 property pages and 12 viewport widths. The [record browser](../tools/explorer_check.py) separately checked 310 charts at nine widths.

[Installed-wheel benchmarks](../docs/solver.md#performance) used five repetitions on Apple Silicon. The four conductivity curves took 2.65–13.42 ms per million-element vector and 0.35–3.41 μs per varying-temperature scalar with a prepared curve. All 4,097 sampled scalar results per curve agreed exactly with their vector counterparts. Check the [raw measurements](../docs/decisions/benchmark-0.9.0.json) for the tested domains, hashes and dependencies. These results are specific to the measured environment. A separate [check of every linear table](../tests/unit/test_condition_solver.py) matched 2,312 midpoint values, derivatives and segment integrals across 243 datasets, including forward and reverse totals.

### Package tests

The wheel was built from the source distribution. Both passed `twine check --strict`. All five environments passed the release and installation checks on the same wheel with the project source removed from the import path. The receipt records the first environment. All runs used macOS on arm64.

| CPython | NumPy | SciPy | Pint | Requests | Default installed tests | With original-file checks |
| --- | --- | --- | --- | --- | --- | --- |
| 3.11.16 | 2.4.6 | 1.17.1 | 0.25.3 | 2.34.2 | — | 2,341 passed |
| 3.12.14 | 2.6.0 | 1.18.1 | 0.26.2 | 2.34.2 | — | 2,341 passed |
| 3.13.15 | 2.6.0 | 1.18.1 | 0.26.2 | 2.34.2 | — | 2,341 passed |
| 3.14.2 | 2.6.0 | 1.18.1 | 0.26.2 | 2.34.2 | 2,331 passed, 10 skipped | 2,341 passed |
| 3.11.16 minimum | 1.26.0 | 1.12.0 | 0.25.3 | 2.31.0 | 2,315 passed, 26 skipped | 2,341 passed |

A dash in the first test column means the smaller test environment was omitted from the final rerun. The minimum configuration initially omitted the PDF extra. The complete runs used PyMuPDF 2.3, pypdf 7.4.2, openpyxl 3.1.5 and Pillow 13.0.0. The source checkout also passed all 2,341 tests with warnings treated as errors. Hosted Linux, Windows and Intel macOS jobs remain unverified for this build.

## Remaining evidence priorities

1. Obtain same-lot cryogenic heat capacity and density for CuCrZr alongside conductivity. Pure copper and Debye estimates do not establish the behavior of a given precipitation treatment.
2. Extend single-condition cryogenic and hot tests for IN718 and IN625. Keep annealed, age-hardened and printed lots separate. Resolve data gaps in GRCop-42 without transferring the GRCop-84 handbook model.
3. Collect static, co-oriented elastic and thermal expansion tests, especially for printed 316L, AlSi10Mg, 6061 and RAM2. Dynamic resonance and compression results have distinct meanings.
4. Validate time, rate and load dependence on independent specimens before using a calibrated fatigue or creep law. The packaged models have restricted domains. Extrapolation, an automatic material change after aging, multiaxial life prediction and part qualification are outside these checks.
