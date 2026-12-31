[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# Inconel 718

<img align="right" width="27%" src="../../docs/assets/materials/turned-nickel.jpg" alt="">

**[Conventional](README.md#conventional)** · 7 properties · 7 sources

General Alloy 718. NIST fits, NASA handbook estimates and literature inputs to a process model.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [Inconel 718 AM](inconel-718-am.md) · [Inconel 718 as-deposited](inconel-718-as-deposited.md)

## Use in Python

Thermal conductivity at 298.15 K · **10.9958 W/(m·K)** · handbook fit · [S03 · IN718 · unspecified](#s03)

```python
import opensolids as osl

metal = osl.get("Inconel 718")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>handbook fit · [S03 · IN718 · unspecified](#s03) | 10.9958 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>handbook fit · [S04 · IN718 · unspecified](#s04) | 420.447 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>handbook fit · [S05 · IN718 · unspecified](#s05) | 8219.13 kg/m³ |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>handbook fit · [S06 · IN718 · unspecified](#s06) | 202.321 GPa |
| **[Poisson’s ratio](properties.md#poissons-ratio)** `nu`<br>handbook fit · [S07 · IN718 · unspecified](#s07) | 0.292844 |
| **[Thermal strain](properties.md#thermal-strain)** `eps_th`<br>equation · [S02 · IN718 · unspecified](#s02) | 62.4175 µm/m |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 718 property inputs by temperature, with source numbers](plots/inconel-718.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="snp-718")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>6–275 K | IN718 · unspecified · [nist-cryo-src:inconel-718](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm)<br>Inconel 718 (NIST) |
| <a name="s02"></a>**S02** · `eps_th`<br>4–300 K from 293 K | IN718 · unspecified · [nist-cryo-src:inconel-718](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm)<br>Inconel 718 (NIST) |
| <a name="s03"></a>**S03** · `k`<br>115–1367 K | IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=81)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s04"></a>**S04** · `cp`<br>5–1100 K | IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=87)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s05"></a>**S05** · `rho`<br>5–1500 K | IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=79)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s06"></a>**S06** · `E`<br>100–1367 K | IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=91)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s07"></a>**S07** · `nu`<br>100–1367 K | IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=95)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s08"></a>**S08** · `k`<br>293.15–1200.15 K | IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s09"></a>**S09** · `cp`<br>293.15–1173.15 K | IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s10"></a>**S10** · `rho`<br>293.15–1173.15 K | IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s11"></a>**S11** · `E`<br>294.15–1033.15 K, ambient 293.15–303.15 K | IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s12"></a>**S12** · `nu`<br>294.15–1033.15 K, ambient 293.15–303.15 K | IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s13"></a>**S13** · `alpha_model`<br>366.15–1033.15 K | IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |

### How to read the sources

- **S01, S02**  Published fit · k table 1 column 1, eps_th table 2 column 1. Inconel 718 (UNS N107718). The TRC heading reads N107718. The N07718 alias follows Special Metals, INCONEL alloy 718, p. 1.
- **S03**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 81. No porosity or build correction. Only the upper branch is used. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x) with the first three coefficients, plus the fourth divided by x². The fit returns `W/(m*K)` using coefficients `[6.29, 16.05, 0.1944, -0.008603]`.
- **S04**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 87. No porosity or build correction. The 1150 K boundary disagrees with the table. Stop at the last matching point. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x) with the first four coefficients divided by (c[4] + c[5] x + x²), indexed from zero. The fit returns `J/(g*K)` using coefficients `[3.356e-05, -0.003836, 0.223, 0.3441, 0.009237, -0.1071]`.
- **S05**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF pp. 79, 83. No porosity or build correction. Calculated from the expansion fit. The branches differ slightly at 294 K. Stop at the last tabulated point below the melting onset on PDF page 77. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. The first coefficient divided by (1 + P(x)/100)³. Use the next four coefficients for T ≤ 294 K and the last four above. The fit returns `kg/m^3` using coefficients `[8220, -0.2477, 0.03602, 3.907, -4.015, -0.2537, 0.5934, 0.9545, -0.1713]`.
- **S06**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 91. No porosity or build correction. Young’s modulus compiled from multiple references. Test modes are not resolved. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). The fit returns `GPa` using coefficients `[223.8, -95.22, 98.49, -69.59]`.
- **S07**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 95. No porosity or build correction. Compiled Poisson ratio. Test modes are not resolved. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). The fit returns `1` using coefficients `[0.2236, 0.5184, -1.286, 1.197, -0.3448]`.
- **S08, S09, S11, S13**  Model · Failla et al. (2024), Appendices A and B, Tables A1–A2. Literature inputs to a process simulation. The model assumes constant density and Poisson ratio. Thermal expansion convention unspecified. Selected populated columns only.
- **S10, S12**  Constant model · Failla et al. (2024), Appendices A and B, Tables A1–A2. Literature inputs to a process simulation. The model assumes constant density and Poisson ratio. Thermal expansion convention unspecified. Selected populated columns only.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [in718-waam-horizontal](../material_sources.md#record-in718-waam-horizontal)<br>sigma_uts, sigma_y | **DED** · wire arc deposited wall, no post-treatment reported · horizontal |
| [in718-waam-vertical](../material_sources.md#record-in718-waam-vertical)<br>sigma_uts, sigma_y | **DED** · wire arc deposited wall, no post-treatment reported · vertical |
| [in718-lpbf-ab-pht1](../material_sources.md#record-in718-lpbf-ab-pht1)<br>sigma_uts, sigma_y | **LPBF** · LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical |
| [in718-lpbf-ab-pht2](../material_sources.md#record-in718-lpbf-ab-pht2)<br>sigma_uts, sigma_y | **LPBF** · LPBF as-built surface, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical |
| [in718-lpbf-ab-pht3](../material_sources.md#record-in718-lpbf-ab-pht3)<br>sigma_uts, sigma_y | **LPBF** · LPBF as-built surface, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical |
| [in718-lpbf-bhandari](../material_sources.md#record-in718-lpbf-bhandari)<br>k | **LPBF** · stress relief 1066 °C 90 min, HIP, solution 1066 °C 1 h, quench, age 760 °C 10 h, cool to 649 °C to total 20 h |
| [in718-lpbf-hybrid-pht1](../material_sources.md#record-in718-lpbf-hybrid-pht1)<br>sigma_uts, sigma_y | **LPBF** · in-envelope micro-milled every 10 layers, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical |
| [in718-lpbf-hybrid-pht2](../material_sources.md#record-in718-lpbf-hybrid-pht2)<br>sigma_uts, sigma_y | **LPBF** · in-envelope micro-milled every 10 layers, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical |
| [in718-lpbf-hybrid-pht3](../material_sources.md#record-in718-lpbf-hybrid-pht3)<br>sigma_uts, sigma_y | **LPBF** · in-envelope micro-milled every 10 layers, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical |
| [in718-lpbf-pm-pht1](../material_sources.md#record-in718-lpbf-pm-pht1)<br>sigma_uts, sigma_y | **LPBF** · post-machined outside process envelope, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical |
| [in718-lpbf-pm-pht2](../material_sources.md#record-in718-lpbf-pm-pht2)<br>sigma_uts, sigma_y | **LPBF** · post-machined outside process envelope, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical |
| [in718-lpbf-pm-pht3](../material_sources.md#record-in718-lpbf-pm-pht3)<br>sigma_uts, sigma_y | **LPBF** · post-machined outside process envelope, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical |
| [in718-lpbf-as-deposited](../material_sources.md#record-in718-lpbf-as-deposited)<br>cp, diffusivity, k, rho | **LPBF** · as-deposited |
| [in718-nist](../material_sources.md#record-in718-nist)<br>eps_th, k | **unspecified** · Unspecified |

| Specimen source, route and pack | Results |
| --- | ---: |
| [dur-palleda](https://mdpi-res.com/d_attachment/metals/metals-12-00446/article_deploy/metals-12-00446.pdf) · EB-PBF · `creep` | 15 (1 held) |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) · LPBF · `bam-pilot` | 132 (0 held) |
| [nl-kafka-log](https://data.nist.gov/od/ds/ark:/88434/mds2-3044/fatigue_data/RBF_Results_30um.xlsx) · LPBF · `bending` | 54 (1 held) |
| [dur-borges](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf) · LPBF · `creep` | 21 (6 held) |
| [ni-718-surface](https://mdpi-res.com/d_attachment/jmmp/jmmp-08-00297/article_deploy/jmmp-08-00297-v3.pdf?version=1735096982) · LPBF · `experimental` | 12 (0 held) |
| [ns-718-sonntag](https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/adem.202302122) · LPBF · `tensile` | 20 (0 held) |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) · wrought · `bam-pilot` | 88 (0 held) |

```python
import opensolids as osl

record = "in718-waam-horizontal"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="IN718"
)
print(len(groups))
```

[← CuCrZr](cucrzr.md) · [All materials](README.md) · [Inconel 625 →](inconel-625.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.7.0 · `16b92de577e6088a`
