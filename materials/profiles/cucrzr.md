[All materials](README.md) / Stock and machined · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# CuCrZr

PNA 372 stock. The room conductivity represents the soft condition. Hot estimates use a separate C18150 model.

**Related profiles**  [CuCrZr AM](cucrzr-am.md)

```python
import opensolids as osl

metal = osl.get("CuCrZr")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 323 W/(m·K) | nominal room value | 01 · CuCrZr · stock |
| Specific heat (`cp`) | 383 J/(kg·K) | nearby room value | 02 · CuCrZr · stock |
| Density (`rho`) | 8940 kg/m³ | nominal room value | 03 · CuCrZr · stock |
| Young’s modulus (`E`) | 117 GPa | nominal room value | 04 · CuCrZr · stock |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![CuCrZr property inputs by temperature, with source numbers](plots/cucrzr.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="aurubis-c18150")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | ambient 293.15–303.15 K | CuCrZr · stock | [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1) · PNA 372 / C18150, rolled stock |
| 02 | `cp` | 293.15 K, ambient 293.15–303.15 K | CuCrZr · stock | [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1) · PNA 372 / C18150, rolled stock |
| 03 | `rho` | ambient 293.15–303.15 K | CuCrZr · stock | [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1) · PNA 372 / C18150, rolled stock |
| 04 | `E` | ambient 293.15–303.15 K | CuCrZr · stock | [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1) · PNA 372 / C18150, rolled stock |
| 05 | `alpha_mean` | 573.15 K from 293.15 K | CuCrZr · stock | [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1) · PNA 372 / C18150, rolled stock |
| 06 | `k` | 300–900 K | CuCrZr · simulation | **Proxy** · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470) · Precipitation-hardened C18150 liner model |
| 07 | `cp` | 300–900 K | CuCrZr · simulation | **Proxy** · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470) · Precipitation-hardened C18150 liner model |
| 08 | `rho` | 300–900 K | CuCrZr · simulation | **Proxy** · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470) · Precipitation-hardened C18150 liner model |
| 09 | `alpha_model` | 300–900 K | CuCrZr · simulation | **Proxy** · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470) · Precipitation-hardened C18150 liner model |
| 10 | `E` | 300–900 K | CuCrZr · simulation | **Proxy** · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470) · Precipitation-hardened C18150 liner model |
| 11 | `nu` | 300–900 K | CuCrZr · simulation | **Proxy** · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470) · Precipitation-hardened C18150 liner model |

### How to read the sources

- **01, 02, 03, 04, 05**  Typical · Aurubis, PNA 372, EN 2026 01, p. 1, physical properties. Specific heat listed at 20 °C. No numerical temperature for modulus, density or conductivity. Conductivity applies to soft material. Expansion is an interval mean.
- **06, 07, 09, 10**  Model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input with unspecified product form.
- **08, 11**  Constant model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input with unspecified product form.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `cucrzr-lpbf-bhandari` | LPBF | solution 1000 °C 9 h, cooling unspecified | k |
| `cucrzr-lpbf-ab-zheng` | LPBF | as-built | k |
| `cucrzr-lpbf-dat-zheng` | LPBF | direct age 490 °C for 60 min, air cooled | k |
| `cucrzr-lpbf-sat-zheng` | LPBF | 980 °C for 30 min, water quenched, aged 490 °C for 60 min, air cooled | k |
| `cucrzr-lpbf-st-zheng` | LPBF | 980 °C for 30 min, water quenched | k |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF | `cucrzr` | 40 | 2 |
| [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) | LPBF | `cucrzr` | 35 | 7 |
| [lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) | LPBF | `experimental` | 9 | 0 |
| [lc-biffi](https://d-nb.info/1330136861/34) | LPBF | `tensile` | 6 | 2 |

```python
import opensolids as osl
print(osl.describe("cucrzr-lpbf-bhandari")["properties"].keys())
groups = osl.observations.bundled().discover(material="CuCrZr")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `e2a035380690311e`
