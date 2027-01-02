# Where the NASA fits apply

`table:snp-718` and `table:snp-84` expose eleven property columns from Milner, Karkos and Bowers, [NASA SNP-HDBK-0008, revision 3.1](https://ntrs.nasa.gov/citations/20240004217). These theoretical-density models have independent identities. Actual build porosity, heat treatment and orientation remain unresolved.

The numerical limits below are inclusive. Each fit has its own scope. Coverage flags these theoretical-density assumptions in `model_inputs`. Page numbers refer to the PDF. The right column counts table entries reproduced at the published precision inside each interval.

| Profile source | Quantity | K | Native unit | NASA table and fit | Checks |
| --- | --- | --- | --- | --- | ---: |
| `snp-718` | Conductivity | 5–100, 150–1350, point at 1367 | W/(m·K) | [81](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=81) | 30 |
| `snp-718` | Specific heat | 5–1100 | J/(g·K) | [87](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=87) | 24 |
| `snp-718` | Density | 5–1500 | kg/m³ | [79](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=79), [83](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=83) | 29 |
| `snp-718` | Electrical resistivity | 5–1500 | µΩ·m | [89](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=89) | 29 |
| `snp-718` | Shear modulus | 100–1367 | GPa | [93](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=93) | 27 |
| `snp-718` | Young’s modulus | 100–1367 | GPa | [91](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=91) | 27 |
| `snp-718` | Poisson ratio | 100–1367 | 1 | [95](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=95) | 27 |
| `snp-84` | Conductivity | 80–1173 | W/(m·K) | [230](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=230) | 30 |
| `snp-84` | Specific heat | 293–1173 | J/(g·K) | [236](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=236) | 30 |
| `snp-84` | Density | 70–1273 | kg/m³ | [228](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=228), [232](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=232) | 27 |
| `snp-84` | Electrical resistivity | 20–500, jump at 150 | µΩ·cm | [238](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=238) | 25 |

## Read the result

```python
import opensolids as osl

metal = osl.get("table:snp-718")
printed = osl.get("ref:in718-lpbf-as-deposited")
for entry in (metal, printed):
    r = entry.estimate("k", 500)
    print(entry.id, r.value, r.units, r.method, r.source.locator)
```

The handbook result evaluates a correlation directly. See [the code](../../src/opensolids/_profiles/_handbook.py) and `metal.describe()["series"]`. The [exact reference inventory](../../materials/material_sources.md) and [priority matrix](../../materials/priority_coverage.csv) exclude these estimates. The [condition matrix](../../materials/condition_coverage.csv) includes them under their own IDs.

## Decisions at the limits

- **718 conductivity** has two different limits at the open 115 K boundary, about 7.464 and 7.488 W/(m·K). The fit intervals stop and start at adjacent printed temperatures. No line or integral crosses the gap. The upper formula also excludes 1367 K. We retain its printed 28.59 W/(m·K) as an isolated point. The [NIST correlation](../nist.md) has a different identity and domain.
- **718 specific heat** at 1150 K gives approximately 0.673417 J/(g·K) from the first branch. The printed value is 0.671 and the stated second branch begins above 1150 K. This discrepancy exceeds rounding of the first branch to three decimal places. We stop at 1100 K and exclude the constant branch. Other identified sources can still give values above 1100 K.
- **718 stiffness, shear modulus and Poisson ratio** have an open lower limit at 84 K in the equations. We start at the next tabulated temperature. The original test modes are mixed or unresolved. Select `E_unspecified`, `G_unspecified` and `nu_unspecified` on `table:snp-718`. They do not satisfy static elasticity requirements. The explicitly dynamic measurements remain separate under `E_dynamic`.
- **Density** uses each alloy’s own expansion fit. For 718 the low branch includes 294 K. The high branch starts immediately above it. The gallery breaks the line there. The density fit extends to 1588 K in the original source. [The handbook’s 718 summary](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=77) lists melting at 1533 K. [Special Metals, p. 1](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-718.pdf#page=1) gives a 1260–1336 °C melting range. For solid density we stop at 1500 K, the last tabulated point below this range. We do not infer a numerical strain reference temperature from the handbook’s room temperature label. Neither a mean nor an instantaneous expansion coefficient is inferred from these density models.
- **Resistivity** uses µΩ·m for 718. Temperature stops at the last printed point below 1533 K. For GRCop-84 the equations use µΩ·cm and the table uses µΩ·m. Divide the equation by 100 for comparison. At 150 K the low branch applies. Its limit of 1.2296875 µΩ·cm differs from the upper branch's 1.2138. The lines, derivatives and coverage preserve that jump.
- **GRCop-84** has separate entries for printed conductivity, modelled heat capacity and the expansion of individual cycled specimens. No GRCop-84 model transfers to GRCop-42. No handbook strength values enter these profiles.

## Reproduce the checks

Run `python tools/handbook_tables.py` with the candidate package installed. The [published column checks](../../tests/fixtures/verification/handbook-tables.json) record temperature coordinates, units, precision and a SHA-256 digest for each of 11 columns. For each column the digest covers `kelvin,value` rows at the printed decimal places, sorted by temperature and terminated by LF. The edition and the [305 selected cells](../../tools/handbook_tables.py) are separate checks. The extraction used the NASA text of the tables.

[The archived profile check](../../tools/profile_gate.py) uses a separate transcription, 42-digit decimal arithmetic and SI units. It checks every integer kelvin in the eight historical 0.8.0 domains and the floating-point neighbors of the density branch. Eight [spot checks](../../tests/fixtures/verification/profile_controls.csv) retain the printed resolution. These checks verify the software and fit transcription. They do not establish physical uncertainty or qualification for a particular part.

For a second comparison, get the [original PDF](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf) from NASA and install the `pdf` extra. From the repository root, run the following commands with the path to your local copy.

```sh
python tools/profile_gate.py
python tools/handbook_tables.py /path/to/SNP-HDBK-0008_SNP-Material-Handbook.pdf
```

The [table check](../../tools/handbook_tables.py) verifies the PDF SHA-256, extracts the 220 historical cells and compares the 305 current cells with the saved checksums. The two inventories overlap. A different edition requires review. The reviewed file has SHA-256 `acab337e7dcf88cc01ab15a70abab0978a0d2c94c827ffcd709bcfb54c305021`. OpenSolids distributes its own fit implementations. See the [source notices](../../NOTICE.md#nasa-material-handbook) and [NASA terms](https://sti.nasa.gov/disclaimers/).
