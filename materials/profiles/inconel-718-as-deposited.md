[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# Inconel 718 as-deposited

<img align="right" width="27%" src="../../docs/assets/materials/nickel-lattice.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 4 properties · 1 source

A single LPBF study. Heat capacity, density, diffusivity and conductivity from 50 to 900 °C.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [Inconel 718 AM](inconel-718-am.md) · [Inconel 718 LPBF aged](inconel-718-lpbf-aged.md) · [Inconel 718](inconel-718.md)

**Example**  [Plot a temperature sweep](../../examples/plots.md#inconel-718-thermal-properties)

## Use in Python

Thermal conductivity at 323.15 K · **11.666 W/(m·K)** · source point · [S01 · IN718 · LPBF](#s01)

```python
import opensolids as osl

alloy = "Inconel 718 as-deposited"
metal = osl.get(alloy)
reading = metal.estimate("k", 323.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(323.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 50 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S01 · IN718 · LPBF](#s01) | 11.666 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>source point · [S02 · IN718 · LPBF](#s02) | 462.345 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>source point · [S03 · IN718 · LPBF](#s03) | 8200 kg/m³ |
| **[Thermal diffusivity](properties.md#thermal-diffusivity)** `diffusivity`<br>source point · [S04 · IN718 · LPBF](#s04) | 3.077 mm²/s |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 718 as-deposited property inputs by temperature, with source numbers](plots/inconel-718-as-deposited.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 323.15, source="curated-public-src:ni-718-thermal")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |
| <a name="s02"></a>**S02** · `cp`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |
| <a name="s03"></a>**S03** · `rho`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |
| <a name="s04"></a>**S04** · `diffusivity`<br>323.15–1173.15 K | IN718 · LPBF · [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372)<br>as-deposited |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.
- **S02, S03, S04**  Measured · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.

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

[← Inconel 718 AM](inconel-718-am.md) · [All materials](README.md) · [Inconel 718 LPBF aged →](inconel-718-lpbf-aged.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `be16687f9661fa34`
