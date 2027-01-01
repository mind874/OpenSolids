[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# Inconel 718 AM

<img align="right" width="27%" src="../../docs/assets/materials/nickel-lattice.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 12 properties · 16 sources

Cold conductivity, specific heat and free strain from aged LPBF 718. Separate builds supply hot thermal data, stiffness and LP-DED strengths. Conventional tests and fits fill selected gaps.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [Inconel 718 as-deposited](inconel-718-as-deposited.md) · [Inconel 718 LPBF aged](inconel-718-lpbf-aged.md) · [Inconel 718](inconel-718.md)

**Example**  [See cold conductivity, heat capacity and strain](../../examples/plots.md#printed-inconel-718)

## Use in Python

Thermal conductivity at 298.15 K · **10.3 W/(m·K)** · source point · [S08 · IN718 · LPBF](#s08)

```python
import opensolids as osl

metal = osl.get("Inconel 718 AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S08 · IN718 · LPBF](#s08) | 10.3 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · handbook fit · [S21 · IN718 · unspecified](#s21) | 420.447 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>nearby room value · [S09 · IN718 · LPBF](#s09) | 8237 kg/m³ |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>**Proxy** · handbook fit · [S23 · IN718 · unspecified](#s23) | 202.321 GPa |
| **[Dynamic modulus](properties.md#dynamic-modulus)** `E_dynamic`<br>linear estimate · [S10 · IN718 · LPBF](#s10) | 193.928 GPa |
| **[Poisson’s ratio](properties.md#poissons-ratio)** `nu`<br>**Proxy** · handbook fit · [S24 · IN718 · unspecified](#s24) | 0.292844 |
| **[Thermal strain](properties.md#thermal-strain)** `eps_th`<br>digitized strain · 290 K reference · [S07 · IN718 · LPBF](#s07) | ≈ 97.8 µm/m |
| **[Yield strength](properties.md#yield-strength)** `sigma_y`<br>digitized strength · [S13 · IN718 · LP-DED](#s13) | 1080 MPa |
| **[Ultimate tensile strength](properties.md#ultimate-tensile-strength)** `sigma_uts`<br>digitized strength · [S14 · IN718 · LP-DED](#s14) | 1280 MPa |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 718 AM property inputs by temperature, with source numbers](plots/inconel-718-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |
| <a name="s02"></a>**S02** · `cp`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |
| <a name="s03"></a>**S03** · `rho`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |
| <a name="s04"></a>**S04** · `diffusivity`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |
| <a name="s05"></a>**S05** · `k`<br>3.38–181 K | IN718 · LPBF · [lt-weiss](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=7)<br>SLM, 980 °C for 1 h, 720 °C for 8 h, cooled at 55 °C/h to 620 °C for 8 h, x direction |
| <a name="s06"></a>**S06** · `cp`<br>3.55–270 K | IN718 · LPBF · [lt-weiss](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=7)<br>SLM, 980 °C for 1 h, 720 °C for 8 h, cooled at 55 °C/h to 620 °C for 8 h, calorimetry cube |
| <a name="s07"></a>**S07** · `eps_th`<br>4–300 K from 290 K | IN718 · LPBF · [lt-weiss](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=7)<br>SLM, 980 °C for 1 h, 720 °C for 8 h, cooled at 55 °C/h to 620 °C for 8 h, x direction by legend order |
| <a name="s08"></a>**S08** · `k`<br>298.15–1273.15 K, ambient 293.15–303.15 K | IN718 · LPBF · [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160)<br>stress relief 1066 °C 90 min, HIP, solution 1066 °C 1 h, quench, age 760 °C 10 h, cool to 649 °C to total 20 h |
| <a name="s09"></a>**S09** · `rho`<br>297.15 K, ambient 293.15–303.15 K | IN718 · LPBF · [bam-718-geometry](https://zenodo.org/records/14617176)<br>Vertical tower bars, solution treated and aged |
| <a name="s10"></a>**S10** · `E_dynamic`<br>297.15–1073.15 K, ambient 293.15–303.15 K | IN718 · LPBF · [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1)<br>Vertical LPBF tower, 1065 °C and 965 °C treatments, aged at 720 and 620 °C |
| <a name="s11"></a>**S11** · `sigma_y`<br>923.15 K | IN718 · LPBF · [curated-public-src:ni-718-surface](https://doi.org/10.3390/jmmp8060297)<br>LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool, vertical |
| <a name="s12"></a>**S12** · `sigma_uts`<br>923.15 K | IN718 · LPBF · [curated-public-src:ni-718-surface](https://doi.org/10.3390/jmmp8060297)<br>LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool, vertical |
| <a name="s13"></a>**S13** · `sigma_y`<br>78.15 K, 298.15 K | IN718 · LP-DED · [lt-ahmad](https://ars.els-cdn.com/content/image/1-s2.0-S0921509322009157-gr5_lrg.jpg)<br>Heat-treated laser powder directed energy deposition, orientation unresolved |
| <a name="s14"></a>**S14** · `sigma_uts`<br>78.15 K, 298.15 K | IN718 · LP-DED · [lt-ahmad](https://ars.els-cdn.com/content/image/1-s2.0-S0921509322009157-gr5_lrg.jpg)<br>Heat-treated laser powder directed energy deposition, orientation unresolved |
| <a name="s15"></a>**S15** · `k`<br>6–275 K | **Proxy** · IN718 · unspecified · [nist-cryo-src:inconel-718](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm)<br>Inconel 718 (NIST) |
| <a name="s16"></a>**S16** · `eps_th`<br>4–300 K from 293 K | **Proxy** · IN718 · unspecified · [nist-cryo-src:inconel-718](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm)<br>Inconel 718 (NIST) |
| <a name="s17"></a>**S17** · `k`<br>7–280 K | **Proxy** · IN718 · conventional · [lt-hust](https://nvlpubs.nist.gov/nistpubs/jres/75A/jresv75An4p269_A1b.pdf#page=5)<br>Age hardened, Rockwell C39 |
| <a name="s18"></a>**S18** · `E_dynamic`<br>4–295 K | **Proxy** · IN718 · wrought · [lt-weston](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir75-810.pdf#page=193)<br>As-received hot-rolled rod, 10 MHz pulse-echo |
| <a name="s19"></a>**S19** · `nu_dynamic`<br>4–295 K | **Proxy** · IN718 · wrought · [lt-weston](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir75-810.pdf#page=193)<br>As-received hot-rolled rod, 10 MHz pulse-echo |
| <a name="s20"></a>**S20** · `k`<br>115–1367 K | **Proxy** · IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=81)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s21"></a>**S21** · `cp`<br>5–1100 K | **Proxy** · IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=87)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s22"></a>**S22** · `rho`<br>5–1500 K | **Proxy** · IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=79)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s23"></a>**S23** · `E`<br>100–1367 K | **Proxy** · IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=91)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s24"></a>**S24** · `nu`<br>100–1367 K | **Proxy** · IN718 · unspecified · [snp-718](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=95)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s25"></a>**S25** · `cp`<br>293.15–1173.15 K | **Proxy** · IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s26"></a>**S26** · `rho`<br>293.15–1173.15 K | **Proxy** · IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s27"></a>**S27** · `E`<br>294.15–1033.15 K, ambient 293.15–303.15 K | **Proxy** · IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s28"></a>**S28** · `nu`<br>294.15–1033.15 K, ambient 293.15–303.15 K | **Proxy** · IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |
| <a name="s29"></a>**S29** · `alpha_model`<br>366.15–1033.15 K | **Proxy** · IN718 · simulation · [failla-718](https://doi.org/10.3390/met14111210)<br>IN718 model for residual stress during LPBF |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.
- **S02, S03, S04**  Measured · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.
- **S05**  Digitized · four probe thermal · Cryogenic thermo-physical properties of additive manufactured materials. Weiss et al., Fig. 7b. Four-probe measurement. Only isolated filled x markers. Temperature and conductivity are approximate. Use the nearest bracketing marker below 4 K. The z symbols, merged tail and bulk reference line are excluded.
- **S06**  Digitized · heat pulse · Cryogenic thermo-physical properties of additive manufactured materials. Weiss et al., Fig. 10a. Heat-pulse measurements. Both coordinates are approximate. Section 4.4 and the legend identify a single series. No direction is assigned.
- **S07**  Digitized, derived · dilatometry · Cryogenic thermo-physical properties of additive manufactured materials. Weiss et al., Fig. 9a. Digitized violet trace. Axial strain relative to 290 K. The z trace is partly obscured. No differentiation into an expansion coefficient.
- **S08**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Calculated conductivity for the heat-treated series. The general treatment omits HIP details. This source is separate from the as-deposited study.
- **S09**  Study mean · Rehmer et al., IN718_final.xlsx v1.1, IN_A_V_1 and IN_A_V_2, A4 and F4. Mean initial geometric density of two bars at 24 °C, 8.241 and 8.233 g/cm³. Elevated values in this workbook use expansion corrections and are omitted.
- **S10**  Measured · dynamic flexural · BAM reference data: Temperature-dependent Young's and shear modulus data for additively and conventionally manufactured variants of Ni-based alloy Inconel IN718. Mean dynamic flexural modulus of two BAM bars. Do not use as a static tensile modulus.
- **S11**  Measured · reported yield, offset unspecified · Tables 3 and 7, surface conditions and 650 °C tensile tests. Elevated-Temperature Tensile Behavior and Properties of Inconel 718 Fabricated by In-Envelope Additive–Subtractive Hybrid Manufacturing and Post-Process Precipitation Hardening
- **S12**  Measured · Tables 3 and 7, surface conditions and 650 °C tensile tests. Elevated-Temperature Tensile Behavior and Properties of Inconel 718 Fabricated by In-Envelope Additive–Subtractive Hybrid Manufacturing and Post-Process Precipitation Hardening
- **S13, S14**  Digitized · uniaxial tensile · Revealing deformation mechanisms in additively manufactured Alloy 718: Cryogenic to elevated temperatures. Ahmad et al., Fig. 5b. Chart readings at −195 °C and 25 °C. Allow ±15 MPa for reading the graph, separate from experimental scatter. No yield offset assigned.
- **S15, S16**  Published fit · k table 1 column 1, eps_th table 2 column 1. Inconel 718 (UNS N107718). The TRC heading reads N107718. The N07718 alias follows Special Metals, INCONEL alloy 718, p. 1. Conventional test, handbook fit or model. No matching printed test.
- **S17**  Published fit · steady state · Thermal Conductivity, Electrical Resistivity, and Thermopower of Aerospace Alloys from 4 to 300 K. Hust et al., Table 8. Smoothed conductivity tabulation for one specimen. Linear interpolation here is independent of the NIST cryogenic equation. Conventional test, handbook fit or model. No matching printed test.
- **S18**  Digitized fit · dynamic ultrasonic · Low-temperature Elastic Properties of a Nickel-Chromium-Iron-Molybdenum Alloy. Weston and Ledbetter, Fig. 3. Digitized fit on a common grid. Ultrasonic response only. Static tensile behavior is unresolved. Conventional test, handbook fit or model. No matching printed test.
- **S19**  Digitized fit · dynamic ultrasonic · Low-temperature Elastic Properties of a Nickel-Chromium-Iron-Molybdenum Alloy. Weston and Ledbetter, Fig. 5. Digitized fit on a common grid. Ultrasonic response only. Static tensile behavior is unresolved. Conventional test, handbook fit or model. No matching printed test.
- **S20**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 81. No porosity or build correction. Only the upper branch is used. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x) with the first three coefficients, plus the fourth divided by x². Conventional test, handbook fit or model. No matching printed test. The fit returns `W/(m*K)` using coefficients `[6.29, 16.05, 0.1944, -0.008603]`.
- **S21**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 87. No porosity or build correction. The 1150 K boundary disagrees with the table. Stop at the last matching point. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x) with the first four coefficients divided by (c[4] + c[5] x + x²), indexed from zero. Conventional test, handbook fit or model. No matching printed test. The fit returns `J/(g*K)` using coefficients `[3.356e-05, -0.003836, 0.223, 0.3441, 0.009237, -0.1071]`.
- **S22**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF pp. 79, 83. No porosity or build correction. Calculated from the expansion fit. The branches differ slightly at 294 K. Stop at the last tabulated point below the melting onset on PDF page 77. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. The first coefficient divided by (1 + P(x)/100)³. Use the next four coefficients for T ≤ 294 K and the last four above. Conventional test, handbook fit or model. No matching printed test. The fit returns `kg/m^3` using coefficients `[8220, -0.2477, 0.03602, 3.907, -4.015, -0.2537, 0.5934, 0.9545, -0.1713]`.
- **S23**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 91. No porosity or build correction. Young’s modulus compiled from multiple references. Test modes are not resolved. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). Conventional test, handbook fit or model. No matching printed test. The fit returns `GPa` using coefficients `[223.8, -95.22, 98.49, -69.59]`.
- **S24**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 95. No porosity or build correction. Compiled Poisson ratio. Test modes are not resolved. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). Conventional test, handbook fit or model. No matching printed test. The fit returns `1` using coefficients `[0.2236, 0.5184, -1.286, 1.197, -0.3448]`.
- **S25, S27, S29**  Model · Failla et al. (2024), Appendices A and B, Tables A1–A2. Literature inputs to a process simulation. The model assumes constant density and Poisson ratio. Thermal expansion convention unspecified. Selected populated columns only. Conventional test, handbook fit or model. No matching printed test.
- **S26, S28**  Constant model · Failla et al. (2024), Appendices A and B, Tables A1–A2. Literature inputs to a process simulation. The model assumes constant density and Poisson ratio. Thermal expansion convention unspecified. Selected populated columns only. Conventional test, handbook fit or model. No matching printed test.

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
| [lt-ahmad](https://ars.els-cdn.com/content/image/1-s2.0-S0921509322009157-gr5_lrg.jpg) · LP-DED · [`low-temperature`](../../docs/low_temperature.md) | 6 (0 held) |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) · LPBF · `bam-pilot` | 132 (0 held) |
| [nl-kafka-log](https://data.nist.gov/od/ds/ark:/88434/mds2-3044/fatigue_data/RBF_Results_30um.xlsx) · LPBF · `bending` | 54 (1 held) |
| [dur-borges](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf) · LPBF · `creep` | 21 (6 held) |
| [ni-718-surface](https://mdpi-res.com/d_attachment/jmmp/jmmp-08-00297/article_deploy/jmmp-08-00297-v3.pdf?version=1735096982) · LPBF · `experimental` | 12 (0 held) |
| [lt-weiss](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=7) · LPBF · [`low-temperature`](../../docs/low_temperature.md) | 125 (0 held) |
| [ns-718-sonntag](https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/adem.202302122) · LPBF · `tensile` | 20 (0 held) |
| [lt-hust](https://nvlpubs.nist.gov/nistpubs/jres/75A/jresv75An4p269_A1b.pdf#page=5) · conventional · [`low-temperature`](../../docs/low_temperature.md) | 156 (39 held) |
| [lt-ono](https://www.jstage.jst.go.jp/article/matertrans/45/2/45_2_342/_pdf#page=2) · forged · [`low-temperature`](../../docs/low_temperature.md) | 6 (0 held) |
| [lt-ono-2006](https://www.jstage.jst.go.jp/article/kjsass/54/632/54_259/_pdf#page=2) · forged · [`low-temperature`](../../docs/low_temperature.md) | 4 (0 held) |
| [lt-tobler](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir76-839.pdf#page=108) · forged · [`low-temperature`](../../docs/low_temperature.md) | 38 (4 held) |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) · wrought · `bam-pilot` | 88 (0 held) |
| [lt-weston](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir75-810.pdf#page=193) · wrought · [`low-temperature`](../../docs/low_temperature.md) | 110 (0 held) |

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

[← CuCrZr solution + aged](cucrzr-solution-aged.md) · [All materials](README.md) · [Inconel 718 as-deposited →](inconel-718-as-deposited.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `e90f30de6f3f6a2b`
