# Offline numerical release check for the NIST cryogenic fits

Run from the repository root with the candidate wheel installed in a clean environment. The candidate needs only the base OpenSolids dependencies.

```sh
python -B tools/nist_gate.py
python -B tools/nist_gate.py --json
```

Both commands exit nonzero on a failed check. The first prints the loaded package path and version plus the largest absolute and relative error for each property. The JSON report includes the control directory, the witness temperatures, expected and actual SI values, near-zero strain results and excluded historical rows.

The script uses the active Python import path unchanged. Check the reported path before accepting a wheel result. To run against the checkout instead, use the project’s pytest configuration with `python -m pytest tests/providers/test_nist_gate.py` or explicitly select the source and data packs.

```sh
PYTHONPATH="$(printf '%s:' src packages/opensolids_data_*/src)" python -B tools/nist_gate.py
```

## What the check establishes

The [NIST transcription](../tests/fixtures/verification/nist_reference.json) contains 24 printed columns. The [historical screen](../tests/fixtures/verification/nist_checkpoints.csv) contributes 287 checkpoint rows. When `research/checks/` exists, the script takes the originals from `nist_reference.json` and `results/nist_checkpoints.csv` there. Otherwise it uses the linked verification fixtures. The same SHA-256 pins apply to both locations after normalizing CRLF to LF. A partial research directory fails the check.

The gate checks the exact provider and canonical IDs for all ten materials, all 21 property curves and all five OFHC conductivity RRRs. It verifies source column locators, coefficients, fit errors, edition, page transcription hashes, units, validity, reference temperature and the evaluation trace. The [NIST notes](nist.md) describe source attribution, intervals, references and branch conventions.

For each of 28 branches, including four constant strain plateaus, the check combines 4,097 linearly spaced and 4,097 geometrically spaced temperatures. Equal binary64 temperatures within a curve count once. It adds all historical temperatures and checks the exact data and equation limits, each of seven joins, and neighboring representable numbers. The upper branch owns each join. It checks the original strain residual at 293 K and bisects the sign change down to adjacent binary64 inputs. Every valid landmark is checked individually and in a vector through the material method and `evaluate(..., purpose="reference")`. Excluded inputs must fail individually and in mixed vectors under the default policy and explicit extrapolation.

The oracle computes direct powers and the alternating OFHC numerator and denominator using 40-digit decimal arithmetic. It starts from the printed coefficient strings and the exact binary64 input, converts the native result to SI, then rounds to binary64. Only `expected_SI` from the historical screen serves as a numeric control. Its accepted values must agree with the independent oracle within a relative tolerance of 10⁻¹³, with an absolute allowance of 10⁻¹⁷ for strain.

## Numerical tolerances and scope

| Quantity | Acceptance criterion for each candidate value |
| --- | --- |
| Conductivity, specific heat, Young’s modulus and instantaneous expansion coefficient | Relative error ≤ 10⁻⁹ |
| Thermal strain, including the zero crossing | Absolute error ≤ 10⁻¹⁵ in dimensionless strain |

The report excludes strain magnitudes below one microstrain from relative maxima. Their absolute errors still count toward the strain limit. The relative criterion on small expansion coefficients remains in force. These are computational tolerances. The source’s fit error versus experimental measurements is a separate quantity. A sampled comparison cannot guarantee bounds between samples or establish suitability for design.

A local 0.5.0 wheel run checked **229,651 distinct material–property–temperature combinations per path**, plus 347 scalar rechecks and 68 excluded combinations. All 278 in-domain historical rows matched. The nine remaining conductivity rows were correctly rejected. Five are 1 K rows for 6061-T6, 304 and 316, including duplicate historical steel IDs. Four are 718 at 4, 293, 293.15 and 300 K.

| Property | Largest observed absolute discrepancy | Largest reported relative discrepancy |
| --- | ---: | ---: |
| Conductivity | 1.69 × 10⁻¹⁰ W/(m·K) | 1.18 × 10⁻¹² |
| Specific heat | 8.59 × 10⁻⁸ J/(kg·K) | 1.83 × 10⁻¹⁰ |
| Young’s modulus | 3.05 × 10⁻⁵ Pa | 2.17 × 10⁻¹⁶ |
| Thermal strain | 2.01 × 10⁻¹⁸ | 6.69 × 10⁻¹³ |
| Expansion coefficient | 9.87 × 10⁻¹⁸ K⁻¹ | 6.09 × 10⁻¹³ |

The largest reported relative difference occurred in the 316 specific heat fit near 267.63 K. Last digits can vary with the numerical libraries and platform. Each run measures its own maxima.
