[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# SS316L AM

<img align="right" width="27%" src="../../docs/assets/materials/steel-struts.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 11 properties · 8 sources

Low-carbon stainless. LPBF strengths at 77 K, conductivity, LENS diffusivity and dynamic stiffness come from separate tests. The static modulus estimate comes from a model.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [SS316](ss316.md) · [SS316L](ss316l.md)

**Example**  [Inspect all nine flash readings](../../examples/plots.md#316l-diffusivity)

## Use in Python

Thermal conductivity at 298.15 K · **13.3 W/(m·K)** · source point · [S01 · SS316L · DED](#s01)

```python
import opensolids as osl

metal = osl.get("SS316L AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S01 · SS316L · DED](#s01) | 13.3 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · model input · linear estimate · [S09 · SS316L · simulation](#s09) | 452.5 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>nearby room value · [S03 · SS316L · LPBF](#s03) | 7936 kg/m³ |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>**Proxy** · model input · linear estimate · [S10 · SS316L · simulation](#s10) | 191.625 GPa |
| **[Dynamic modulus](properties.md#dynamic-modulus)** `E_dynamic`<br>linear estimate · [S02 · SS316L · LPBF](#s02) | 196.943 GPa |
| **[Poisson’s ratio](properties.md#poissons-ratio)** `nu`<br>nominal room value · [S06 · SS316L · LPBF](#s06) | 0.261 |
| **[Expansion input](properties.md#expansion-input)** `alpha_model`<br>**Proxy** · model input · linear estimate · [S12 · SS316L · simulation](#s12) | 14.0625 ppm/K |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![SS316L AM property inputs by temperature, with source numbers](plots/ss316l-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>298.15–1273.15 K, ambient 293.15–303.15 K | SS316L · DED · [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160)<br>stress relief 899 °C 120 min, HIP, solution 1100 °C 120 min, quench |
| <a name="s02"></a>**S02** · `E_dynamic`<br>297.15–1073.15 K, ambient 293.15–303.15 K | SS316L · LPBF · [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1)<br>Vertical tower bars, 30 µm layers, 450 °C for 4 h, furnace cooled |
| <a name="s03"></a>**S03** · `rho`<br>297.15 K, ambient 293.15–303.15 K | SS316L · LPBF · [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1)<br>Vertical tower bars, 30 µm layers, 450 °C for 4 h, furnace cooled |
| <a name="s04"></a>**S04** · `sigma_y`<br>77 K | SS316L · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>STS 316L as built, pin-loaded LPBF bars |
| <a name="s05"></a>**S05** · `sigma_uts`<br>77 K | SS316L · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>STS 316L as built, pin-loaded LPBF bars |
| <a name="s06"></a>**S06** · `nu`<br>ambient 293.15–303.15 K | SS316L · LPBF · [hayward-316l](https://doi.org/10.1016/j.mtcomm.2025.114583)<br>100 W, 1200 mm/s, 60 µm hatch, 25 µm layers |
| <a name="s07"></a>**S07** · `rho`<br>297.15–1073.15 K | **Proxy** · SS316L · LPBF · [bam-316l-geometry](https://zenodo.org/records/14616480)<br>Vertical tower bars, 30 µm layers, 450 °C for 4 h, furnace cooled |
| <a name="s08"></a>**S08** · `alpha_mean`<br>373.15–773.15 K from 293.15 K | **Proxy** · SS316L · stock · [assda-ss316l](https://www.assda.asn.au/images/2015/Technical_Pages/Typical_Physical_Properties_Annealed_Condition.pdf#page=1)<br>Annealed S31603 / 1.4404 |
| <a name="s09"></a>**S09** · `cp`<br>293.15–1073.15 K | **Proxy** · SS316L · simulation · [nain-316l](https://doi.org/10.3390/ma15124093)<br>SS316L model for directed energy deposition |
| <a name="s10"></a>**S10** · `E`<br>293.15–1073.15 K | **Proxy** · SS316L · simulation · [nain-316l](https://doi.org/10.3390/ma15124093)<br>SS316L model for directed energy deposition |
| <a name="s11"></a>**S11** · `nu`<br>293.15–1073.15 K | **Proxy** · SS316L · simulation · [nain-316l](https://doi.org/10.3390/ma15124093)<br>SS316L model for directed energy deposition |
| <a name="s12"></a>**S12** · `alpha_model`<br>293.15–1073.15 K | **Proxy** · SS316L · simulation · [nain-316l](https://doi.org/10.3390/ma15124093)<br>SS316L model for directed energy deposition |
| <a name="s13"></a>**S13** · `diffusivity`<br>313.35–353.35 K | SS316L · LP-DED · [tm-adamczyk](https://doi.org/10.1016/j.measurement.2022.111955)<br>LENS 850-R, 600 W, S235 substrate |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Laser powder DED conductivity, general heat treatment. LPBF samples at 50 °C have separate condition IDs in the reference catalog.
- **S02**  Measured · dynamic flexural · BAM reference data: Temperature-dependent Young's and shear modulus data for additively and conventionally manufactured variants of austenitic stainless steel AISI 316L. Mean dynamic flexural modulus of three vertical BAM bars. Fixed cohort through 800 °C.
- **S03**  Derived · mass and dimensions · BAM reference data: Temperature-dependent Young's and shear modulus data for additively and conventionally manufactured variants of austenitic stainless steel AISI 316L. Mean of three initial geometric densities at 24 °C.
- **S04, S05**  Measured · uniaxial tensile · Mechanical and thermal properties of 3D printing metallic materials at cryogenic temperatures. Kim et al., mechanical Table 4. Means of three tests, 0.2% offset yield. The ± error type and build orientation are unresolved. No transfer to Type 316.
- **S06**  Resonant ultrasound · Hayward et al., Table 3, 1200 mm/s. Approximate isotropic inversion of resonant ultrasound for two samples from one disc. Reported mean ±0.032. Assumed near room temperature, test temperature unspecified.
- **S07**  Calculated · Rehmer et al., 316_final.xlsx v1.1, St_T_30_v_1 through St_T_30_v_3, A and F. Mean of three bars. Above 24 °C the workbook corrects initial geometric density using external expansion inputs. The temperature trend is a calculated estimate. Density adjusted with external thermal expansion coefficients.
- **S08**  Typical · ASSDA, Typical physical properties, annealed condition, p. 1, row S31603 / 1.4404. Approximate interval means from 20 °C to each listed temperature. The table gives no individual heat or test method. Annealed conventional 316L. Print history and direction are unresolved.
- **S09, S10, S12**  Model · Nain et al. (2022), Table 1 and mechanical model. Published model inputs from literature. Poisson ratio is assumed constant. Expansion convention unspecified. 316L model parameter, no matching AM test.
- **S11**  Constant model · Nain et al. (2022), Table 1 and mechanical model. Published model inputs from literature. Poisson ratio is assumed constant. Expansion convention unspecified. 316L model parameter, no matching AM test.
- **S13**  Measured · laser flash · Adamczyk et al. (2022), Table 3, 316L column. Equal mean of three measured entries per temperature. Thickness and repeat identity unresolved. Interpolated only between these means. Excludes the pooled target and predicted blade values.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [ss316l-ded-bhandari](../material_sources.md#record-ss316l-ded-bhandari)<br>k | **DED** · stress relief 899 °C 120 min, HIP, solution 1100 °C 120 min, quench |
| [ss316l-lpbf-fresh-eichler](../material_sources.md#record-ss316l-lpbf-fresh-eichler)<br>k | **LPBF** · fresh powder, no post-build heat treatment |
| [ss316l-lpbf-horizontal-eichler](../material_sources.md#record-ss316l-lpbf-horizontal-eichler)<br>k | **LPBF** · standard powder blend, no post-build heat treatment · horizontal |
| [ss316l-lpbf-upright-eichler](../material_sources.md#record-ss316l-lpbf-upright-eichler)<br>k | **LPBF** · standard powder blend, no post-build heat treatment · upright |
| [ss316l-rolled-eichler](../material_sources.md#record-ss316l-rolled-eichler)<br>k | **wrought** · cold rolled |

| Specimen source, route and pack | Results |
| --- | ---: |
| [tm-adamczyk](https://doi.org/10.1016/j.measurement.2022.111955) · LP-DED · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 9 (0 held) |
| [dur-bam](https://zenodo.org/api/records/23694926/files/LCF-PBF-LB-316L_MD-TR_v1.0.xlsx/content) · LPBF · `bam-pilot` | 14 (1 held) |
| [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1) · LPBF · `experimental` | 324 (42 held) |
| [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf) · LPBF · [`low-temperature`](../../docs/low_temperature.md) | 2 (0 held) |
| [ht-avila](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf) · LPBF · `service` | 46 (0 held) |
| [tm-chierici](https://link.springer.com/content/pdf/10.1007/s40964-023-00466-z.pdf) · LPBF · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 13 (0 held) |
| [tm-tosto](https://link.springer.com/content/pdf/10.1007/s40436-026-00594-z.pdf) · MEX · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 13 (7 held) |
| [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1) · wrought · `experimental` | 63 (0 held) |
| [ht-avila](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf) · wrought · `service` | 44 (1 held) |
| [tm-chierici](https://link.springer.com/content/pdf/10.1007/s40964-023-00466-z.pdf) · wrought · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 3 (0 held) |

```python
import opensolids as osl

record = "ss316l-ded-bhandari"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="SS316L"
)
print(len(groups))
```

[← AlSi10Mg AM](alsi10mg-am.md) · [All materials](README.md) · [Inconel 625 AM →](inconel-625-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `e70d6c280a668139`
