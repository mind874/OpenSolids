[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# GRCop-42 AM

LPBF copper-chromium-niobium. Separate cryogenic and hot conductivity studies leave a gap between them.

**Related profiles**  [GRCop-84 AM](grcop-84-am.md)

```python
import opensolids as osl

metal = osl.get("GRCop-42 AM")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 326.86 W/(m·K) | source point | 01 · GRCop-42 · LPBF |
| Specific heat (`cp`) | 384 J/(kg·K) | **Proxy** · source point | 02 · GRCop-42 · calculated |
| Density (`rho`) | 8790 kg/m³ | nominal room value | 04 · GRCop-42 · LPBF |
| Young’s modulus (`E`) | 112.4 GPa | source point | 06 · GRCop-42 · LPBF |
| Poisson’s ratio (`nu`) | 0.328  | source point | 07 · GRCop-42 · LPBF |
| Yield strength (`sigma_y`) | 283.5 MPa | source point | 08 · GRCop-42 · LPBF |
| Ultimate tensile strength (`sigma_uts`) | 435.5 MPa | source point | 09 · GRCop-42 · LPBF |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![GRCop-42 AM property inputs by temperature, with source numbers](plots/grcop-42-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 298.15–973.15 K, ambient 293.15–303.15 K | GRCop-42 · LPBF | [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) · LPBF series 1–7, general HIP procedure |
| 02 | `cp` | 298.15–973.15 K, ambient 293.15–303.15 K | GRCop-42 · calculated | **Proxy** · [chen-42](https://doi.org/10.1016/j.mtcomm.2023.106665) · Alloy composition mixture rule |
| 03 | `alpha_mean` | 373.15–1123.15 K from 293.15 K | GRCop-42 · LPBF | [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) · Thermally cycled LPBF, labels 1, 4, 5, 7 |
| 04 | `rho` | ambient 293.15–303.15 K | GRCop-42 · LPBF | [velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf#page=2) · Sapphire system, 50 µm layers |
| 05 | `k` | 40–200 K | GRCop-42 · LPBF | [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) · 700 °C, 30 min in air, furnace cooled, vertical |
| 06 | `E` | 123.15–298.15 K, ambient 293.15–303.15 K | GRCop-42 · LPBF | [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) · 700 °C, 30 min in air, furnace cooled, vertical |
| 07 | `nu` | 123.15–298.15 K, ambient 293.15–303.15 K | GRCop-42 · LPBF | [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) · 700 °C, 30 min in air, furnace cooled, vertical |
| 08 | `sigma_y` | 173.15 K, 223.15 K, 298.15 K | GRCop-42 · LPBF | [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) · 700 °C, 30 min in air, furnace cooled, vertical |
| 09 | `sigma_uts` | 173.15 K, 223.15 K, 298.15 K | GRCop-42 · LPBF | [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) · 700 °C, 30 min in air, furnace cooled, vertical |

### How to read the sources

- **01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Equal-weight mean across 7 numbered Bhandari conductivity series at each shared temperature. Individual treatments and statistical independence are unconfirmed.
- **02**  Calculated · Chen et al. (2023), p. 6, §3.3, Eq. 6 and Table 3. Mass-fraction mixture of elemental heat capacities. Independent of build and HIP condition. The authors report contamination concerns with the experimental heat capacity. Calculated alloy heat capacity with no print-specific correction.
- **03**  Derived · push rod dilatometry · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Appendix A. Mean across selected specimens after cycle 1 was excluded. Secant from 20 °C, prior treatment unknown. Local slopes stay held.
- **04**  Typical · Velo3D GRCop-42 Copper, p. 2, density. Nominal printed density. The supplier leaves the density method, temperature and HIP state unspecified.
- **05, 06, 07, 09**  Measured · Tables 4, 5 and 7, sections 2 and 3. Experimental Evaluation of Thermo-Mechanical Properties of GRCop-42, Produced by PBF-LB, at Low Temperatures
- **08**  Measured · reported yield, offset unspecified · Tables 4, 5 and 7, sections 2 and 3. Experimental Evaluation of Thermo-Mechanical Properties of GRCop-42, Produced by PBF-LB, at Low Temperatures

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `grcop-42-lpbf-ab-elastic` | LPBF | as-built · vertical | E, nu |
| `grcop-42-lpbf-ab-tensile` | LPBF | as-built · vertical | sigma_uts, sigma_y |
| `grcop-42-lpbf-ab-k` | LPBF | as-built · vertical | k |
| `grcop-42-lpbf-ht-elastic` | LPBF | 700 °C, 30 min in air, furnace cooled · vertical | E, nu |
| `grcop-42-lpbf-ht-tensile` | LPBF | 700 °C, 30 min in air, furnace cooled · vertical | sigma_uts, sigma_y |
| `grcop-42-lpbf-ht-k` | LPBF | 700 °C, 30 min in air, furnace cooled · vertical | k |
| `grcop-42-1-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |
| `grcop-42-2-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |
| `grcop-42-3-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |
| `grcop-42-4-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |
| `grcop-42-5-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |
| `grcop-42-6-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |
| `grcop-42-7-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LP-DED | `tensile` | 10 | 0 |
| [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF | `expansion` | 128 | 64 |
| [gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF | `tensile` | 40 | 0 |

```python
import opensolids as osl
print(osl.describe("grcop-42-lpbf-ab-elastic")["properties"].keys())
groups = osl.observations.bundled().discover(material="GRCop-42")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `23ced4d1a8557dcc`
