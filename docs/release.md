# Verifying a release

[OpenSolids](../README.md) · [0.9.0 local verification](../verification/opensolids-0.9.0.md) · [0.8.0 verification report](../verification/opensolids-0.8.0.json) · [Numerical policies](numerics.md) · [Coverage by alloy](coverage.md)

For an installed copy, run `python -m opensolids verify`. Keep its JSON output with the results. It identifies the active condition revisions, frozen legacy revisions, four provider snapshots and twenty-five observation packs. It also checks the declared files and revisions against the installed pins, including the SHA-256 digest of the bundled offline explorer. A digest detects differences from a reviewed snapshot. It cannot authenticate the publisher, prove that a source is correct or establish a design basis.

For a candidate build, start from the repository root. The checks below run offline after installing dependencies. The original research archive, a PDF reader, plotting software and a browser are optional unless a step explicitly requests them.

## 1. Reproduce the code and data checks

In a clean development environment with Python 3.11 or later, run

```sh
python -m pip install -e '.[dev,pdf,viz]'
python -m pip install ruff==0.17.8
ruff check src tests tools examples
ruff format --check src tests tools examples
python -m pytest -W error -ra
python tools/pack_lock.py
python tools/notices.py
python tools/nist_rebuild.py
python tools/point_gate.py
python tools/low_temperature_observations.py
python tools/observation_gate.py
python tools/elevated_aluminum.py
python tools/surface_tests.py
python tools/copper_fatigue.py
python tools/nasa_rods.py
python tools/dlr_tension.py
python tools/cold_fatigue.py
python tools/nasa_nickel.py
python tools/profile_gate.py
python tools/audit_profiles.py
python tools/condition_gate.py
python tools/front_page.py --check
python tools/nist_gate.py
python examples/11_verify_units_and_sanity.py
python examples/12_export_material_catalog.py --check
python tools/profile_catalog.py --check
python tools/catalog_explorer.py --check
```

The normal tests run against the source tree. They exercise aliases, withdrawal, conflicting conditions, vector shapes, input validation, SI conversions, range refusals, fitted branches, observation methods and holds. Tests requiring a matching local research inventory skip in a release checkout. The optional PDF cases require `pypdf`.

| Check | Acceptance condition for 0.9.0 |
| --- | --- |
| [Provider lock](../tools/pack_lock.py) | All source dependencies resolve. Every live source is used. Files, digests, revisions and retired IDs match. No constant density or extrapolation permission is active in the reference providers. |
| [Plot gallery](../examples/plots.md) | Match the 26 SVGs, 22 comparison tables, [source list](../materials/profile_sources.csv) and [priority matrix](../materials/priority_coverage.csv) to the installed data. Check profile sweeps against scalar estimates including gaps, pinned datasets and source changes. |
| [Point controls](../tests/fixtures/verification/README.md) | 454 independently selected table cells, two annealed C10100 points and four [316L series](decisions/ss316l.md) agree with the source transcription, locator, method metadata, temperature, SI conversion and numerical lookup. The checker uses 44-digit decimal arithmetic. |
| [NIST controls](nist_gate.md) | 21 equations, 28 branches and both lookup paths pass the independent 40-digit calculation. Each path covers 229,651 temperature samples, 347 scalar checks and 68 out-of-domain probes. Nine historical checkpoints must be refused. |
| [Observation packs](observations.md) | The installed packs reproduce the reviewed hashes, 4,566 row IDs and 294 held rows. Every hold is visible. Observation and released reference IDs are disjoint. |
| [Observation conversions](../tools/observation_gate.py) | The 4,565 converted values and 596 converted uncertainties reproduce their SI values from the printed fields using exact fractions and one final float conversion. Both SI fields stay empty for the [disputed heat capacity](thermomechanical_observations.md#sintered-filament). The check covers 58 property keys, 24 unit pairs, the 12-place temperature convention, missing temperatures, expansion references, dynamic methods, distinct life units and each row lookup. See [NIST SP 811 Appendix B.8](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8) for rounded comparison factors. The [Type 316 records](steel_observations.md) identify the IT Btu assumption. |
| [Cryogenic checks](low_temperature.md#reproduce-the-checks) | A deterministic rebuild recovers all 568 records. The optional raw check verifies the original tables, fit residuals, chart calibration and marker selection. |
| [Current condition checks](../tools/condition_gate.py) | Every identity and dataset matches the catalog digest. The receipt includes checks on physical ranges and strength ordering and a thermal consistency diagnostic where k, diffusivity, density and heat capacity overlap. Supported points, nearest out-of-domain values, property domains, snapshot restoration and scalar/vector agreement pass. [Optional source checks](studies.md#recheck-original-sources) use private hash-named originals. |
| [Migration audit](../tools/audit_profiles.py) | The 0.8.0 inventory and switch probes match the archived CSVs. The [series map](migration/condition-map-0.8.0.csv) checks each successor against both its source and property key. No frozen recipe is a public numerical selection. |
| [Historical profile checks](../tools/profile_gate.py) | All 27 profile revisions resolve. The gate replays 867 distinct input row IDs, checks 11 reference equation domains and 105 [standalone source controls](../tests/fixtures/verification/profile_controls.csv), and verifies 1,685 table values in SI including reuse. An independent selector checks 8,278 profile lookups, including 1,578 expected refusals. Held observations are excluded. Replay of historical proxy choices and ambient windows is confined to the archive checks. |
| [Temperature scale checks](../tests/unit/test_profile_coordinates.py) | At each profile coordinate, room limit and equation breakpoint, the five input scales give the same value and trace or the same refusal. Adjacent representable inputs stay on the correct side and select the same sources. The 61,110 comparisons cover default and source-specific requests in K, °C, °F, °R and mK. |
| [NASA handbook fits](decisions/handbook.md) | The [table check](../tools/handbook_tables.py) verifies 305 current cells against the printed NASA columns. Supply the original PDF for re-extraction. The archived check covers 8 earlier fits, 9,562 independent 42-digit calculations and 220 historical table cells. |
| [Policy replay](migration/README.md) | The original 298 requests and 32 alias controls match their frozen historical behavior and the reviewed 0.5 reference comparison. Run `python tools/replay.py` in a Git checkout containing commit `87d49703`. |
| [Catalog](../materials/README.md) | The deterministic CSVs, source index, profile JSON, Markdown pages, SVG plots and offline HTML reproduce exactly. The priority matrix counts one cell per family, route and property. A single supported temperature can fill a cell. |

All numerical tolerances apply to software reproducing the source. Fit accuracy, experimental uncertainty, specimen variability and service suitability are separate questions.

## 2. Build once and verify the installed wheel

Use a fresh build environment. Start with a new or empty `dist/`. Keep receipts outside it. These shell commands assume Python and pip refer to the active environment.

```sh
python -m pip install build==1.6.1 hatchling==1.33.0 twine==7.0.0
python tools/compat_packages.py --out .research-work/compat-packages
python -m build --no-isolation --outdir dist .
python -m twine check --strict dist/*
```

The default build makes a source archive and builds the wheel from that archive. The [compatibility packages](../packages/README.md) are checked separately for metadata-only ownership and exact dependency pins. Keep them out of the root distribution directory.

Switch to another clean environment without an editable install. Unset any `PYTHONPATH` pointing at the checkout. Stay in the repository root and run

```sh
python -m pip install dist/*.whl pytest pypdf
python -m pip check
python -m opensolids verify
python tools/release_check.py --dist dist --tag v0.9.0 > verified.json
python -m pytest -o pythonpath= -W error -ra
python tools/replay.py
python examples/12_export_material_catalog.py --check
python tools/profile_catalog.py --check
python tools/catalog_explorer.py --check
```

The [release verifier](../tools/release_check.py) checks tag, version, exact file inventory, source and wheel contents, wheel `RECORD` hashes, installed ownership, data and notice bytes, retired lookups, evidence counts, exclusions, profile checks and numerical controls. The resulting JSON includes the Python and dependency versions, artifact SHA-256 digests, provider, observation and profile revisions, and numerical diagnostics. A failed check exits nonzero. Preserve the artifacts and successful receipt together.

The [CI workflow](../.github/workflows/ci.yml) builds once and exercises that same wheel on Python 3.11–3.14 on Linux, plus Python 3.13 on Intel macOS 26 and Windows. The [0.8.0 local verification report](../verification/opensolids-0.8.0.json) also covers Apple Silicon on Python 3.11–3.14. A separate Python 3.11 run uses NumPy 1.26.0, SciPy 1.12.0, Pint 0.25.3, Requests 2.31.0 and pytest 8.0.0 without the PDF extra. The Linux 3.12 job also [installs Playwright and Chromium](https://playwright.dev/python/docs/ci) for the offline gallery and record navigation tests. These are configured jobs. Confirm the actual job results for each candidate. The [publication workflow](../.github/workflows/publish-pypi.yml) reuses that verified artifact. A manual run on a branch performs verification only. Publishing requires a matching version tag, such as `v0.8.0`. This uses [GitHub’s ref type](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#github-context) and [caller context for reusable workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations).

The default test run rebuilds the [thermomechanical pack](thermomechanical_observations.md) from local controls. For a separate check against original figures and tables, follow the [source audit](thermomechanical_observations.md#reproduce-the-checks). The local report reader also checks all 30 results against a frozen transcription digest.

## 3. Optional visual and historical checks

The byte comparison for generated figures depends on the plotting environment, including Matplotlib and fonts. For a visual comparison, use the [example guide](../examples/README.md). The browser check requires Playwright for Python and a local Chromium executable. Supply its path as `BROWSER`.

```sh
python examples/07_generate_all_visuals.py --check
python tools/explorer_check.py --browser "$BROWSER"
python tools/gallery_check.py --browser "$BROWSER"
```

The browser checks read the local HTML, reject network requests and test filtering, details, keyboard navigation, row counts, holds and viewport widths. Switching tabs and reloading a saved link must preserve the selected record. An unavailable row or equation must show an explicit error without selecting a replacement. The gallery check opens every profile and property and exercises the copy and temperature controls. For all 15,423 preview cells it checks the displayed number and unit or the absence of a value. It parses the displayed Python examples and compares them with expected calls, then checks all 11,001 available dataset readings against source-specific lookups. Neither check needs a running server.

For an authorized matching research checkout, the following commands reconstruct the historical SQLite index and compare the reviewed extracts. Use a private working directory for the raw archive. The options below assume the original layout under `.research-work/`. Raw checks also need the applicable readers, including PyMuPDF and openpyxl. The pilot and point-control builders rely on the frozen transcription files.

```sh
python -B research/verify.py --database .research-work/evidence.sqlite
python -B tools/point_controls.py
python -B tools/priority_review.py --raw .research-work
python -B tools/reference_tables.py
python -B tools/eichler.py --raw .research-work
python -B tools/observations_pilot.py --raw .research-work
python -B tools/observations_experimental.py --raw .research-work
python -B tools/report_observations.py --raw .research-work
python -B tools/steel_observations.py --raw .research-work
python -B tools/thermal_observations.py --raw .research-work
python -B tools/ambench_observations.py --raw .research-work
python -B tools/service_observations.py --raw .research-work
python -B tools/supplement_observations.py --raw .research-work/packreview
python -B tools/bending_observations.py --raw .research-work
python -B tools/compression_observations.py --raw .research-work
python -B tools/cryogenic_observations.py --raw .research-work
python -B tools/tensile_observations.py --raw .research-work
python -B tools/reversals_observations.py --raw .research-work
python -B tools/creep_observations.py --raw .research-work
python -B tools/cucrzr_observations.py --raw .research-work
python -B tools/expansion_observations.py --raw .research-work
python -B tools/verify_baseline.py --raw --browser "$BROWSER"
```

The last command extracts the original Git revision into a temporary directory under the project and checks the original research snapshot there. When following older `research/` links to provider files, use [the archived package layout](https://github.com/mind874/OpenSolids/tree/87d49703ab3b03c216131582a5cb35f419200442/packages). The historical review refers to filenames and line numbers in that revision, including files retired in 0.7.0 or earlier. It requires that commit locally, the complete historical inventory, its analysis dependencies and the browser. It leaves the current checkout and branch in place. Historical acceptance never grants permission to activate a row in the current release. See the [review workflow](contributing_data.md) before changing any control or digest.
