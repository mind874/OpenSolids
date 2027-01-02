# Contributing material data

Start with one source, one condition and one property definition. Preserve what the source actually says, including uncertainty about identity. For the current gaps, filter the [priority matrix](../materials/priority_coverage.csv) by route and property and inspect the [catalog](../materials/explorer.html) before adding a new experiment. Use the [review queue](decisions/research_review.md) to distinguish a missing source, a reported reference value and a held result.

## Choose how to represent the result

| Evidence | Destination | What the reader can do |
| --- | --- | --- |
| Original measurement, method-specific result, derived observation, digitized marker or reported room-temperature result | [Observation catalog](observations.md) | Retrieve the record, specimen, method and limitations. No interpolation or numerical fallback. |
| Conflicting units, identity, table cells, test history or status | Hold with a stable reason and supporting locator, or keep outside distribution if rights are unresolved | Inspect the disagreement where distribution permits. A held record cannot be a numerical reference. |
| Reviewed property with an explicit numerical temperature and a reproducible source cell | A discrete reference in a numerical provider | Evaluate the exact published coordinates. A singleton is valid. |
| Published equation with reviewed coefficients, units, branch convention and independent controls | A continuous reference, currently limited to [NIST](nist.md) in the release packs | Evaluate strictly within the intersection of supported data and equation intervals. |
| Unheld reported measurements or derived values, manufacturer limits and explicit simulation inputs | A distinct [condition](profiles.md) with support, limitations and traceable basis | Compare the exact histories. Treat models and specification limits separately. |
| Unconfirmed grade, inferred condition or unresolved source terms | Separate research record | Investigate before including any values. |

A chart marker inherits the precision of the chart and its calibration. Record page, panel, marker identity, axis transforms, control points and residuals. Keep digitization error separate from experimental scatter. An isolated room-temperature label remains `RT`. A missing test temperature remains `unknown`. A furnace setting, heat treatment or pretest temperature does not identify a specimen’s test temperature.

## Adding a condition

Register an immutable ID with the [condition catalog](../src/opensolids/_conditions/_catalog.py). Reuse the reference provider or observation pack for existing evidence. For independent sources, follow [the study format](../src/opensolids/_conditions/_publication.py). Include a source fingerprint, original units, rights statement and locator. Record order and parameters for every known processing step. Preserve unknowns. Keep surface state separate from thermal history. Never modify frozen historical recipes to feed a new condition.

Publish one dataset per property and support segment. Document compatibility for every contributing group. Changing direction, heat, treatment schedule, specimen form or otherwise unverified material history needs a separate ID. A common trade name alone is insufficient. Do not derive a regression through gaps, substitute a reference temperature for a room label or convert statistical limits into typical measurements.

Add independent controls to [the verification tool](../tools/verify_studies.py) and [tests](../tests/unit/test_conditions.py). Check source terms, coordinate conversions, adjacent floating-point temperatures, vector equivalence, plotted domains and export round trips. After review, refresh the catalog pin with `python tools/condition_gate.py --write` and rebuild the [exports](../materials/README.md#rebuild) and notices. Review the changes to the [matrix](../materials/condition_coverage.csv).

## Capture the evidence

1. **Find the primary record.** Store a stable source ID, creators, title, publisher, edition, retrieval date, DOI or URL, exact file digest with its scope and an unambiguous locator. Include page and table, worksheet and cell, or the plotted series and marker. Link corrections, supplements, methods and shared datasets. Count a duplicated table once.
2. **Review reuse and attribution.** Record the terms and link, credit, changes and any restrictions on each component. Public access alone is insufficient. Keep private documents, workbooks and raw caches outside the release. The [source notices](../NOTICE.md) identify distributed extracts. If redistribution remains unclear, restrict the source to local review.
3. **Separate conditions.** Keep the reported grade and the reviewed grade, chemistry and specification, heat or lot, product form, dimensions, temper, orientation with coordinate convention, surface and thermal history. For AM add feedstock and reuse, machine and process variant, parameter set, layer and scanning details, atmosphere, build and specimen locations, support removal, stress relief, HIP, heat treatment, machining, porosity and density method where known. Label missing information explicitly. Feed wire identity alone cannot establish deposit chemistry.
4. **Keep test definitions.** Preserve the original test standard and edition when reported, specimen ID and geometry, method, loading mode and direction, strain or stress rate, temperature sensor and location, exposure duration and atmosphere. Separate proof offset from unspecified yield, tensile from compressive response, flexural or torsional dynamic measurements from static tests, engineering from true stress, and engineering strain from a mean expansion coefficient. Thermal strain needs a length reference.
5. **Record population and uncertainty.** Preserve printed strings, units, reported central statistic, sample count, uncertainty type, coverage level and correlations when supplied. A missing uncertainty stays absent. An undefined ± term retains its original label. Multiple outputs from one bar or repeated readings from one build do not supply independent lots.
6. **Keep time history and censoring.** Store cycles versus reversals, amplitude versus range, stress ratio, waveform, dwell, environment and failure criterion for fatigue. For creep, preserve initial stress, control mode, changes in load or geometry, time scale, rate definition, interruptions and the endpoint. Separate a runout, a criterion reached without rupture and an unknown event status. See [the interrupted test](observations.md#a-held-fatigue-result) and [hot service data](service_observations.md).

Do not merge SS316 with SS316L or a dual grade, C10100 with C11000 or generic OFHC, or 6061-T6 with 6061-T6511. A bare `T6511` is a temper. Confirm the alloy. An unqualified AM 6061 result stays outside both temper families. See the [C10100 decision](decisions/c101.md) for a disputed copper identity.

## Normalize without losing the original

The [canonical units](../src/opensolids/units.py) for numerical properties are listed below. Keep the original unit and value alongside each normalized point. Observations may use additional method-specific properties. Never replace an unidentified scale with an assumed unit.

| Quantity | Keys | SI unit |
| --- | --- | --- |
| Absolute temperature | `T_K` | K |
| Conductivity | `k` | W/(m·K) |
| Mass-specific heat | `cp` | J/(kg·K) |
| Density | `rho` | kg/m³ |
| Thermal diffusivity | `diffusivity` | m²/s |
| Modulus, yield, ultimate tensile strength | `E`, `sigma_y`, `sigma_uts` | Pa |
| Poisson ratio, thermal strain | `nu`, `eps_th` | 1 |
| Thermal expansion coefficient | `alpha` | 1/K |

Convert absolute temperatures using `K = °C + 273.15` or `K = (°F + 459.67) × 5/9`. Convert temperature **differences** with the scale only. Preserve the printed setpoint so conversions across offset scales can be checked without an arbitrary tolerance. For each discrete curve, use strictly increasing, unique temperatures with one corresponding value and one evidence record per point. A repeated setpoint from another condition or specimen needs separate identity or an explicitly reported statistic.

Inspect the [direct-aged CuCrZr record](../packages/opensolids_data_curated_public/src/opensolids_data_curated_public/materials/cucrzr-lpbf-dat-zheng.json) together with its [source](../packages/opensolids_data_curated_public/src/opensolids_data_curated_public/sources/lc-zheng.json). Its conductivity is a reported product of diffusivity, mass-specific heat and density. Retain that derived basis. Compare a product only where temperature, specimen, definition and units agree. A closure failure merits a hold and a source check. Never silently correct the paper or fit through a missing point.

## Stage new source material

Normal queries are offline. The two `sync` commands below access remote sources. Use a separate, new or empty output directory for each invocation. Choose the date and citation IDs appropriate to your review.

```sh
python -m opensolids sync nist-cryo --output .research-work/stage-nist
python -m opensolids sync ntrs --since 2026-12-22 --citation-id 19660013527 --output .research-work/stage-ntrs
python -m opensolids import mil-hdbk-5 --help
```

- The NIST path verifies reviewed pages and equations. To check saved pages without a network request, add [`--html-dir`](nist.md#checking-saved-pages-offline). A changed column requires source review and a fresh independent check.
- NTRS stages metadata and a withdrawal list. Use a real calendar date in `YYYY-MM-DD` format and repeat `--citation-id` for each numeric identifier. Redirects, partial feeds and estimated totals fail the check. If a supplied registry has already processed withdrawals from a complete feed, those restrictions survive a later citation failure. Check current dissemination, copyright, identity and the underlying pages separately. An API status cannot settle all rights or approve a numerical extraction.
- The local handbook importer needs an authorized PDF and `opensolids[pdf]` or a local `pdftotext` executable. Supply a one-based page, unique header, exact row count, printed units, revision, condition, product details and basis. It accepts a contiguous two-column block. Review extracted text against the page, including footnotes and exposure. The distributed handbook pack is empty.

These commands write staging files. They do not activate the records or change an installed package. Discard an incomplete staging run and investigate its cause before retrying with a new destination.

## Review a change for release

1. Keep the original evidence immutable. Add source-specific transformations and holds in a builder. For worked examples see [reference tables](../tools/reference_tables.py), [AM Bench](../tools/ambench_observations.py) and [supplemental observations](../tools/supplement_observations.py). Source IDs and row IDs are stable across corrected values. A changed measurement identity needs a new ID and an explicit review of the old one.
2. Check every included value against the primary source independently of the generator. Add separate controls, exclusions, edge tests and a documented numerical tolerance. Cover exact endpoints, adjacent representable values, mixed vectors, temperature units, aliases, competing conditions and unavailable properties. Test a negative case for each positive lookup.
3. Review release eligibility, source dependencies, attribution, counts and IDs. Run builders in comparison mode first. For an intentional reviewed change, update the particular pins and use its `--write` option only on the relevant outputs. Refresh `tools/notices.py --write` and `tools/pack_lock.py --write` with Python after reviewing the data diff. Preserve retired IDs. Avoid accepting changes by mechanically replacing expected values or hashes.
4. Rebuild the material catalog with `python examples/12_export_material_catalog.py` and `python tools/catalog_explorer.py`. Review affected charts and [migration results](migration/README.md). Update the release expectations and run the full [release checks](release.md) on the actual installed candidate.

If validating a future interpolation or prediction model, keep entire source families, builds and heats together in held-out tests. Report errors and interval coverage by condition and temperature. Check out-of-domain refusals separately. Software agreement with printed values supplies no statistical basis for extrapolation, fatigue life, safety margins or design allowables.

## Respond to a withdrawal

A registry can immediately revoke a material, source or provider in its in-memory numerical snapshot. Cached handles sharing the snapshot follow the withdrawal. The following demonstration creates a separate registry.

```python
from opensolids import WithdrawnError
from opensolids.registry import bundled_registry

registry = bundled_registry()
steel = registry.material("ss316")
prior = steel.evaluate("k", 77, purpose="reference")
affected = registry.withdraw("ss316", reason="Example source investigation")
assert "ss316" in affected
try:
    steel.k(77)
except WithdrawnError:
    pass
else:
    raise AssertionError("A cached handle survived withdrawal")
assert prior.value > 0
```

For a reviewed NTRS withdrawal list, `registry.apply_redistributions(payload)` revokes matching numerical records and their dependants. This affects the live snapshot. Other processes, immutable observation packs, previously exported analyses and newly constructed snapshots require separate action. Record the reason and scope, identify all derived and mirrored records, exclude or hold the affected rows, preserve retired IDs, regenerate notices, locks and exports, and verify a replacement distribution. Notify downstream users of the affected revisions and row IDs before they rely on a historical result.
