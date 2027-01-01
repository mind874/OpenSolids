[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# Inconel 718 LPBF aged

<img align="right" width="27%" src="../../docs/assets/materials/nickel-lattice.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 3 properties · 1 source

One CryoMaK study. Solution treated at 980 °C and aged at 720 and 620 °C. Digitized conductivity, specific heat and free strain relative to 290 K. No proxies.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [Inconel 718 AM](inconel-718-am.md) · [Inconel 718 as-deposited](inconel-718-as-deposited.md) · [Inconel 718](inconel-718.md)

**Example**  [Compare all three tests at 77 K](../../examples/plots.md#printed-inconel-718)

## Use in Python

Thermal conductivity at 77 K · **≈ 6.04 W/(m·K)** · interpolated chart reading · [S01 · IN718 · LPBF](#s01)

```python
import opensolids as osl

alloy = "Inconel 718 LPBF aged"
metal = osl.get(alloy)
reading = metal.estimate("k", 77)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(77)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at -196.15 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>interpolated chart reading · [S01 · IN718 · LPBF](#s01) | ≈ 6.04 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>interpolated chart reading · [S02 · IN718 · LPBF](#s02) | ≈ 178 J/(kg·K) |
| **[Thermal strain](properties.md#thermal-strain)** `eps_th`<br>digitized strain · 290 K reference · [S03 · IN718 · LPBF](#s03) | ≈ -2.15e+03 µm/m |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 718 LPBF aged property inputs by temperature, with source numbers](plots/inconel-718-lpbf-aged.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 77, source="lt-weiss")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>3.38–181 K | IN718 · LPBF · [lt-weiss](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=7)<br>SLM, 980 °C for 1 h, 720 °C for 8 h, cooled at 55 °C/h to 620 °C for 8 h, x direction |
| <a name="s02"></a>**S02** · `cp`<br>3.55–270 K | IN718 · LPBF · [lt-weiss](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=7)<br>SLM, 980 °C for 1 h, 720 °C for 8 h, cooled at 55 °C/h to 620 °C for 8 h, calorimetry cube |
| <a name="s03"></a>**S03** · `eps_th`<br>4–300 K from 290 K | IN718 · LPBF · [lt-weiss](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=7)<br>SLM, 980 °C for 1 h, 720 °C for 8 h, cooled at 55 °C/h to 620 °C for 8 h, x direction by legend order |

### How to read the sources

- **S01**  Digitized · four probe thermal · Cryogenic thermo-physical properties of additive manufactured materials. Weiss et al., Fig. 7b. Four-probe measurement. Only isolated filled x markers. Temperature and conductivity are approximate. Use the nearest bracketing marker below 4 K. The z symbols, merged tail and bulk reference line are excluded.
- **S02**  Digitized · heat pulse · Cryogenic thermo-physical properties of additive manufactured materials. Weiss et al., Fig. 10a. Heat-pulse measurements. Both coordinates are approximate. Section 4.4 and the legend identify a single series. No direction is assigned.
- **S03**  Digitized, derived · dilatometry · Cryogenic thermo-physical properties of additive manufactured materials. Weiss et al., Fig. 9a. Digitized violet trace. Axial strain relative to 290 K. The z trace is partly obscured. No differentiation into an expansion coefficient.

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

[← Inconel 718 as-deposited](inconel-718-as-deposited.md) · [All materials](README.md) · [6061 AM →](6061-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `560d8cfccb6ea6ad`
