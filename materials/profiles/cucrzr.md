[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Stock](README.md#stock-and-machined) · [By property](properties.md) · [Exact records](../material_sources.md)

# CuCrZr

<img align="right" width="27%" src="../../docs/assets/materials/milled-copper.jpg" alt="">

**[Stock and machined](README.md#stock-and-machined)** · 7 properties · 2 sources

PNA 372 stock. The room conductivity represents the soft condition. Hot estimates use a separate C18150 model.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [CuCrZr AM](cucrzr-am.md)

## Use in Python

Thermal conductivity at 298.15 K · **323 W/(m·K)** · nominal room value · [S01 · CuCrZr · stock](#s01)

```python
import opensolids as osl

metal = osl.get("CuCrZr")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>nominal room value · [S01 · CuCrZr · stock](#s01) | 323 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>nearby room value · [S02 · CuCrZr · stock](#s02) | 383 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>nominal room value · [S03 · CuCrZr · stock](#s03) | 8940 kg/m³ |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>nominal room value · [S04 · CuCrZr · stock](#s04) | 117 GPa |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![CuCrZr property inputs by temperature, with source numbers](plots/cucrzr.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="aurubis-c18150")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>ambient 293.15–303.15 K | CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s02"></a>**S02** · `cp`<br>293.15 K, ambient 293.15–303.15 K | CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s03"></a>**S03** · `rho`<br>ambient 293.15–303.15 K | CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s04"></a>**S04** · `E`<br>ambient 293.15–303.15 K | CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s05"></a>**S05** · `alpha_mean`<br>573.15 K from 293.15 K | CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s06"></a>**S06** · `k`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s07"></a>**S07** · `cp`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s08"></a>**S08** · `rho`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s09"></a>**S09** · `alpha_model`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s10"></a>**S10** · `E`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s11"></a>**S11** · `nu`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |

### How to read the sources

- **S01, S02, S03, S04, S05**  Typical · Aurubis, PNA 372, EN 2026 01, p. 1, physical properties. Specific heat listed at 20 °C. No numerical temperature for modulus, density or conductivity. Conductivity applies to soft material. Expansion is an interval mean.
- **S06, S07, S09, S10**  Model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input with unspecified product form.
- **S08, S11**  Constant model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input with unspecified product form.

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

| Specimen source, route and pack | Results | Held |
| --- | ---: | ---: |
| [lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) · LPBF · `cucrzr` | 40 | 2 |
| [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) · LPBF · `cucrzr` | 35 | 7 |
| [lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) · LPBF · `experimental` | 9 | 0 |
| [lc-biffi](https://d-nb.info/1330136861/34) · LPBF · `tensile` | 6 | 2 |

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

[← SS316L](ss316l.md) · [All materials](README.md) · [Inconel 718 →](inconel-718.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.1 · `e2a035380690311e`
