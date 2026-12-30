[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# GRCop-84 AM

LPBF conductivity, calculated heat capacity and mean expansion from cycled samples. Density and additional thermal ranges use handbook estimates.

**Related profiles**  [GRCop-42 AM](grcop-42-am.md)

```python
import opensolids as osl

metal = osl.get("GRCop-84 AM")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 299.95 W/(m·K) | source point | 01 · GRCop-84 · LPBF |
| Specific heat (`cp`) | 383 J/(kg·K) | **Proxy** · source point | 02 · GRCop-84 · calculated |
| Density (`rho`) | 8616.4 kg/m³ | **Proxy** · handbook fit | 06 · GRCop-84 · unspecified |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![GRCop-84 AM property inputs by temperature, with source numbers](plots/grcop-84-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 298.15–973.15 K, ambient 293.15–303.15 K | GRCop-84 · LPBF | [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) · LPBF series 1–2, general HIP procedure |
| 02 | `cp` | 298.15–973.15 K, ambient 293.15–303.15 K | GRCop-84 · calculated | **Proxy** · [chen-84](https://doi.org/10.1016/j.mtcomm.2023.106665) · Alloy composition mixture rule |
| 03 | `alpha_mean` | 373.15–1123.15 K from 293.15 K | GRCop-84 · LPBF | [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) · Thermally cycled LPBF, labels 1, 2 |
| 04 | `k` | 80–1173 K | GRCop-84 · unspecified | **Proxy** · [snp-84](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=230) · Handbook fit at 100% theoretical density, product and treatment unresolved |
| 05 | `cp` | 293–1173 K | GRCop-84 · unspecified | **Proxy** · [snp-84](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=236) · Handbook fit at 100% theoretical density, product and treatment unresolved |
| 06 | `rho` | 70–1273 K | GRCop-84 · unspecified | **Proxy** · [snp-84](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=228) · Handbook fit at 100% theoretical density, product and treatment unresolved |

### How to read the sources

- **01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Equal-weight mean across 2 numbered Bhandari conductivity series at each shared temperature. Individual treatments and statistical independence are unconfirmed.
- **02**  Calculated · Chen et al. (2023), p. 6, §3.3, Eq. 6 and Table 3. Mass-fraction mixture of elemental heat capacities. Independent of build and HIP condition. The authors report contamination concerns with the experimental heat capacity. Calculated alloy heat capacity with no print-specific correction.
- **03**  Derived · push rod dilatometry · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Appendix A. Mean across selected specimens after cycle 1 was excluded. Secant from 20 °C, prior treatment unknown. Local slopes stay held.
- **04**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 230. No porosity or build correction. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(ln(T)). GRCop-84 at theoretical density. Actual porosity, thermal history and orientation unresolved. The fit returns `W/(m*K)` using coefficients `[6893, -3466, 599.5, -34.18]`.
- **05**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 236. No porosity or build correction. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). GRCop-84 at theoretical density. Actual porosity, thermal history and orientation unresolved. The fit returns `J/(g*K)` using coefficients `[0.2539, 0.6563, -0.8903, 0.4292]`.
- **06**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF pp. 228, 232. No porosity or build correction. Calculated from the expansion fit. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. c[0] divided by (1 + (c[1] + c[2] T^c[3])/100)³, indexed from zero. GRCop-84 at theoretical density. Actual porosity, thermal history and orientation unresolved. The fit returns `kg/m^3` using coefficients `[8620, -0.3287, 0.0002265, 1.285]`.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `grcop-84-1-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |
| `grcop-84-2-lpbf-bhandari` | LPBF | HIP per general family procedure, individual treatment unconfirmed | k |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF | `expansion` | 64 | 32 |
| [gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF | `tensile` | 10 | 0 |

```python
import opensolids as osl
print(osl.describe("grcop-84-1-lpbf-bhandari")["properties"].keys())
groups = osl.observations.bundled().discover(material="GRCop-84")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `30345b8849a42f12`
