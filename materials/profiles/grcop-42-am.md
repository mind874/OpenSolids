[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# GRCop-42 AM

<img align="right" width="27%" src="../../docs/assets/materials/copper-wall.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 10 properties · 6 sources

LPBF copper-chromium-niobium. The profile combines conductivity, xenon-flash diffusivity and free strain from different specimen groups. Conductivity has a gap between 200 and 298.15 K.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [GRCop-84 AM](grcop-84-am.md)

**Example**  [Compare five build groups](../../examples/plots.md#grcop-diffusivity)

## Use in Python

Thermal conductivity at 298.15 K · **326.857 W/(m·K)** · mean of inputs · [S01 · GRCop-42 · LPBF](#s01)

```python
import opensolids as osl

metal = osl.get("GRCop-42 AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>mean of inputs · [S01 · GRCop-42 · LPBF](#s01) | 326.857 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · source point · [S02 · GRCop-42 · calculated](#s02) | 384 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>nominal room value · [S04 · GRCop-42 · LPBF](#s04) | 8790 kg/m³ |
| **[Thermal diffusivity](properties.md#thermal-diffusivity)** `diffusivity`<br>mean of chart readings · [S10 · GRCop-42 · LPBF](#s10) | 100.033 mm²/s |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>source point · [S06 · GRCop-42 · LPBF](#s06) | 112.4 GPa |
| **[Poisson’s ratio](properties.md#poissons-ratio)** `nu`<br>source point · [S07 · GRCop-42 · LPBF](#s07) | 0.328 |
| **[Yield strength](properties.md#yield-strength)** `sigma_y`<br>source point · [S08 · GRCop-42 · LPBF](#s08) | 283.5 MPa |
| **[Ultimate tensile strength](properties.md#ultimate-tensile-strength)** `sigma_uts`<br>source point · [S09 · GRCop-42 · LPBF](#s09) | 435.5 MPa |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![GRCop-42 AM property inputs by temperature, with source numbers](plots/grcop-42-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>298.15–973.15 K, ambient 293.15–303.15 K | GRCop-42 · LPBF · [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160)<br>LPBF series 1–7, general HIP procedure |
| <a name="s02"></a>**S02** · `cp`<br>298.15–973.15 K, ambient 293.15–303.15 K | **Proxy** · GRCop-42 · calculated · [chen-42](https://doi.org/10.1016/j.mtcomm.2023.106665)<br>Alloy composition mixture rule |
| <a name="s03"></a>**S03** · `alpha_mean`<br>373.15–1123.15 K from 293.15 K | GRCop-42 · LPBF · [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx)<br>Thermally cycled LPBF, labels 1, 4, 5, 7 |
| <a name="s04"></a>**S04** · `rho`<br>ambient 293.15–303.15 K | GRCop-42 · LPBF · [velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf#page=2)<br>Sapphire system, 50 µm layers |
| <a name="s05"></a>**S05** · `k`<br>40–200 K | GRCop-42 · LPBF · [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604)<br>700 °C, 30 min in air, furnace cooled, vertical |
| <a name="s06"></a>**S06** · `E`<br>123.15–298.15 K, ambient 293.15–303.15 K | GRCop-42 · LPBF · [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604)<br>700 °C, 30 min in air, furnace cooled, vertical |
| <a name="s07"></a>**S07** · `nu`<br>123.15–298.15 K, ambient 293.15–303.15 K | GRCop-42 · LPBF · [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604)<br>700 °C, 30 min in air, furnace cooled, vertical |
| <a name="s08"></a>**S08** · `sigma_y`<br>173.15 K, 223.15 K, 298.15 K | GRCop-42 · LPBF · [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604)<br>700 °C, 30 min in air, furnace cooled, vertical |
| <a name="s09"></a>**S09** · `sigma_uts`<br>173.15 K, 223.15 K, 298.15 K | GRCop-42 · LPBF · [curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604)<br>700 °C, 30 min in air, furnace cooled, vertical |
| <a name="s10"></a>**S10** · `diffusivity`<br>298.15–973.15 K, ambient 293.15–303.15 K | GRCop-42 · LPBF · [tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg)<br>LPBF after HIP, blocks 6, 7, 8 |
| <a name="s11"></a>**S11** · `eps_th`<br>373.15–1123.15 K from 293.15 K | GRCop-42 · LPBF · [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx)<br>Thermally cycled LPBF, labels 1, 4, 5, 7 |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Equal-weight mean across 7 numbered Bhandari conductivity series at each shared temperature. Individual treatments and statistical independence are unconfirmed.
- **S02**  Calculated · Chen et al. (2023), p. 6, §3.3, Eq. 6 and Table 3. Mass-fraction mixture of elemental heat capacities. Independent of build and HIP condition. The authors report contamination concerns with the experimental heat capacity. Calculated alloy heat capacity with no print-specific correction.
- **S03**  Derived · push rod dilatometry · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Appendix A. Mean across selected specimens after cycle 1 was excluded. Secant from 20 °C, prior treatment unknown. Local slopes stay held.
- **S04**  Typical · Velo3D GRCop-42 Copper, p. 2, density. Nominal printed density. The supplier leaves the density method, temperature and HIP state unspecified.
- **S05, S06, S07, S09**  Measured · Tables 4, 5 and 7, sections 2 and 3. Experimental Evaluation of Thermo-Mechanical Properties of GRCop-42, Produced by PBF-LB, at Low Temperatures
- **S08**  Measured · reported yield, offset unspecified · Tables 4, 5 and 7, sections 2 and 3. Experimental Evaluation of Thermo-Mechanical Properties of GRCop-42, Produced by PBF-LB, at Low Temperatures
- **S10**  Digitized · xenon flash · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Fig. 3. Equal mean of selected resolvable xenon-flash series. Digitized to 0.1 mm²/s with a ±0.4 mm²/s reading allowance per marker. The conductivity panel uses a different selection.
- **S11**  Derived · secant to strain · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Appendix A. Derived from the mean expansion coefficients for cycles 2 and 3. Interpolate the secant then multiply by the interval from 20 °C. Prior treatment unknown.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [grcop-42-lpbf-ab-elastic](../material_sources.md#record-grcop-42-lpbf-ab-elastic)<br>E, nu | **LPBF** · as-built · vertical |
| [grcop-42-lpbf-ab-tensile](../material_sources.md#record-grcop-42-lpbf-ab-tensile)<br>sigma_uts, sigma_y | **LPBF** · as-built · vertical |
| [grcop-42-lpbf-ab-k](../material_sources.md#record-grcop-42-lpbf-ab-k)<br>k | **LPBF** · as-built · vertical |
| [grcop-42-lpbf-ht-elastic](../material_sources.md#record-grcop-42-lpbf-ht-elastic)<br>E, nu | **LPBF** · 700 °C, 30 min in air, furnace cooled · vertical |
| [grcop-42-lpbf-ht-tensile](../material_sources.md#record-grcop-42-lpbf-ht-tensile)<br>sigma_uts, sigma_y | **LPBF** · 700 °C, 30 min in air, furnace cooled · vertical |
| [grcop-42-lpbf-ht-k](../material_sources.md#record-grcop-42-lpbf-ht-k)<br>k | **LPBF** · 700 °C, 30 min in air, furnace cooled · vertical |
| [grcop-42-1-lpbf-bhandari](../material_sources.md#record-grcop-42-1-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |
| [grcop-42-2-lpbf-bhandari](../material_sources.md#record-grcop-42-2-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |
| [grcop-42-3-lpbf-bhandari](../material_sources.md#record-grcop-42-3-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |
| [grcop-42-4-lpbf-bhandari](../material_sources.md#record-grcop-42-4-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |
| [grcop-42-5-lpbf-bhandari](../material_sources.md#record-grcop-42-5-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |
| [grcop-42-6-lpbf-bhandari](../material_sources.md#record-grcop-42-6-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |
| [grcop-42-7-lpbf-bhandari](../material_sources.md#record-grcop-42-7-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |

| Specimen source, route and pack | Results |
| --- | ---: |
| [gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) · LP-DED · `tensile` | 10 (0 held) |
| [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) · LPBF · `expansion` | 128 (64 held) |
| [gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) · LPBF · `tensile` | 40 (0 held) |
| [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) · LPBF · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 64 (0 held) |
| [tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) · LPBF · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 24 (0 held) |

```python
import opensolids as osl

record = "grcop-42-lpbf-ab-elastic"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="GRCop-42"
)
print(len(groups))
```

[← A6061-RAM2 HIP T62](a6061-ram2-hip-t62.md) · [All materials](README.md) · [AlSi10Mg AM →](alsi10mg-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `edde1aa58aabf819`
