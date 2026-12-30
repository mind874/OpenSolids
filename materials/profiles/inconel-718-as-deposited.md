[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# Inconel 718 as-deposited

A single LPBF study. Heat capacity, density, diffusivity and conductivity from 50 to 900 °C.

**Related profiles**  [Inconel 718 AM](inconel-718-am.md) · [Inconel 718](inconel-718.md)

```python
import opensolids as osl

metal = osl.get("Inconel 718 as-deposited")
print(metal.at(323.15))
print(metal.estimate("k", 323.15).source)
```

## Estimates at 50 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 11.666 W/(m·K) | source point | 01 · IN718 · LPBF |
| Specific heat (`cp`) | 462.35 J/(kg·K) | source point | 02 · IN718 · LPBF |
| Density (`rho`) | 8200 kg/m³ | source point | 03 · IN718 · LPBF |
| Thermal diffusivity (`diffusivity`) | 3.077 mm²/s | source point | 04 · IN718 · LPBF |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![Inconel 718 as-deposited property inputs by temperature, with source numbers](plots/inconel-718-as-deposited.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 323.15, source="curated-public-src:ni-718-thermal")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |
| 02 | `cp` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |
| 03 | `rho` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |
| 04 | `diffusivity` | 323.15–1173.15 K | IN718 · LPBF | [curated-public-src:ni-718-thermal](https://doi.org/10.3390/app15031372) · as-deposited |

### How to read the sources

- **01**  Derived · reported product of diffusivity, mass-specific heat and density · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.
- **02, 03, 04**  Measured · Table A1, sections 2.1 and 3.1. As-deposited study with separate specimens per method. The disputed 1000 °C row is excluded.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `in718-waam-horizontal` | DED | wire arc deposited wall, no post-treatment reported · horizontal | sigma_uts, sigma_y |
| `in718-waam-vertical` | DED | wire arc deposited wall, no post-treatment reported · vertical | sigma_uts, sigma_y |
| `in718-lpbf-ab-pht1` | LPBF | LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-ab-pht2` | LPBF | LPBF as-built surface, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-ab-pht3` | LPBF | LPBF as-built surface, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-bhandari` | LPBF | stress relief 1066 °C 90 min, HIP, solution 1066 °C 1 h, quench, age 760 °C 10 h, cool to 649 °C to total 20 h | k |
| `in718-lpbf-hybrid-pht1` | LPBF | in-envelope micro-milled every 10 layers, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-hybrid-pht2` | LPBF | in-envelope micro-milled every 10 layers, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-hybrid-pht3` | LPBF | in-envelope micro-milled every 10 layers, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-pm-pht1` | LPBF | post-machined outside process envelope, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-pm-pht2` | LPBF | post-machined outside process envelope, solution 1065 °C 1 h, air cool, 760 °C 10 h, furnace cool to 650 °C for 8 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-pm-pht3` | LPBF | post-machined outside process envelope, solution 1020 °C 15 min, water quench, 720 °C 24 h, air cool · vertical | sigma_uts, sigma_y |
| `in718-lpbf-as-deposited` | LPBF | as-deposited | cp, diffusivity, k, rho |
| `in718-nist` | unspecified | Unspecified | eps_th, k |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [dur-palleda](https://mdpi-res.com/d_attachment/metals/metals-12-00446/article_deploy/metals-12-00446.pdf) | EB-PBF | `creep` | 15 | 1 |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) | LPBF | `bam-pilot` | 132 | 0 |
| [nl-kafka-log](https://data.nist.gov/od/ds/ark:/88434/mds2-3044/fatigue_data/RBF_Results_30um.xlsx) | LPBF | `bending` | 54 | 1 |
| [dur-borges](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf) | LPBF | `creep` | 21 | 6 |
| [ni-718-surface](https://mdpi-res.com/d_attachment/jmmp/jmmp-08-00297/article_deploy/jmmp-08-00297-v3.pdf?version=1735096982) | LPBF | `experimental` | 12 | 0 |
| [ns-718-sonntag](https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/adem.202302122) | LPBF | `tensile` | 20 | 0 |
| [el-bam-in718](https://zenodo.org/records/14617176/files/IN718_final.xlsx?download=1) | wrought | `bam-pilot` | 88 | 0 |

```python
import opensolids as osl
print(osl.describe("in718-waam-horizontal")["properties"].keys())
groups = osl.observations.bundled().discover(material="IN718")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `ddbf4386f5aa8de8`
