[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# AlSi10Mg AM

LPBF thermal measurements, supplier typicals and stress-relieved vertical specimens. Model inputs cover selected gaps.

```python
import opensolids as osl

metal = osl.get("AlSi10Mg AM")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 100 W/(m·K) | nominal room value | 06 · AlSi10Mg · LPBF |
| Specific heat (`cp`) | 740 J/(kg·K) | **Proxy** · linear estimate | 14 · AlSi10Mg · simulation |
| Density (`rho`) | 2696 kg/m³ | nominal room value | 07 · AlSi10Mg · LPBF |
| Young’s modulus (`E`) | 71.86 GPa | nominal room value | 09 · AlSi10Mg · LPBF |
| Poisson’s ratio (`nu`) | 0.33  | **Proxy** · linear estimate | 16 · AlSi10Mg · simulation |
| Expansion input (`alpha_model`) | 21.75 ppm/K | **Proxy** · linear estimate | 17 · AlSi10Mg · simulation |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![AlSi10Mg AM property inputs by temperature, with source numbers](plots/alsi10mg-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="eos-alsi10mg")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 373.15–673.15 K | AlSi10Mg · LPBF | [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) · As fabricated, 100 W, 0.2 m/s, 30 µm layers, direction unknown |
| 02 | `cp` | 373.15–673.15 K | AlSi10Mg · LPBF | [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) · As fabricated, 100 W, 0.2 m/s, 30 µm layers, direction unknown |
| 03 | `diffusivity` | 373.15–673.15 K | AlSi10Mg · LPBF | [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) · As fabricated, 100 W, 0.2 m/s, 30 µm layers, direction unknown |
| 04 | `E` | 20 K | AlSi10Mg · unknown | **Proxy** · [aa-adams](https://doi.org/10.1088/1757-899X/1302/1/012006) · Printed, XY in layer, liquid hydrogen at 20 K |
| 05 | `eps_th` | 77 K from 293 K | AlSi10Mg · unknown | **Proxy** · [aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf) · Printed, xy, liquid nitrogen at 77 K |
| 06 | `k` | ambient 293.15–303.15 K | AlSi10Mg · LPBF | [eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) · EOS AlSi10Mg product data |
| 07 | `rho` | ambient 293.15–303.15 K | AlSi10Mg · LPBF | [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) · 100 W, 0.2 m/s, 30 µm layers |
| 08 | `alpha_mean` | 373.15–573.15 K from 298.15 K | AlSi10Mg · LPBF | [eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) · EOS AlSi10Mg product data |
| 09 | `E` | ambient 293.15–303.15 K | AlSi10Mg · LPBF | [lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf) · Stress relieved, 0° polar from Z |
| 10 | `E` | 398.15–523.15 K | AlSi10Mg · LPBF | [curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386) · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface, 0° polar from Z, azimuth 10° |
| 11 | `sigma_y` | 398.15 K, 523.15 K, 723.15 K | AlSi10Mg · LPBF | [curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386) · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface, 0° polar from Z, azimuth 10° |
| 12 | `sigma_uts` | 398.15 K, 523.15 K, 723.15 K | AlSi10Mg · LPBF | [curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386) · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface, 0° polar from Z, azimuth 10° |
| 13 | `k` | 293.15–673.15 K | AlSi10Mg · simulation | **Proxy** · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309) · AlSi10Mg model for selective laser melting |
| 14 | `cp` | 293.15–673.15 K | AlSi10Mg · simulation | **Proxy** · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309) · AlSi10Mg model for selective laser melting |
| 15 | `E` | 293.15–673.15 K | AlSi10Mg · simulation | **Proxy** · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309) · AlSi10Mg model for selective laser melting |
| 16 | `nu` | 293.15–673.15 K | AlSi10Mg · simulation | **Proxy** · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309) · AlSi10Mg model for selective laser melting |
| 17 | `alpha_model` | 293.15–673.15 K | AlSi10Mg · simulation | **Proxy** · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309) · AlSi10Mg model for selective laser melting |

### How to read the sources

- **01**  Digitized · conductivity from diffusivity cp density · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Fig. 2, setting 7. Digitized heat capacity, diffusivity and derived conductivity using room-temperature density. Reading tolerances are not specimen scatter.
- **02**  Digitized · comparative heat capacity · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Fig. 2, setting 7. Digitized heat capacity, diffusivity and derived conductivity using room-temperature density. Reading tolerances are not specimen scatter.
- **03**  Digitized · laser flash · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Fig. 2, setting 7. Digitized heat capacity, diffusivity and derived conductivity using room-temperature density. Reading tolerances are not specimen scatter.
- **04**  Measured · uniaxial tensile · Adams, Rinauro and Leachman (2024), Tables 1 and 4, XY. Mean of five tensile slopes. The authors used a modified ASTM D638 type V geometry. No interpolation to warmer tests or transfer to the perpendicular direction. An in-layer or xy result from printed metal with unspecified process and treatment.
- **05**  Measured · axial dilatometry · Thermal conductivity measurements for additively manufactured AlSi10Mg and Al6061-RAM2 Aluminum composites at cryogenic temperatures. Shenton, Reising and Leachman (2024), Table 2. Axial contraction relative to 293 K. The z result has its own record. The related conductivity fits remain on hold. An in-layer or xy result from printed metal with unspecified process and treatment.
- **06, 08**  Typical · EOS Aluminium AlSi10Mg, thermal conductivity and coefficient of thermal expansion tables. Conductivity is the vertical as-manufactured typical without a test temperature. Expansion uses ASTM E228 intervals starting at 25 °C. Treatment for expansion is unspecified.
- **07**  Measured · helium pycnometry · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Table 3, setting 7. RT helium pycnometry. Open porosity may affect the result.
- **09**  Measured · uniaxial tensile · High-Temperature Mechanical Properties of Stress-Relieved AlSi10Mg Produced via Laser Powder Bed Fusion Additive Manufacturing. Reported room-temperature tensile modulus. The test label supplies no absolute temperature.
- **10, 12**  Measured · Table A2 and section 2. High-Temperature Mechanical Properties of Stress-Relieved AlSi10Mg Produced via Laser Powder Bed Fusion Additive Manufacturing
- **11**  Measured · reported yield, offset unspecified · Table A2 and section 2. High-Temperature Mechanical Properties of Stress-Relieved AlSi10Mg Produced via Laser Powder Bed Fusion Additive Manufacturing
- **13, 14, 15, 17**  Model · Wu et al. (2022), Tables 2–3. Finite-element inputs. The static model uses one Poisson ratio throughout the table. No direction or test specimen is established. Expansion convention unspecified. Numerical input for an SLM model. The selected printed condition has no matching value.
- **16**  Constant model · Wu et al. (2022), Tables 2–3. Finite-element inputs. The static model uses one Poisson ratio throughout the table. No direction or test specimen is established. Expansion convention unspecified. Numerical input for an SLM model. The selected printed condition has no matching value.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Reference ID | Process | Condition | Properties |
| --- | --- | --- | --- |
| `alsi10mg-lpbf-sr-0deg` | LPBF | stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 0° polar from Z, azimuth 10° | E, sigma_uts, sigma_y |
| `alsi10mg-lpbf-sr-45deg` | LPBF | stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 45° polar from Z, azimuth 10° | E, sigma_uts, sigma_y |
| `alsi10mg-lpbf-sr-90deg` | LPBF | stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 90° polar from Z, azimuth 10° | E, sigma_uts, sigma_y |

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf) | LPBF | `experimental` | 16 | 1 |
| [dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF | `reversals` | 72 | 0 |
| [as-di](https://www.confer.cz/metal/2022/download/4433-evaluation-of-high-temperature-tensile-properties-of-heat-treated-alsi10mg-alloy-produced-by-laser-based-powder-bed-fusion.pdf) | LPBF | `tensile` | 6 | 0 |
| [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF | `thermal` | 105 | 16 |
| [aa-adams](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf) | unknown | `cryogenic` | 20 | 0 |
| [aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf) | unknown | `cryogenic` | 12 | 10 |

```python
import opensolids as osl
print(osl.describe("alsi10mg-lpbf-sr-0deg")["properties"].keys())
groups = osl.observations.bundled().discover(material="AlSi10Mg")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `1e60c1e7e712b07c`
