[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# Inconel 625 AM

LPBF conductivity, miniature tensile tests at room temperature and a separate solution-treated strength series.

**Related profiles**  [Inconel 625](inconel-625.md)

```python
import opensolids as osl

metal = osl.get("Inconel 625 AM")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 10.3 W/(m·K) | source point | 01 · IN625 · LPBF |
| Specific heat (`cp`) | 410.94 J/(kg·K) | **Proxy** · linear estimate | 05 · IN625 · simulation |
| Density (`rho`) | 8440 kg/m³ | **Proxy** · nominal room value | 06 · IN625 · wrought |
| Young’s modulus (`E`) | 149.45 GPa | nominal room value | 02 · IN625 · LPBF |
| Poisson’s ratio (`nu`) | 0.31184  | **Proxy** · linear estimate | 08 · IN625 · wrought |
| Expansion input (`alpha_model`) | 12.731 ppm/K | **Proxy** · linear estimate | 09 · IN625 · simulation |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 625 AM property inputs by temperature, with source numbers](plots/inconel-625-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 298.15–1273.15 K, ambient 293.15–303.15 K | IN625 · LPBF | [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) · stress relief 1066 °C 90 min, HIP, solution 1177 °C 1 h, quench |
| 02 | `E` | ambient 293.15–303.15 K | IN625 · LPBF | [ni-nist-2588](https://doi.org/10.18434/mds2-2588) · As-built vertical miniature tensile bars, alternating XY scan |
| 03 | `sigma_y` | 293.15 K, 1033.15 K | IN625 · LPBF | [curated-public-src:ni-625-fe](https://doi.org/10.3390/ma15196606) · stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool, horizontal |
| 04 | `sigma_uts` | 293.15 K, 1033.15 K | IN625 · LPBF | [curated-public-src:ni-625-fe](https://doi.org/10.3390/ma15196606) · stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool, horizontal |
| 05 | `cp` | 255.15–1366.15 K | IN625 · simulation | **Proxy** · [malmelov-625](https://doi.org/10.3390/met10010058) · Alloy 625 process simulation |
| 06 | `rho` | ambient 293.15–303.15 K | IN625 · wrought | **Proxy** · [special-metals-625](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2) · Solution-treated ¾-inch hot-rolled rod for elastic properties |
| 07 | `E` | 293.15–1273.15 K | IN625 · simulation | **Proxy** · [malmelov-625](https://doi.org/10.3390/met10010058) · Alloy 625 process simulation |
| 08 | `nu` | 294.15–1033.15 K, ambient 293.15–303.15 K | IN625 · wrought | **Proxy** · [special-metals-625](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2) · Solution-treated ¾-inch hot-rolled rod for elastic properties |
| 09 | `alpha_model` | 293.15–1273.15 K | IN625 · simulation | **Proxy** · [malmelov-625](https://doi.org/10.3390/met10010058) · Alloy 625 process simulation |

### How to read the sources

- **01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. Machine-Learning-Based Thermal Conductivity Prediction for Additively Manufactured Alloys
- **02**  Derived · uniaxial tensile · NIST AM Bench 2022, mini-tensile results_TRUE stress strain.xlsx, true Elastic Modulus!D2:D13. Mean slope of the true elastic region for 12 specimens. Temperature recorded as RT only.
- **03**  Measured · reported yield, offset unspecified · Tables 1 and 2, section 2. Effect of Fe and C Contents on the Microstructure and High-Temperature Mechanical Properties of IN625 Alloy Processed by Laser Powder Bed Fusion
- **04**  Measured · Tables 1 and 2, section 2. Effect of Fe and C Contents on the Microstructure and High-Temperature Mechanical Properties of IN625 Alloy Processed by Laser Powder Bed Fusion
- **05, 07, 09**  Model · Malmelöv, Lundbäck and Lindgren (2020), Table 1. Model inputs taken from literature. Heat capacity has a different temperature grid from modulus. Expansion convention unspecified. No fusion heat included. Grade-level model or supplier data without matching AM process or orientation.
- **06, 08**  Typical · Special Metals, INCONEL alloy 625, pp. 2–3, Tables 2–4. Poisson ratio from the dynamic test series, selected printed Celsius coordinates. Density is a general alloy figure without test temperature or product condition. Grade-level model or supplier data without matching AM process or orientation.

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

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `7ccb671e6df1c538`
