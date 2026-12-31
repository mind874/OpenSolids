[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# Inconel 625 AM

<img align="right" width="27%" src="../../docs/assets/materials/nickel-turning.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 8 properties · 5 sources

LPBF conductivity, miniature tensile tests at room temperature and a separate solution-treated strength series.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [Inconel 625](inconel-625.md)

**Example**  [Compare deposition routes](../../examples/plots.md#inconel-625-by-process)

## Use in Python

Thermal conductivity at 298.15 K · **10.3 W/(m·K)** · source point · [S01 · IN625 · LPBF](#s01)

```python
import opensolids as osl

metal = osl.get("Inconel 625 AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S01 · IN625 · LPBF](#s01) | 10.3 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · model input · linear estimate · [S05 · IN625 · simulation](#s05) | 410.944 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>**Proxy** · nominal room value · [S06 · IN625 · wrought](#s06) | 8440 kg/m³ |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>nominal room value · [S02 · IN625 · LPBF](#s02) | 149.452 GPa |
| **[Poisson’s ratio](properties.md#poissons-ratio)** `nu`<br>**Proxy** · linear estimate · [S08 · IN625 · wrought](#s08) | 0.311837 |
| **[Expansion input](properties.md#expansion-input)** `alpha_model`<br>**Proxy** · model input · linear estimate · [S09 · IN625 · simulation](#s09) | 12.7312 ppm/K |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 625 AM property inputs by temperature, with source numbers](plots/inconel-625-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>298.15–1273.15 K, ambient 293.15–303.15 K | IN625 · LPBF · [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160)<br>stress relief 1066 °C 90 min, HIP, solution 1177 °C 1 h, quench |
| <a name="s02"></a>**S02** · `E`<br>ambient 293.15–303.15 K | IN625 · LPBF · [ni-nist-2588](https://doi.org/10.18434/mds2-2588)<br>As-built vertical miniature tensile bars, alternating XY scan |
| <a name="s03"></a>**S03** · `sigma_y`<br>293.15 K, 1033.15 K | IN625 · LPBF · [curated-public-src:ni-625-fe](https://doi.org/10.3390/ma15196606)<br>stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool, horizontal |
| <a name="s04"></a>**S04** · `sigma_uts`<br>293.15 K, 1033.15 K | IN625 · LPBF · [curated-public-src:ni-625-fe](https://doi.org/10.3390/ma15196606)<br>stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool, horizontal |
| <a name="s05"></a>**S05** · `cp`<br>255.15–1366.15 K | **Proxy** · IN625 · simulation · [malmelov-625](https://doi.org/10.3390/met10010058)<br>Alloy 625 process simulation |
| <a name="s06"></a>**S06** · `rho`<br>ambient 293.15–303.15 K | **Proxy** · IN625 · wrought · [special-metals-625](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2)<br>Solution-treated ¾-inch hot-rolled rod for elastic properties |
| <a name="s07"></a>**S07** · `E`<br>293.15–1273.15 K | **Proxy** · IN625 · simulation · [malmelov-625](https://doi.org/10.3390/met10010058)<br>Alloy 625 process simulation |
| <a name="s08"></a>**S08** · `nu`<br>294.15–1033.15 K, ambient 293.15–303.15 K | **Proxy** · IN625 · wrought · [special-metals-625](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2)<br>Solution-treated ¾-inch hot-rolled rod for elastic properties |
| <a name="s09"></a>**S09** · `alpha_model`<br>293.15–1273.15 K | **Proxy** · IN625 · simulation · [malmelov-625](https://doi.org/10.3390/met10010058)<br>Alloy 625 process simulation |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Machine-Learning-Based Thermal Conductivity Prediction for Additively Manufactured Alloys
- **S02**  Derived · uniaxial tensile · NIST AM Bench 2022, mini-tensile results_TRUE stress strain.xlsx, true Elastic Modulus!D2:D13. Mean slope of the true elastic region for 12 specimens. Temperature recorded as RT only.
- **S03**  Measured · reported yield, offset unspecified · Tables 1 and 2, section 2. Effect of Fe and C Contents on the Microstructure and High-Temperature Mechanical Properties of IN625 Alloy Processed by Laser Powder Bed Fusion
- **S04**  Measured · Tables 1 and 2, section 2. Effect of Fe and C Contents on the Microstructure and High-Temperature Mechanical Properties of IN625 Alloy Processed by Laser Powder Bed Fusion
- **S05, S07, S09**  Model · Malmelöv, Lundbäck and Lindgren (2020), Table 1. Model inputs taken from literature. Heat capacity has a different temperature grid from modulus. Expansion convention unspecified. No fusion heat included. Grade-level model or supplier data without matching AM process or orientation.
- **S06, S08**  Typical · Special Metals, INCONEL alloy 625, pp. 2–3, Tables 2–4. Poisson ratio from the dynamic test series, selected printed Celsius coordinates. Density is a general alloy figure without test temperature or product condition. Grade-level model or supplier data without matching AM process or orientation.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [in625-ded-bhandari](../material_sources.md#record-in625-ded-bhandari)<br>k | **DED** · stress relief 1066 °C 90 min, HIP, solution 1177 °C 1 h, quench |
| [in625-lpbf-bhandari](../material_sources.md#record-in625-lpbf-bhandari)<br>k | **LPBF** · stress relief 1066 °C 90 min, HIP, solution 1177 °C 1 h, quench |
| [in625-lpbf-powder-1-as-built](../material_sources.md#record-in625-lpbf-powder-1-as-built)<br>sigma_uts, sigma_y | **LPBF** · as-built · horizontal |
| [in625-lpbf-powder-1-sr](../material_sources.md#record-in625-lpbf-powder-1-sr)<br>sigma_uts, sigma_y | **LPBF** · stress relief 870 °C 1 h, forced air cool · horizontal |
| [in625-lpbf-powder-1-st](../material_sources.md#record-in625-lpbf-powder-1-st)<br>sigma_uts, sigma_y | **LPBF** · stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool · horizontal |
| [in625-lpbf-powder-2-as-built](../material_sources.md#record-in625-lpbf-powder-2-as-built)<br>sigma_uts, sigma_y | **LPBF** · as-built · horizontal |
| [in625-lpbf-powder-2-sr](../material_sources.md#record-in625-lpbf-powder-2-sr)<br>sigma_uts, sigma_y | **LPBF** · stress relief 870 °C 1 h, forced air cool · horizontal |
| [in625-lpbf-powder-2-st](../material_sources.md#record-in625-lpbf-powder-2-st)<br>sigma_uts, sigma_y | **LPBF** · stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool · horizontal |
| [in625-wrought-bhandari](../material_sources.md#record-in625-wrought-bhandari)<br>k | **wrought** · annealed 1010 °C 1 h, quenched |

| Specimen source, route and pack | Results |
| --- | ---: |
| [tm-adamczyk](https://doi.org/10.1016/j.measurement.2022.111955) · LP-DED · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 9 (9 held) |
| [tm-promakhov](https://mdpi-res.com/d_attachment/metals/metals-11-01796/article_deploy/metals-11-01796.pdf) · LP-DED · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 1 (0 held) |
| [ni-nist-2588](https://data.nist.gov/od/ds/mds2-2588/ANSWERS%20Macroscale_CHAL-AMB2022-04-MaTTO.zip) · LPBF · `ambench` | 744 (8 held) |
| [ni-nist-2681](https://data.nist.gov/od/ds/mds2-2681/CHAL-AMB2022-04-MaCTO%20submission%20ANSWERS.xlsx) · LPBF · `compression` | 57 (0 held) |

```python
import opensolids as osl

record = "in625-ded-bhandari"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="IN625"
)
print(len(groups))
```

[← SS316L AM](ss316l-am.md) · [All materials](README.md) · [GRCop-84 AM →](grcop-84-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.7.0 · `700b465431dd13e6`
