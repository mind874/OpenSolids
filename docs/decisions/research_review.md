# Where additional measurements would help

The [review queue](../../materials/review_queue.csv) covers 67 cells in the [priority matrix](../../materials/priority_coverage.csv). The distributed edition has 62 without matching evidence and five with only held results. A cell is one material family, manufacturing route and property. Exact temperatures, processing details and specimen alignment still matter within a cell.

## Start with five source checks

| Material and route | Properties | Evidence to inspect before distribution |
| --- | --- | --- |
| AM IN625 | Heat capacity and diffusivity | Two [Graham and King results](https://www.osti.gov/servlets/purl/2396429#page=4) at 100 °C. Confirm the IN-P3 label using the [companion paper, Table 2](https://www.osti.gov/servlets/purl/2396436). The introductory label conflicts with the results. Preserve the stated treatment and the pooling assumption. |
| AM SS316L | Heat capacity | Four DSC results at 100 °C have no hold. The [LENS flash tests](../thermomechanical_observations.md#laser-deposition) already supply diffusivity for a different process. [Tables I–III](https://www.osti.gov/servlets/purl/2396429#page=3) cover several machines. Table II reports directional diffusivity for SS-P2. It supplies no directional heat capacity. The pooled diffusivity discrepancy stays on hold. |
| Wrought SS316 | Yield and ultimate tensile strength | One Type 316 heat in [ORNL-5384, Tables 5–8](https://www.osti.gov/servlets/purl/5212341#page=33). There are 129 yield and 130 ultimate results outside the local holds. Keep the products, gauges and anneals separate. All 132 tests come from the same heat. |

This is a source review list. Confirm redistribution terms and the original test records for each source. The project has no verified open redistribution license for these extracts. The installed numerical and observation catalogs exclude them. With the two original reports, the optional [Graham and King reader](../thermomechanical_observations.md#read-local-reports) reproduces the pre-irradiation measurements separately.

One additional lead, outside the archive counts, is the [Kozlovsky et al. study of selectively melted 316L](https://journals.rcsi.science/0869-8635/article/view/507180) ([DOI](https://doi.org/10.63430/TIA202605016)). The abstract mentions calorimetry, flash testing and two print orientations. Inspect the full tables, sample-specific temperature limits, uncertainty definitions and reuse terms before importing any values.

## Read the queue

Each row has one suggested next check. The categories follow this order so that missing temperatures or held results from a second study cannot hide a more complete record.

| Next check | Cells | Meaning |
| --- | ---: | --- |
| `review_source` | 5 | A local record carries a measured label, a numerical test temperature, an SI value and no active hold. Review the sources above. |
| `review_basis` | 8 | A numerical record is available only on a different basis, such as a typical or reported value. Distinguish [C10100](https://alloys.copper.org/alloy/C10100) from [C11000](https://alloys.copper.org/alloy/C11000). Check the underlying references in [NIST Monograph 177, Tables 7.2 and 7.8](https://doi.org/10.6028/NIST.MONO.177) before attributing heat capacity to a particular stock. |
| `verify_temperature` | 3 | Recover a test temperature for the C101 modulus or 6061-T6511 yield measurements. For CuCrZr density, the [Xie paper, §2.3](https://www.sciencedirect.com/science/article/pii/S2238785425027139) gives an approximate input to the conductivity calculation. Seek the coupon, method details and temperature before using it independently. |
| `resolve_hold` | 10 | Only disputed results match. Inspect the hold IDs and the specific measurements involved. For GRCop expansion, keep [mean expansion and local slopes](../expansion_observations.md) separate. |
| `find_evidence` | 41 | Neither the distributed catalogs nor the checked local collection contains a matching record. Other laboratories may have data. |

The counts cover **551 additional local records** from 19 source IDs. Of these, 251 are held, 293 have a numerical temperature and SI value without a hold, and seven have an unknown temperature without a hold. Of the 293, 265 carry the measured label. No row in this queue has been approved for evaluation. The counts cannot establish statistical independence. One paper can have several source IDs.

The [generator](../../tools/priority_review.py) uses only reconciled local rows and removes stable IDs already in either released catalog. The same family, route and property must all match. A route-unspecified NIST fit cannot fill a wrought gap. A certifying heat treatment cannot supply a test temperature. Rows available under a different property definition are excluded. The archive's AM 6061 sources include [additive friction stir deposition](https://vtechworks.lib.vt.edu/bitstream/handle/10919/111285/Wells_MC_T_2022.pdf?isAllowed=y&sequence=1#page=111) and [material extrusion](https://doi.org/10.3390/jmmp9120396). These deposits cannot satisfy the wrought 6061 scopes. The archive columns describe only the additional records. The separate `installed_holds` column counts held results in the distributed catalog.

## Local review decisions

The [reviewed view](../observations.md) applies the following 19 holds in addition to the copper identity checks. The historical database retains its original rows. The local review digest includes the precise affected IDs, reasons and note corrections. A later pack cannot replace any of these records without an explicit review.

| Hold ID | Rows | Decision and source |
| --- | ---: | --- |
| `cortis-water` | 9 | [Cortis et al., Table 3 and §2.1](https://www.mdpi.com/2075-4701/15/6/604) give three repeat Archimedes weighings on each GRCop-42 cube. The printed water-density magnitude is 9.9777. [NISTIR 7383, equation 1](https://www.nist.gov/system/files/documents/2017/05/09/NISTIR_7383_2013-04-24_2015-01-14.pdf#page=14) gives approximately 0.998 g/cm³ at 22 °C. Confirm the instrument setting. The bath temperature is approximate. No density correction or transfer to other geometries is made. |
| `ornl-elongation-neck` | 4 | [Table 5, footnote b](https://www.osti.gov/servlets/purl/5212341#page=33). The two-inch gauge missed the neck on tests 15541, 15545, 15548 and 15550. Only that elongation is held. |
| `ornl-temperature` | 2 | [Table 6](https://www.osti.gov/servlets/purl/5212341#page=34). Test 17365 follows a separate 316 °C result and departs from the [nominal sequence](https://www.osti.gov/servlets/purl/5212341#page=32). Both strengths retain the printed 315 °C pending the test log. The paired Fahrenheit entry is consistent with integer rounding. |
| `ornl-yield-units` | 1 | [Table 7](https://www.osti.gov/servlets/purl/5212341#page=43). Test 15455 lists 126 MPa and 18.5 ksi for yield. [Converting ksi](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8) gives about 127.55 MPa. The difference exceeds the combined rounding allowance of 0.845 MPa. The ultimate strength is unaffected. |
| `ornl-gauge-fracture` | 2 | [Table 8](https://www.osti.gov/servlets/purl/5212341#page=44). The specimen for test 17615 broke at the gauge marks. OpenSolids conservatively flags both strengths. The source does not declare them invalid. |
| `sandia-fdtr-comparison` | 1 | [Sandia, Table 1 and §3.1](https://www.osti.gov/servlets/purl/2432179#page=13). The FDTR central heat capacity is below the conventional interval while the text describes a higher value. The [reported error](https://www.osti.gov/servlets/purl/2432179#page=27) overlaps that interval. Retain the number and unknown temperature. |

## Reproduce the review

With the [optional historical index](../observations.md) present, run the following commands from the repository root. The second command also checks the archived PDFs, using PyMuPDF. These files and the index stay outside the wheel.

```sh
python tools/priority_review.py
python tools/priority_review.py --raw .research-work
```

The document check verifies all four file digests before reading their tables. It compares 132 temperature pairs and 264 strength pairs with the original units at printed precision. The scan resolves four OCR mistakes. On PDF page 33 test 15548 shows 649 °C. On page 34 test 16837 shows 25.6 ksi. On page 43 the first test IDs are 15452 and 15453.

```python
from opensolids import observations

db = observations.reviewed_research(".research-work/evidence.sqlite")
row = db.get(source_id="ss-ornl78", locator="Table 7, test 15455", property="sigma_y")
assert row.held and "ornl-yield-units" in row.holds
assert not db.get(source_id="ss-ornl78", locator=row.locator, property="sigma_uts").held
```
