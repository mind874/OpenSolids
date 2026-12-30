[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# SS316L AM

Low-carbon stainless. DED conductivity and vertical LPBF dynamic stiffness have different histories. The static modulus estimate comes from a model.

**Related profiles**  [SS316](ss316.md) · [SS316L](ss316l.md)

```python
import opensolids as osl

metal = osl.get("SS316L AM")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 13.3 W/(m·K) | source point | 01 · SS316L · DED |
| Specific heat (`cp`) | 452.5 J/(kg·K) | **Proxy** · linear estimate | 07 · SS316L · simulation |
| Density (`rho`) | 7936 kg/m³ | nearby room value | 03 · SS316L · LPBF |
| Young’s modulus (`E`) | 191.62 GPa | **Proxy** · linear estimate | 08 · SS316L · simulation |
| Dynamic modulus (`E_dynamic`) | 196.94 GPa | linear estimate | 02 · SS316L · LPBF |
| Poisson’s ratio (`nu`) | 0.261  | nominal room value | 04 · SS316L · LPBF |
| Expansion input (`alpha_model`) | 14.062 ppm/K | **Proxy** · linear estimate | 10 · SS316L · simulation |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![SS316L AM property inputs by temperature, with source numbers](plots/ss316l-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 298.15–1273.15 K, ambient 293.15–303.15 K | SS316L · DED | [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) · stress relief 899 °C 120 min, HIP, solution 1100 °C 120 min, quench |
| 02 | `E_dynamic` | 297.15–1073.15 K, ambient 293.15–303.15 K | SS316L · LPBF | [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1) · Vertical tower bars, 30 µm layers, 450 °C for 4 h, furnace cooled |
| 03 | `rho` | 297.15 K, ambient 293.15–303.15 K | SS316L · LPBF | [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1) · Vertical tower bars, 30 µm layers, 450 °C for 4 h, furnace cooled |
| 04 | `nu` | ambient 293.15–303.15 K | SS316L · LPBF | [hayward-316l](https://doi.org/10.1016/j.mtcomm.2025.114583) · 100 W, 1200 mm/s, 60 µm hatch, 25 µm layers |
| 05 | `rho` | 297.15–1073.15 K | SS316L · LPBF | **Proxy** · [bam-316l-geometry](https://zenodo.org/records/14616480) · Vertical tower bars, 30 µm layers, 450 °C for 4 h, furnace cooled |
| 06 | `alpha_mean` | 373.15–773.15 K from 293.15 K | SS316L · stock | **Proxy** · [assda-ss316l](https://www.assda.asn.au/images/2015/Technical_Pages/Typical_Physical_Properties_Annealed_Condition.pdf#page=1) · Annealed S31603 / 1.4404 |
| 07 | `cp` | 293.15–1073.15 K | SS316L · simulation | **Proxy** · [nain-316l](https://doi.org/10.3390/ma15124093) · SS316L model for directed energy deposition |
| 08 | `E` | 293.15–1073.15 K | SS316L · simulation | **Proxy** · [nain-316l](https://doi.org/10.3390/ma15124093) · SS316L model for directed energy deposition |
| 09 | `nu` | 293.15–1073.15 K | SS316L · simulation | **Proxy** · [nain-316l](https://doi.org/10.3390/ma15124093) · SS316L model for directed energy deposition |
| 10 | `alpha_model` | 293.15–1073.15 K | SS316L · simulation | **Proxy** · [nain-316l](https://doi.org/10.3390/ma15124093) · SS316L model for directed energy deposition |

### How to read the sources

- **01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Laser powder DED conductivity, general heat treatment. LPBF samples at 50 °C have separate condition IDs in the reference catalog.
- **02**  Measured · dynamic flexural · BAM reference data: Temperature-dependent Young's and shear modulus data for additively and conventionally manufactured variants of austenitic stainless steel AISI 316L. Mean dynamic flexural modulus of three vertical BAM bars. Fixed cohort through 800 °C.
- **03**  Derived · mass and dimensions · BAM reference data: Temperature-dependent Young's and shear modulus data for additively and conventionally manufactured variants of austenitic stainless steel AISI 316L. Mean of three initial geometric densities at 24 °C.
- **04**  Resonant ultrasound · Hayward et al., Table 3, 1200 mm/s. Approximate isotropic inversion of resonant ultrasound for two samples from one disc. Reported mean ±0.032. Assumed near room temperature, test temperature unspecified.
- **05**  Calculated · Rehmer et al., 316_final.xlsx v1.1, St_T_30_v_1 through St_T_30_v_3, A and F. Mean of three bars. Above 24 °C the workbook corrects initial geometric density using external expansion inputs. The temperature trend is a calculated estimate. Density adjusted with external thermal expansion coefficients.
- **06**  Typical · ASSDA, Typical physical properties, annealed condition, p. 1, row S31603 / 1.4404. Approximate interval means from 20 °C to each listed temperature. The table gives no individual heat or test method. Annealed conventional 316L. Print history and direction are unresolved.
- **07, 08, 10**  Model · Nain et al. (2022), Table 1 and mechanical model. Published model inputs from literature. Poisson ratio is assumed constant. Expansion convention unspecified. 316L model parameter, no matching AM test.
- **09**  Constant model · Nain et al. (2022), Table 1 and mechanical model. Published model inputs from literature. Poisson ratio is assumed constant. Expansion convention unspecified. 316L model parameter, no matching AM test.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `ss316l-ded-bhandari` | DED | stress relief 899 °C 120 min, HIP, solution 1100 °C 120 min, quench | k |
| `ss316l-lpbf-fresh-eichler` | LPBF | fresh powder, no post-build heat treatment | k |
| `ss316l-lpbf-horizontal-eichler` | LPBF | standard powder blend, no post-build heat treatment · horizontal | k |
| `ss316l-lpbf-upright-eichler` | LPBF | standard powder blend, no post-build heat treatment · upright | k |
| `ss316l-rolled-eichler` | wrought | cold rolled | k |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [dur-bam](https://zenodo.org/api/records/23694926/files/LCF-PBF-LB-316L_MD-TR_v1.0.xlsx/content) | LPBF | `bam-pilot` | 14 | 1 |
| [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1) | LPBF | `experimental` | 324 | 42 |
| [ht-avila](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf) | LPBF | `service` | 46 | 0 |
| [ss-bam](https://zenodo.org/records/14616480/files/316_final.xlsx?download=1) | wrought | `experimental` | 63 | 0 |
| [ht-avila](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf) | wrought | `service` | 44 | 1 |

```python
import opensolids as osl
print(osl.describe("ss316l-ded-bhandari")["properties"].keys())
groups = osl.observations.bundled().discover(material="SS316L")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `d345f373687ca8fc`
