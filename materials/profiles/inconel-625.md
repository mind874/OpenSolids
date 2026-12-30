[All materials](README.md) / Stock and machined · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# Inconel 625

Wrought conductivity, solution-treated elasticity data and alloy-level simulation inputs.

**Related profiles**  [Inconel 625 AM](inconel-625-am.md)

```python
import opensolids as osl

metal = osl.get("Inconel 625")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 10.4 W/(m·K) | source point | 01 · IN625 · wrought |
| Specific heat (`cp`) | 410.94 J/(kg·K) | linear estimate | 02 · IN625 · simulation |
| Density (`rho`) | 8440 kg/m³ | nominal room value | 03 · IN625 · wrought |
| Young’s modulus (`E`) | 207.75 GPa | linear estimate | 04 · IN625 · simulation |
| Poisson’s ratio (`nu`) | 0.31184  | linear estimate | 05 · IN625 · wrought |
| Expansion input (`alpha_model`) | 12.731 ppm/K | linear estimate | 06 · IN625 · simulation |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 625 property inputs by temperature, with source numbers](plots/inconel-625.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 298.15–1273.15 K, ambient 293.15–303.15 K | IN625 · wrought | [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) · annealed 1010 °C 1 h, quenched |
| 02 | `cp` | 255.15–1366.15 K | IN625 · simulation | [malmelov-625](https://doi.org/10.3390/met10010058) · Alloy 625 process simulation |
| 03 | `rho` | ambient 293.15–303.15 K | IN625 · wrought | [special-metals-625](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2) · Solution-treated ¾-inch hot-rolled rod for elastic properties |
| 04 | `E` | 293.15–1273.15 K | IN625 · simulation | [malmelov-625](https://doi.org/10.3390/met10010058) · Alloy 625 process simulation |
| 05 | `nu` | 294.15–1033.15 K, ambient 293.15–303.15 K | IN625 · wrought | [special-metals-625](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2) · Solution-treated ¾-inch hot-rolled rod for elastic properties |
| 06 | `alpha_model` | 293.15–1273.15 K | IN625 · simulation | [malmelov-625](https://doi.org/10.3390/met10010058) · Alloy 625 process simulation |

### How to read the sources

- **01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Machine-Learning-Based Thermal Conductivity Prediction for Additively Manufactured Alloys
- **02, 04, 06**  Model · Malmelöv, Lundbäck and Lindgren (2020), Table 1. Model inputs taken from literature. Heat capacity has a different temperature grid from modulus. Expansion convention unspecified. No fusion heat included.
- **03, 05**  Typical · Special Metals, INCONEL alloy 625, pp. 2–3, Tables 2–4. Poisson ratio from the dynamic test series, selected printed Celsius coordinates. Density is a general alloy figure without test temperature or product condition.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `in625-ded-bhandari` | DED | stress relief 1066 °C 90 min, HIP, solution 1177 °C 1 h, quench | k |
| `in625-lpbf-bhandari` | LPBF | stress relief 1066 °C 90 min, HIP, solution 1177 °C 1 h, quench | k |
| `in625-lpbf-powder-1-as-built` | LPBF | as-built · horizontal | sigma_uts, sigma_y |
| `in625-lpbf-powder-1-sr` | LPBF | stress relief 870 °C 1 h, forced air cool · horizontal | sigma_uts, sigma_y |
| `in625-lpbf-powder-1-st` | LPBF | stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool · horizontal | sigma_uts, sigma_y |
| `in625-lpbf-powder-2-as-built` | LPBF | as-built · horizontal | sigma_uts, sigma_y |
| `in625-lpbf-powder-2-sr` | LPBF | stress relief 870 °C 1 h, forced air cool · horizontal | sigma_uts, sigma_y |
| `in625-lpbf-powder-2-st` | LPBF | stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool · horizontal | sigma_uts, sigma_y |
| `in625-wrought-bhandari` | wrought | annealed 1010 °C 1 h, quenched | k |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [ni-nist-2588](https://data.nist.gov/od/ds/mds2-2588/ANSWERS%20Macroscale_CHAL-AMB2022-04-MaTTO.zip) | LPBF | `ambench` | 744 | 8 |
| [ni-nist-2681](https://data.nist.gov/od/ds/mds2-2681/CHAL-AMB2022-04-MaCTO%20submission%20ANSWERS.xlsx) | LPBF | `compression` | 57 | 0 |

```python
import opensolids as osl
print(osl.describe("in625-ded-bhandari")["properties"].keys())
groups = osl.observations.bundled().discover(material="IN625")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `ab147171fdf5f789`
