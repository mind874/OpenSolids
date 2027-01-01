[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# GRCop-84 AM

<img align="right" width="27%" src="../../docs/assets/materials/copper-gyroid.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 6 properties · 7 sources

LPBF conductivity and diffusivity, calculated heat capacity and free strain from cycled samples. Density and additional thermal ranges use handbook estimates.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [GRCop-42 AM](grcop-42-am.md)

**Example**  [Compare five build groups](../../examples/plots.md#grcop-diffusivity)

## Use in Python

Thermal conductivity at 298.15 K · **299.95 W/(m·K)** · mean of inputs · [S01 · GRCop-84 · LPBF](#s01)

```python
import opensolids as osl

metal = osl.get("GRCop-84 AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>mean of inputs · [S01 · GRCop-84 · LPBF](#s01) | 299.95 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · source point · [S02 · GRCop-84 · calculated](#s02) | 383 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>**Proxy** · handbook fit · [S06 · GRCop-84 · unspecified](#s06) | 8616.42 kg/m³ |
| **[Thermal diffusivity](properties.md#thermal-diffusivity)** `diffusivity`<br>mean of chart readings · [S07 · GRCop-84 · LPBF](#s07) | 90.6 mm²/s |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![GRCop-84 AM property inputs by temperature, with source numbers](plots/grcop-84-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>298.15–973.15 K, ambient 293.15–303.15 K | GRCop-84 · LPBF · [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160)<br>LPBF series 1–2, general HIP procedure |
| <a name="s02"></a>**S02** · `cp`<br>298.15–973.15 K, ambient 293.15–303.15 K | **Proxy** · GRCop-84 · calculated · [chen-84](https://doi.org/10.1016/j.mtcomm.2023.106665)<br>Alloy composition mixture rule |
| <a name="s03"></a>**S03** · `alpha_mean`<br>373.15–1123.15 K from 293.15 K | GRCop-84 · LPBF · [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx)<br>Thermally cycled LPBF, labels 1, 2 |
| <a name="s04"></a>**S04** · `k`<br>80–1173 K | **Proxy** · GRCop-84 · unspecified · [snp-84](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=230)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s05"></a>**S05** · `cp`<br>293–1173 K | **Proxy** · GRCop-84 · unspecified · [snp-84](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=236)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s06"></a>**S06** · `rho`<br>70–1273 K | **Proxy** · GRCop-84 · unspecified · [snp-84](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=228)<br>Handbook fit at 100% theoretical density, product and treatment unresolved |
| <a name="s07"></a>**S07** · `diffusivity`<br>298.15–973.15 K, ambient 293.15–303.15 K | GRCop-84 · LPBF · [tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg)<br>LPBF after HIP, blocks 1, 2 |
| <a name="s08"></a>**S08** · `eps_th`<br>373.15–1123.15 K from 293.15 K | GRCop-84 · LPBF · [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx)<br>Thermally cycled LPBF, labels 1, 2 |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Equal-weight mean across 2 numbered Bhandari conductivity series at each shared temperature. Individual treatments and statistical independence are unconfirmed.
- **S02**  Calculated · Chen et al. (2023), p. 6, §3.3, Eq. 6 and Table 3. Mass-fraction mixture of elemental heat capacities. Independent of build and HIP condition. The authors report contamination concerns with the experimental heat capacity. Calculated alloy heat capacity with no print-specific correction.
- **S03**  Derived · push rod dilatometry · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Appendix A. Mean across selected specimens after cycle 1 was excluded. Secant from 20 °C, prior treatment unknown. Local slopes stay held.
- **S04**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 230. No porosity or build correction. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(ln(T)). GRCop-84 at theoretical density. Actual porosity, thermal history and orientation unresolved. The fit returns `W/(m*K)` using coefficients `[6893, -3466, 599.5, -34.18]`.
- **S05**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF p. 236. No porosity or build correction. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. P(x). GRCop-84 at theoretical density. Actual porosity, thermal history and orientation unresolved. The fit returns `J/(g*K)` using coefficients `[0.2539, 0.6563, -0.8903, 0.4292]`.
- **S06**  Published fit · Published engineering fit · Milner, Karkos and Bowers (2024), NASA SNP-HDBK-0008 Rev. 3.1, PDF pp. 228, 232. No porosity or build correction. Calculated from the expansion fit. T is in kelvin. x = T/1000. P(z) uses coefficients in ascending powers. c[0] divided by (1 + (c[1] + c[2] T^c[3])/100)³, indexed from zero. GRCop-84 at theoretical density. Actual porosity, thermal history and orientation unresolved. The fit returns `kg/m^3` using coefficients `[8620, -0.3287, 0.0002265, 1.285]`.
- **S07**  Digitized · xenon flash · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Fig. 3b. Equal mean of both xenon-flash series. Digitized to 0.1 mm²/s with a ±0.4 mm²/s reading allowance per marker.
- **S08**  Derived · secant to strain · Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84. Chen et al., Appendix A. Derived from the mean expansion coefficients for cycles 2 and 3. Interpolate the secant then multiply by the interval from 20 °C. Prior treatment unknown.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [grcop-84-1-lpbf-bhandari](../material_sources.md#record-grcop-84-1-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |
| [grcop-84-2-lpbf-bhandari](../material_sources.md#record-grcop-84-2-lpbf-bhandari)<br>k | **LPBF** · HIP per general family procedure, individual treatment unconfirmed |

| Specimen source, route and pack | Results |
| --- | ---: |
| [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) · LPBF · `expansion` | 64 (32 held) |
| [gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) · LPBF · `tensile` | 10 (0 held) |
| [sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) · LPBF · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 32 (0 held) |
| [tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) · LPBF · [`thermomechanical`](../../docs/thermomechanical_observations.md) | 16 (0 held) |

```python
import opensolids as osl

record = "grcop-84-1-lpbf-bhandari"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="GRCop-84"
)
print(len(groups))
```

[← Inconel 625 AM](inconel-625-am.md) · [All materials](README.md) · [6061-T6 →](6061-t6.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `83eb06959c32fd7b`
