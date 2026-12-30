# NIST cryogenic reference fits

The `nist-cryo:` provider uses the NIST Thermodynamics Research Center (TRC) web tables reviewed on 2026-12-29. The edition ID identifies this review date. Only the OFHC page shows an explicit revision, reproduced as `02/03/2010`. Each fit covers a named reference material. No AM route, orientation, product form or lot is inferred.

Use a provider ID to select a particular fit. For example, `opensolids.material("nist-cryo:stainless-steel-316").E(40, units="GPa")` evaluates the lower modulus branch. `opensolids.material("nist-cryo:oxygen-free-copper-rrr100").k(40)` selects one of five conductivity equations.

## Supported temperatures

All intervals are closed and in kelvin. The provider intersects the source data interval with the equation interval for each column. The RRR table supplies only low and high limits. The pack uses these supported intervals for both validity and recommendations because TRC gives no separate recommended interval. Earlier pack choices of 20 or 77 K and 293.15 K had no basis in these tables. There is no permitted extrapolation range.

| Material ID after `nist-cryo:` and TRC table | Conductivity `k` | Specific heat `cp` | Young's modulus `E` | Expansion |
| --- | --- | --- | --- | --- |
| [stainless-steel-304](https://trc.nist.gov/cryogenics/materials/304Stainless/304Stainless_rev.htm) | 4–300 | 4–300 | 5–293, switch at 57 | `eps_th` 4–300, plateau below 23 |
| [stainless-steel-316](https://trc.nist.gov/cryogenics/materials/316Stainless/316Stainless_rev.htm) | 4–300 | 4–300, switch at 50 | 8–294, switch at 50 | `eps_th` 4–300, plateau below 23 |
| [aluminum-6061-t6](https://trc.nist.gov/cryogenics/materials/6061%20Aluminum/6061_T6Aluminum_rev.htm) | 4–300 | 4–300 | 2–295 | `eps_th` 4–300, plateau below 18 |
| [inconel-718](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm) | 6–275 | — | — | `eps_th` 4–300, plateau below 20 |
| [oxygen-free-copper](https://trc.nist.gov/cryogenics/materials/OFHC%20Copper/OFHC_Copper_rev1.htm) | — | 4–300 | — | `alpha` 4–300 |
| [oxygen-free-copper-rrr](https://trc.nist.gov/cryogenics/materials/OFHC%20Copper/OFHC_Copper_rev1.htm) followed by 50, 100, 150, 300 or 500 | 4–300 | — | — | — |

The aluminum and steel conductivity equations extend down to 1 K, with data starting at 4 K. The 718 conductivity equation spans 4–300 K, with data at 6–275 K. The strict default therefore rejects 293.15 K for 718 conductivity and 304 modulus.

## What the numbers represent

- SI units are W/(m·K), J/(kg·K), Pa, dimensionless strain and 1/K. The modulus coefficients are scaled by 10⁹. The strain polynomial and plateau are scaled by 10⁻⁵. The OFHC coefficient of expansion uses a log-base-10 intercept shift of −6 from ppm/K.
- Each switch belongs to the upper branch in OpenSolids. TRC gives overlapping endpoints for the two-column fits and only strict inequalities for the strain plateau. Small jumps remain in the [source equations](../tests/fixtures/verification/nist_boundaries.csv). For 316 specific heat, the left limit and upper value at 50 K are about 100.390 and 100.239 J/(kg·K).
- `eps_th` uses the printed reference length at **293 K**. The direct fits retain residuals at that point, up to about 1.13 microstrain in absolute value. Setting a different `T_ref` rebases by the ratio of lengths. `alpha` is a separate OFHC coefficient. This table supplies no strain reference for that coefficient.
- For OFHC conductivity, let `z = sqrt(T)`. Evaluate `10 ** ((a + c*z + e*z**2 + g*z**3 + i*z**4) / (1 + b*z + d*z**2 + f*z**3 + h*z**4))` with the nine published coefficients in order a through i. There is no sampling, interpolation across RRRs or assumed RRR for plain OFHC.
- The web edition gives OFHC specific heat coefficient d = −18.996. The [2000 paper, Table 2](https://trc.nist.gov/cryogenics/Papers/Material_Properties/2000-Cryogenic_Material_Properties_Database.pdf#page=4) gives −18.99640, changing the 300 K result from 389.402 to 383.988 J/(kg·K). The intended precision is unresolved. The [edition comparison](../tests/fixtures/verification/nist_editions.csv) preserves the earlier results separately.
- TRC identifies 316 only. The aluminum heading identifies 6061-T6 only. OFHC groups C10100/C10200 and establishes no individual grade or C11000 qualification. The 718 heading reads N107718. The UNS N07718 alias is supported by [Special Metals, page 1](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-718.pdf#page=1).

## Reproducibility

The source is the National Institute of Standards and Technology (NIST), Cryogenic Material Properties. See the [NIST licensing and attribution guidance](https://www.nist.gov/open/license). On 2026-12-29 OpenSolids converted units, restricted the domains and selected branch ownership as described above. Users are responsible for verifying accuracy, currency and suitability of NIST data and derived products. These fits provide no certification or design allowables.

Each curve’s `metadata["source_fits"]` holds original coefficients, units, ranges and fit errors by table and data column, numbered from one excluding row labels. A curve fit error relative to data describes the fit and supplies no statistical confidence interval. For RRR, `data_K` is null and `equation_K` records the published low and high limits. The source metadata digest covers the full page’s ordered array of normalized columns serialized with `json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()`. This hash covers the [transcription](../tests/fixtures/verification/nist_reference.json) after replacing ID, URL and segment annotations with RRR where relevant. It does not authenticate HTML bytes.

From the checkout, run `python -B tools/nist_rebuild.py` to compare all 21 pack files byte for byte. The explicit `--write` flag regenerates reviewed files only. Renew the repository integrity lock separately when releasing an intentional change. The runtime uses packaged data and never requires the research directory.

Run `pytest tests/providers/test_nist_*.py` to check parser behavior, staged sync, source pins, the [independent checkpoints](../tests/fixtures/verification/nist_checkpoints.csv), both sides of each switch and all five RRR equations. The tests select only the provider IDs in the historical screen and use the independent expected column.

`opensolids sync nist-cryo --output <empty-directory>` rechecks the reviewed page URLs. This optional network operation rejects HTTP failures, changed equations, unknown editions and changed columns before writing. The staging manifest also records SHA-256 digests of the response bodies. Use `--max-materials N` to limit the number of staged records. Review revised pages and update the pinned transcription before accepting any edition change.


## Checking saved pages offline

If the site is unavailable or declines an automated request, the installed reference data and the offline release checks remain usable. For a source comparison, use authorized, unmodified UTF-8 HTML pages with the following local filenames, in table order.

| Original page | Filename |
| --- | --- |
| 304 stainless | `nist_304.html` |
| 316 stainless | `nist_316.html` |
| 6061-T6 | `nist_6061.html` |
| Inconel 718 | `nist_in718.html` |
| OFHC, including the five RRR columns | `nist_ofhc.html` |

```sh
opensolids sync nist-cryo --html-dir .research-work/nist-pages --output .research-work/nist-comparison
```

The saved-page path makes no network requests. The same parser checks the heading, edition, fits, units and domains. A missing, linked or changed input fails the comparison before any material is written. The manifest distinguishes `saved_html` and `https`, records the input byte hashes, and is written last. The hashes identify the bytes checked. They cannot establish where a user-supplied file came from. Preserve the page URLs, capture date and access record separately.
