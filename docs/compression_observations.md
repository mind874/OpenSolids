# IN625 compression at three temperatures

The [NIST AM Bench MaCTO experiment](https://doi.org/10.18434/mds2-2681) supplies **57 observations from six cylinders**. Each cylinder contributes one 0.2% offset compressive yield and eight or nine stresses at specified true strains. The measurements share a build and the stresses on each cylinder share a loading history. There are no review holds. These results support exact retrieval only.

```python
from opensolids import observations

tests = observations.compression()
result = tests.get(specimen_id="V2", property="stress_compressive_true_10", temperature=773)
assert result.value == 903 and result.unit == "MPa"
assert result.history["true_strain"] == -0.10
assert result.locator == "Sheet1!F6 | BD-773K"
assert not tests.find(specimen_id="V2", property="stress_compressive_true_35")
```

## Choose a cylinder and a stress definition

[Table 3 in the test protocol](https://www.nist.gov/system/files/documents/2022/06/17/AMB2022-04%20Measurement%20and%20Challenge%20Descriptions_1.02.pdf#page=12) maps the six benchmark cases to the cylinders below. Each temperature is the nominal kelvin coordinate in the [answer workbook](https://data.nist.gov/od/ds/mds2-2681/CHAL-AMB2022-04-MaCTO%20submission%20ANSWERS.xlsx). For example, the protocol calls 523 K the 250 °C test. Query 523 K to retrieve it. Exactly 250 °C converts to 523.15 K and gives no match.

| Condition | Orientation | 298 K | 523 K | 773 K | Rows |
| --- | --- | --- | --- | --- | --- |
| `ni-625-b3-bd` | build Z | V3 | V1 | V2 | 28 |
| `ni-625-b3-td` | transverse Y | TT3 | TT1 | TT2 | 29 |

- `compressive_yield` preserves column B's 0.2% offset definition. The yield heading leaves the engineering versus true stress convention unspecified. The offset does not specify the strain at yield.
- `stress_compressive_true_XX` uses columns C–K. The suffix gives the absolute percentage of **negative true strain** at −1, −2, −5, −10, −15, −20, −25, −30 or −35%. The stress is the source's **positive compressive magnitude** in MPa. The signed fraction and percent remain in `history["true_strain"]` and `history["true_strain_pct"]`. The only stress conversion multiplies by one million for Pa.
- K5, K6 and K9 are unavailable. Sheet1!A11 explains that V1, V2 and TT2 did not reach −35% after correction for machine compliance. An absent coordinate supplies no event, runout or interpolated stress. No per-result uncertainty or replicate count was assigned.

## Method and provenance

The [protocol, §§1–2, 2.3.1 and 3.4](https://www.nist.gov/system/files/documents/2022/06/17/AMB2022-04%20Measurement%20and%20Challenge%20Descriptions_1.02.pdf) identifies an as-built LPBF IN625 bridge made on an EOS M270 with no stress relief. Wire EDM produced cylinders from part AMB2018-625-CBM-B3-P3. The six selected cylinders are a subset of ten. Keep the [B2 tensile measurements](ambench.md) and the diffraction specimens separate. The common `ni-nist-2588` split block tracks the challenge family. Only `ni-nist-2681` supplies these results.

The method is `uniaxial_compression` at a nominal 0.001/s after a 15–20 minute soak. V3 and TT3 used strain control with faster displacement before yield and molybdenum disulfide lubrication. The elevated-temperature tests used constant crosshead displacement rate and boron nitride. An extensometer measured relative platen displacement. The answer sheet gives results derived from the experiments. No predictions, grading scores, tensile strengths or continuous curves are supplied.

Robert Carson (Lawrence Livermore National Laboratory) and Lyle Levine (NIST), [AM Bench 2022, mds2-2681](https://data.nist.gov/pdr/lps/ark%3A/88434/mds2-2681), archived metadata v1.1.1. Republished courtesy of the National Institute of Standards and Technology. On 2026-12-29 OpenSolids selected numerical facts, linked specimen IDs, retained strain signs and converted stress units. [NIST non-SRD terms](https://www.nist.gov/open/license) apply to NIST contributions. Other contributors retain their rights. The files themselves remain with NIST. See the [distribution notice](../NOTICE.md) for the disclaimer and terms.

## Offline verification

Use `python -B tools/compression_observations.py` with the frozen evidence index. Add `--raw .research-work` to check all 57 numeric cells, three unavailable cells, published file hashes, metadata, protocol and specimen assignments. Original-file checks require openpyxl and PyMuPDF. Under `.research-work/nickel/`, the archived files are `2681.json`, `2681ans.xlsx`, `nist625.pdf`, the [calibration workbook](https://data.nist.gov/od/ds/mds2-2681/AMB2022-04-MaCTO_calibration_data.xlsx) as `2681cal.xlsx` and its [readme](https://data.nist.gov/od/ds/mds2-2681/README%20for%20AMB2022-04-MaCTO_calibration_data.docx) as `2681.docx`. The calibration data check the V2 and V3 offset yields and the range of the corrected strain estimate in column T. They supply no extra observations. The builder compares bytes by default. Only `--write` restores the pinned JSON.
