[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# CuCrZr AM

<img align="right" width="27%" src="../../docs/assets/materials/copper-fins.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 8 properties · 4 sources

Solution-treated conductivity and direct-aged heat capacity and diffusivity. Rolled CuCrZr and C18150 model inputs fill selected gaps.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [CuCrZr](cucrzr.md)

**Example**  [Compare heat treatments](../../examples/plots.md#cucrzr-heat-treatments)

## Use in Python

Thermal conductivity at 298.15 K · **271.2 W/(m·K)** · source point · [S01 · CuCrZr · LPBF](#s01)

```python
import opensolids as osl

metal = osl.get("CuCrZr AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S01 · CuCrZr · LPBF](#s01) | 271.2 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · nearby room value · [S04 · CuCrZr · stock](#s04) | 383 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>**Proxy** · nominal room value · [S05 · CuCrZr · stock](#s05) | 8940 kg/m³ |
| **[Thermal diffusivity](properties.md#thermal-diffusivity)** `diffusivity`<br>source point · [S03 · CuCrZr · LPBF](#s03) | 99 mm²/s |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>**Proxy** · nominal room value · [S06 · CuCrZr · stock](#s06) | 117 GPa |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![CuCrZr AM property inputs by temperature, with source numbers](plots/cucrzr-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>298.15–1273.15 K, ambient 293.15–303.15 K | CuCrZr · LPBF · [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160)<br>solution 1000 °C 9 h, cooling unspecified |
| <a name="s02"></a>**S02** · `cp`<br>373.15–1173.15 K | CuCrZr · LPBF · [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139)<br>Direct aged at 500 °C for 1 h under nitrogen, furnace cooled |
| <a name="s03"></a>**S03** · `diffusivity`<br>298.15–1173.15 K, ambient 293.15–303.15 K | CuCrZr · LPBF · [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139)<br>Direct aged at 500 °C for 1 h under nitrogen, furnace cooled |
| <a name="s04"></a>**S04** · `cp`<br>293.15 K, ambient 293.15–303.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s05"></a>**S05** · `rho`<br>ambient 293.15–303.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s06"></a>**S06** · `E`<br>ambient 293.15–303.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s07"></a>**S07** · `alpha_mean`<br>573.15 K from 293.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s08"></a>**S08** · `cp`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s09"></a>**S09** · `rho`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s10"></a>**S10** · `alpha_model`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s11"></a>**S11** · `E`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s12"></a>**S12** · `nu`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. C18150, general solution treatment, calculated conductivity. Other aging schedules have separate reference points.
- **S02**  Measured, digitized · differential scanning calorimetry · Tensile and thermal properties, and microstructural evolution of additive-manufactured CuCrZr alloy at elevated temperature. Xie et al., Fig. 2. XOY discs, heat-flow direction unreported. Interior points include digitized readings. This is a separate treatment from the conductivity series.
- **S03**  Measured, digitized · laser flash · Tensile and thermal properties, and microstructural evolution of additive-manufactured CuCrZr alloy at elevated temperature. Xie et al., Fig. 2. XOY discs, heat-flow direction unreported. Interior points include digitized readings. This is a separate treatment from the conductivity series.
- **S04, S05, S06, S07**  Typical · Aurubis, PNA 372, EN 2026 01, p. 1, physical properties. Specific heat listed at 20 °C. No numerical temperature for modulus, density or conductivity. Conductivity applies to soft material. Expansion is an interval mean. Stock CuCrZr. Printing and aging history unresolved.
- **S08, S10, S11**  Model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input. The source does not specify a printed condition.
- **S09, S12**  Constant model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input. The source does not specify a printed condition.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [cucrzr-lpbf-bhandari](../material_sources.md#record-cucrzr-lpbf-bhandari)<br>k | **LPBF** · solution 1000 °C 9 h, cooling unspecified |
| [cucrzr-lpbf-ab-zheng](../material_sources.md#record-cucrzr-lpbf-ab-zheng)<br>k | **LPBF** · as-built |
| [cucrzr-lpbf-dat-zheng](../material_sources.md#record-cucrzr-lpbf-dat-zheng)<br>k | **LPBF** · direct age 490 °C for 60 min, air cooled |
| [cucrzr-lpbf-sat-zheng](../material_sources.md#record-cucrzr-lpbf-sat-zheng)<br>k | **LPBF** · 980 °C for 30 min, water quenched, aged 490 °C for 60 min, air cooled |
| [cucrzr-lpbf-st-zheng](../material_sources.md#record-cucrzr-lpbf-st-zheng)<br>k | **LPBF** · 980 °C for 30 min, water quenched |

| Specimen source, route and pack | Results |
| --- | ---: |
| [lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) · LPBF · `cucrzr` | 40 (2 held) |
| [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) · LPBF · `cucrzr` | 35 (7 held) |
| [lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) · LPBF · `experimental` | 9 (0 held) |
| [lc-biffi](https://d-nb.info/1330136861/34) · LPBF · `tensile` | 6 (2 held) |

```python
import opensolids as osl

record = "cucrzr-lpbf-bhandari"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="CuCrZr"
)
print(len(groups))
```

[← Inconel 625](inconel-625.md) · [All materials](README.md) · [Inconel 718 AM →](inconel-718-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.7.0 · `0e10e6bcdf20e35b`
