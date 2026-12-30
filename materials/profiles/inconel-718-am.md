[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# Inconel 718 AM

As-deposited thermal data, a heat-treated conductivity series and vertical bar stiffness. Handbook fits and model inputs fill gaps. The thermal source changes with temperature.

**Related profiles**  [Inconel 718 as-deposited](inconel-718-as-deposited.md) · [Inconel 718](inconel-718.md)

```python
import opensolids as osl

metal = osl.get("Inconel 718 AM")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 10.3 W/(m·K) | source point | 05 · IN718 · LPBF |
| Specific heat (`cp`) | 420.45 J/(kg·K) | **Proxy** · handbook fit | 13 · IN718 · unspecified |
| Density (`rho`) | 8237 kg/m³ | nearby room value | 06 · IN718 · LPBF |
| Young’s modulus (`E`) | 202.32 GPa | **Proxy** · handbook fit | 15 · IN718 · unspecified |
| Dynamic modulus (`E_dynamic`) | 193.93 GPa | linear estimate | 07 · IN718 · LPBF |
| Poisson’s ratio (`nu`) | 0.29284  | **Proxy** · handbook fit | 16 · IN718 · unspecified |
| Thermal strain (`eps_th`) | 62.417 µm/m | **Proxy** · equation | 11 · IN718 · unspecified |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 718 AM property inputs by temperature, with source numbers](plots/inconel-718-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |
| 02 | `cp` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |
| 03 | `rho` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |
| 04 | `diffusivity` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |
| 05 | `k` | 298.15–1273.15 K, ambient 293.15–303.15 K | IN718 · LPBF | [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) · stress relief 1066 °C 90 min, HIP, solution 1066 °C 1 h, quench, age 760 °C 10 h, cool to 649 °C to total 20 h |
| 06 | `rho` | 297.15 K, ambient 293.15–303.15 K | IN718 · LPBF | [bam-718-geometry](https://zenodo.org/records/14617176) · Vertical tower bars, solution treated and aged |
| 07 | `E_dynamic` | 297.15–1073.15 K, ambient 293.15–303.15 K | IN718 · LPBF | [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) · Vertical LPBF tower, 1065 °C and 965 °C treatments, aged at 720 and 620 °C |
| 08 | `sigma_y` | 923.15 K | IN718 · LPBF | [curated-public-src:ni-718-surface](https://doi.org/10.3390/jmmp8060297) · LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool, vertical |
| 09 | `sigma_uts` | 923.15 K | IN718 · LPBF | [curated-public-src:ni-718-surface](https://doi.org/10.3390/jmmp8060297) · LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool, vertical |
| 10 | `k` | 6–275 K | IN718 · unspecified | **Proxy** · [nist-cryo-src:inconel-718](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm) · Inconel 718 (NIST) |
| 11 | `eps_th` | 4–300 K from 293 K | IN718 · unspecified | **Proxy** · [nist-cryo-src:inconel-718](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm) · Inconel 718 (NIST) |
| 12 | `k` | 115–1367 K | IN718 · unspecified | **Proxy** · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=81) · Handbook fit at 100% theoretical density, product and treatment unresolved |
| 13 | `cp` | 5–1100 K | IN718 · unspecified | **Proxy** · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=87) · Handbook fit at 100% theoretical density, product and treatment unresolved |
| 14 | `rho` | 5–1500 K | IN718 · unspecified | **Proxy** · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=79) · Handbook fit at 100% theoretical density, product and treatment unresolved |
| 15 | `E` | 100–1367 K | IN718 · unspecified | **Proxy** · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=91) · Handbook fit at 100% theoretical density, product and treatment unresolved |
| 16 | `nu` | 100–1367 K | IN718 · unspecified | **Proxy** · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=95) · Handbook fit at 100% theoretical density, product and treatment unresolved |
| 17 | `cp` | 293.15–1173.15 K | IN718 · simulation | **Proxy** · [failla-718](https://doi.org/10.3390/met14111210) · IN718 model for residual stress during LPBF |
| 18 | `rho` | 293.15–1173.15 K | IN718 · simulation | **Proxy** · [failla-718](https://doi.org/10.3390/met14111210) · IN718 model for residual stress during LPBF |
| 19 | `E` | 294.15–1033.15 K, ambient 293.15–303.15 K | IN718 · simulation | **Proxy** · [failla-718](https://doi.org/10.3390/met14111210) · IN718 model for residual stress during LPBF |
| 20 | `nu` | 294.15–1033.15 K, ambient 293.15–303.15 K | IN718 · simulation | **Proxy** · [failla-718](https://doi.org/10.3390/met14111210) · IN718 model for residual stress during LPBF |
| 21 | `alpha_model` | 366.15–1033.15 K | IN718 · simulation | **Proxy** · [failla-718](https://doi.org/10.3390/met14111210) · IN718 model for residual stress during LPBF |

### How to read the sources

- **01**  Derived · reported product of diffusivity, mass-specific heat and density · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.
- **02, 03, 04**  Measured · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.
- **05**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Calculated conductivity for the heat-treated series. The general treatment omits HIP details. This source is separate from the as-deposited study.
- **06**  Study mean · Rehmer et al., IN718_final.xlsx v1.1, IN_A_V_1 and IN_A_V_2, A4 and F4. Mean initial geometric density of two bars at 24 °C, 8.241 and 8.233 g/cm³. Elevated values in this workbook use expansion corrections and are omitted.
- **07**  Measured · dynamic flexural · BAM reference data: Temperature-dependent Young's and shear modulus data for additively and conventionally manufactured variants of Ni-based alloy Inconel IN718. Mean dynamic flexural modulus of two BAM bars. Do not use as a static tensile modulus.
- **08**  Measured · reported yield, offset unspecified · Tables 3 and 7, surface conditions and 650 °C tensile tests. Elevated-Temperature Tensile Behavior and Properties of Inconel 718 Fabricated by In-Envelope Additive–Subtractive Hybrid Manufacturing and Post-Process Precipitation Hardening
- **09**  Measured · Tables 3 and 7, surface conditions and 650 °C tensile tests. Elevated-Temperature Tensile Behavior and Properties of Inconel 718 Fabricated by In-Envelope Additive–Subtractive Hybrid Manufacturing and Post-Process Precipitation Hardening
- **10, 11**  Published fit · k table 1 column 1, eps_th table 2 column 1. Inconel 718 (UNS N107718). The TRC heading reads N107718. The N07718 alias follows Special Metals, INCONEL alloy 718, p. 1. Handbook fit, unspecified route or simulation input. No matching printed test.
- **12**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 81. No porosity or build correction. Only the upper branch is used. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x) with the first three coefficients, plus the fourth divided by x². Handbook fit, unspecified route or simulation input. No matching printed test. The fit returns `W/(m*K)` using coefficients `[6.29, 16.05, 0.1944, -0.008603]`.
- **13**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 87. No porosity or build correction. The 1150 K boundary disagrees with the table. Stop at the last matching point. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x) with the first four coefficients divided by (c[4] + c[5] x + x²), indexed from zero. Handbook fit, unspecified route or simulation input. No matching printed test. The fit returns `J/(g*K)` using coefficients `[3.356e-05, -0.003836, 0.223, 0.3441, 0.009237, -0.1071]`.
- **14**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF pp. 79, 83. No porosity or build correction. Calculated from the expansion fit. The branches differ slightly at 294 K. Stop at the last tabulated point below the melting onset on PDF page 77. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. The first coefficient divided by (1 + P(x)/100)³. Use the next four coefficients for T ≤ 294 K and the last four above. Handbook fit, unspecified route or simulation input. No matching printed test. The fit returns `kg/m^3` using coefficients `[8220, -0.2477, 0.03602, 3.907, -4.015, -0.2537, 0.5934, 0.9545, -0.1713]`.
- **15**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 91. No porosity or build correction. Young’s modulus compiled from multiple references. Test modes are not resolved. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). Handbook fit, unspecified route or simulation input. No matching printed test. The fit returns `GPa` using coefficients `[223.8, -95.22, 98.49, -69.59]`.
- **16**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 95. No porosity or build correction. Compiled Poisson ratio. Test modes are not resolved. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). Handbook fit, unspecified route or simulation input. No matching printed test. The fit returns `1` using coefficients `[0.2236, 0.5184, -1.286, 1.197, -0.3448]`.
- **17, 19, 21**  Model · Failla et al. (2024), Appendices A and B, Tables A1–A2. Literature inputs to a process simulation. The model assumes constant density and Poisson ratio. Thermal expansion convention unspecified. Selected populated columns only. Handbook fit, unspecified route or simulation input. No matching printed test.
- **18, 20**  Constant model · Failla et al. (2024), Appendices A and B, Tables A1–A2. Literature inputs to a process simulation. The model assumes constant density and Poisson ratio. Thermal expansion convention unspecified. Selected populated columns only. Handbook fit, unspecified route or simulation input. No matching printed test.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `in718-waam-horizontal` | DED | wire arc deposited wall, no post-treatment reported · horizontal | sigma_uts, sigma_y |
| `in718-waam-vertical` | DED | wire arc deposited wall, no post-treatment reported · vertical | sigma_uts, sigma_y |
| `in718-lpbf-ab-pht1` | LPBF | LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-ab-pht2` | LPBF | LPBF as-built surface, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-ab-pht3` | LPBF | LPBF as-built surface, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-bhandari` | LPBF | stress relief 1066 °C 90 min, HIP, solution 1066 °C 1 h, quench, age 760 °C 10 h, cool to 649 °C to total 20 h | k |
| `in718-lpbf-hybrid-pht1` | LPBF | in-envelope micro-milled every 10 layers, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-hybrid-pht2` | LPBF | in-envelope micro-milled every 10 layers, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-hybrid-pht3` | LPBF | in-envelope micro-milled every 10 layers, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-pm-pht1` | LPBF | post-machined outside process envelope, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-pm-pht2` | LPBF | post-machined outside process envelope, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-pm-pht3` | LPBF | post-machined outside process envelope, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-as-deposited` | LPBF | as-deposited | cp, diffusivity, k, rho |
| `in718-nist` | unspecified | Unspecified | eps_th, k |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [dur-palleda](https://mdpi-res.com/d_attachment/metals/metals-12-00446/article_deploy/metals-12-00446.pdf) | EB-PBF | `creep` | 15 | 1 |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) | LPBF | `bam-pilot` | 132 | 0 |
| [nl-kafka-log](https://data.nist.gov/od/ds/ark:/88434/mds2-3044/fatigue_data/RBF_Results_30um.xlsx) | LPBF | `bending` | 54 | 1 |
| [dur-borges](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf) | LPBF | `creep` | 21 | 6 |
| [ni-718-surface](https://mdpi-res.com/d_attachment/jmmp/jmmp-08-00297/article_deploy/jmmp-08-00297-v3.pdf?version=1735096982) | LPBF | `experimental` | 12 | 0 |
| [ns-718-sonntag](https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/adem.202302122) | LPBF | `tensile` | 20 | 0 |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) | wrought | `bam-pilot` | 88 | 0 |

```python
import opensolids as osl
print(osl.describe("in718-waam-horizontal")["properties"].keys())
groups = osl.observations.bundled().discover(material="IN718")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `94e55b85b4ba922a`
