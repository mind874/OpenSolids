# Where the NASA fits apply

[Inconel 718](../../materials/profiles/inconel-718.md) and [GRCop-84 AM](../../materials/profiles/grcop-84-am.md) use eight correlations from Milner, Karkos and Bowers, [NASA SNP-HDBK-0008, revision 3.1](https://ntrs.nasa.gov/citations/20240004217). The [printed 718 profile](../../materials/profiles/inconel-718-am.md) also uses them as explicit approximations when matching AM evidence runs out. The fits assume theoretical density. Actual build porosity, heat treatment and orientation remain unresolved.

The limits below are inclusive. Page numbers refer to the PDF. The right column counts table entries reproduced at the published precision inside each interval.

| Profile source | Quantity | K | Native unit | NASA table and fit | Checks |
| --- | --- | --- | --- | --- | ---: |
| `snp-718` | Conductivity | 115–1367 | W/(m·K) | [81](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=81) | 26 |
| `snp-718` | Specific heat | 5–1100 | J/(g·K) | [87](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=87) | 24 |
| `snp-718` | Density | 5–1500 | kg/m³ | [79](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=79), [83](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=83) | 29 |
| `snp-718` | Young’s modulus | 100–1367 | GPa | [91](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=91) | 27 |
| `snp-718` | Poisson ratio | 100–1367 | 1 | [95](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=95) | 27 |
| `snp-84` | Conductivity | 80–1173 | W/(m·K) | [230](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=230) | 30 |
| `snp-84` | Specific heat | 293–1173 | J/(g·K) | [236](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=236) | 30 |
| `snp-84` | Density | 70–1273 | kg/m³ | [228](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=228), [232](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=232) | 27 |

## Read the result

```python
import opensolids as osl

metal = osl.get("718 AM")
preferred = metal.estimate("k", 500)
handbook = metal.estimate("k", 500, source="snp-718")
for r in (preferred, handbook):
    print(r.value, r.units, r.method, r.source.locator, r.proxy)
```

The regular lookup uses LPBF data at this temperature. The explicit call returns the handbook proxy. Both keep their own source, units and applicability. An estimate with `method="handbook"` evaluates a correlation directly. See [the code](../../src/opensolids/_profiles/_handbook.py) and the coefficients in `metal.describe()["series"]`. The [exact catalog](../../materials/material_sources.md) and [priority matrix](../../materials/priority_coverage.csv) exclude these estimates.

## Decisions at the limits

- **718 conductivity** uses only the higher temperature branch. The [NIST correlation](../nist.md) has priority wherever it applies within the stock profile. Direct printed data take priority within the AM profile.
- **718 specific heat** at 1150 K gives approximately 0.673417 J/(g·K) from the first branch. The printed value is 0.671 and the stated second branch begins above 1150 K. This discrepancy exceeds rounding of the first branch to three decimal places. We stop at 1100 K and exclude the constant branch. Other identified sources can still give values above 1100 K.
- **718 stiffness and Poisson ratio** have an open lower limit at 84 K in the equations. We start at the next tabulated temperature. The original test modes are mixed or unresolved. The explicitly dynamic measurements remain separate under `E_dynamic`.
- **Density** uses each alloy’s own expansion fit. For 718 the low branch includes 294 K. The high branch starts immediately above it. The gallery breaks the line there. The density fit extends to 1588 K in the original source. [The handbook’s 718 summary](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=77) lists melting at 1533 K. [Special Metals, p. 1](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-718.pdf#page=1) gives a 1260–1336 °C melting range. For solid density we stop at 1500 K, the last tabulated point below this range. We do not infer a numerical strain reference temperature from the handbook’s room temperature label. Neither a mean nor an instantaneous expansion coefficient is inferred from these density models.
- **GRCop-84** retains the LPBF conductivity, the Chen mixture heat capacity within its numerical range and the cycled-specimen mean expansion. No GRCop-84 model is transferred to GRCop-42. No handbook strength values enter the profiles.

## Reproduce the checks

[The profile check](../../tools/profile_gate.py) uses a separate transcription, 42-digit decimal arithmetic and SI units. It checks every integer kelvin in the reviewed domains and the floating-point neighbors of the density branch. Eight [spot checks](../../tests/fixtures/verification/profile_controls.csv) retain the printed resolution. These checks verify the software and fit transcription. They do not establish physical uncertainty or qualification for a particular part.

For a second comparison, get the [original PDF](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf) from NASA and install the `pdf` extra. From the repository root, run the following commands with the path to your local copy.

```sh
python tools/profile_gate.py
python tools/handbook_tables.py /path/to/SNP-HDBK-0008_SNP-Material-Handbook.pdf
```

The [table check](../../tools/handbook_tables.py) verifies the PDF SHA-256, extracts the 220 cells locally and checks each calculated value against the table’s precision. A different edition requires review. The reviewed file has SHA-256 `acab337e7dcf88cc01ab15a70abab0978a0d2c94c827ffcd709bcfb54c305021`. OpenSolids distributes its own fit implementations. See the [source notices](../../NOTICE.md#nasa-material-handbook) and [NASA terms](https://sti.nasa.gov/disclaimers/).
