[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# AlSi10Mg AM

<img align="right" width="27%" src="../../docs/assets/materials/aluminum-cells.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 11 properties · 7 sources

LPBF thermal measurements, supplier typicals and stress-relieved vertical specimens. Model inputs cover selected gaps.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Example**  [Compare build orientations](../../examples/plots.md#alsi10mg-yield-strength)

## Use in Python

Thermal conductivity at 298.15 K · **100 W/(m·K)** · nominal room value · [S06 · AlSi10Mg · LPBF](#s06)

```python
import opensolids as osl

metal = osl.get("AlSi10Mg AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>nominal room value · [S06 · AlSi10Mg · LPBF](#s06) | 100 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · model input · linear estimate · [S14 · AlSi10Mg · simulation](#s14) | 740 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>nominal room value · [S07 · AlSi10Mg · LPBF](#s07) | 2696 kg/m³ |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>nominal room value · [S09 · AlSi10Mg · LPBF](#s09) | 71.86 GPa |
| **[Poisson’s ratio](properties.md#poissons-ratio)** `nu`<br>**Proxy** · model input · linear estimate · [S16 · AlSi10Mg · simulation](#s16) | 0.33 |
| **[Expansion input](properties.md#expansion-input)** `alpha_model`<br>**Proxy** · model input · linear estimate · [S17 · AlSi10Mg · simulation](#s17) | 21.75 ppm/K |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![AlSi10Mg AM property inputs by temperature, with source numbers](plots/alsi10mg-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="eos-alsi10mg")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>373.15–673.15 K | AlSi10Mg · LPBF · [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf)<br>As fabricated, 100 W, 0.2 m/s, 30 µm layers, direction unknown |
| <a name="s02"></a>**S02** · `cp`<br>373.15–673.15 K | AlSi10Mg · LPBF · [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf)<br>As fabricated, 100 W, 0.2 m/s, 30 µm layers, direction unknown |
| <a name="s03"></a>**S03** · `diffusivity`<br>373.15–673.15 K | AlSi10Mg · LPBF · [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf)<br>As fabricated, 100 W, 0.2 m/s, 30 µm layers, direction unknown |
| <a name="s04"></a>**S04** · `E`<br>20 K | **Proxy** · AlSi10Mg · unknown · [aa-adams](https://doi.org/10.1088/1757-899X/1302/1/012006)<br>Printed, XY in layer, liquid hydrogen at 20 K |
| <a name="s05"></a>**S05** · `eps_th`<br>77 K from 293 K | **Proxy** · AlSi10Mg · unknown · [aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf)<br>Printed, xy, liquid nitrogen at 77 K |
| <a name="s06"></a>**S06** · `k`<br>ambient 293.15–303.15 K | AlSi10Mg · LPBF · [eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf)<br>EOS AlSi10Mg product data |
| <a name="s07"></a>**S07** · `rho`<br>ambient 293.15–303.15 K | AlSi10Mg · LPBF · [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf)<br>100 W, 0.2 m/s, 30 µm layers |
| <a name="s08"></a>**S08** · `alpha_mean`<br>373.15–573.15 K from 298.15 K | AlSi10Mg · LPBF · [eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf)<br>EOS AlSi10Mg product data |
| <a name="s09"></a>**S09** · `E`<br>ambient 293.15–303.15 K | AlSi10Mg · LPBF · [lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf)<br>Stress relieved, 0° polar from Z |
| <a name="s10"></a>**S10** · `E`<br>398.15–523.15 K | AlSi10Mg · LPBF · [curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386)<br>stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface, 0° polar from Z, azimuth 10° |
| <a name="s11"></a>**S11** · `sigma_y`<br>398.15 K, 523.15 K, 723.15 K | AlSi10Mg · LPBF · [curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386)<br>stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface, 0° polar from Z, azimuth 10° |
| <a name="s12"></a>**S12** · `sigma_uts`<br>398.15 K, 523.15 K, 723.15 K | AlSi10Mg · LPBF · [curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386)<br>stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface, 0° polar from Z, azimuth 10° |
| <a name="s13"></a>**S13** · `k`<br>293.15–673.15 K | **Proxy** · AlSi10Mg · simulation · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309)<br>AlSi10Mg model for selective laser melting |
| <a name="s14"></a>**S14** · `cp`<br>293.15–673.15 K | **Proxy** · AlSi10Mg · simulation · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309)<br>AlSi10Mg model for selective laser melting |
| <a name="s15"></a>**S15** · `E`<br>293.15–673.15 K | **Proxy** · AlSi10Mg · simulation · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309)<br>AlSi10Mg model for selective laser melting |
| <a name="s16"></a>**S16** · `nu`<br>293.15–673.15 K | **Proxy** · AlSi10Mg · simulation · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309)<br>AlSi10Mg model for selective laser melting |
| <a name="s17"></a>**S17** · `alpha_model`<br>293.15–673.15 K | **Proxy** · AlSi10Mg · simulation · [wu-alsi10mg](https://doi.org/10.3390/cryst12091309)<br>AlSi10Mg model for selective laser melting |

### How to read the sources

- **S01**  Digitized · conductivity from diffusivity cp density · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Fig. 2, setting 7. Digitized heat capacity, diffusivity and derived conductivity using room-temperature density. Reading tolerances are not specimen scatter.
- **S02**  Digitized · comparative heat capacity · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Fig. 2, setting 7. Digitized heat capacity, diffusivity and derived conductivity using room-temperature density. Reading tolerances are not specimen scatter.
- **S03**  Digitized · laser flash · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Fig. 2, setting 7. Digitized heat capacity, diffusivity and derived conductivity using room-temperature density. Reading tolerances are not specimen scatter.
- **S04**  Measured · uniaxial tensile · Adams, Rinauro and Leachman (2024), Tables 1 and 4, XY. Mean of five tensile slopes. The authors used a modified ASTM D638 type V geometry. No interpolation to warmer tests or transfer to the perpendicular direction. An in-layer or xy result from printed metal with unspecified process and treatment.
- **S05**  Measured · axial dilatometry · Thermal conductivity measurements for additively manufactured AlSi10Mg and Al6061-RAM2 Aluminum composites at cryogenic temperatures. Shenton, Reising and Leachman (2024), Table 2. Axial contraction relative to 293 K. The z result has its own record. The related conductivity fits remain on hold. An in-layer or xy result from printed metal with unspecified process and treatment.
- **S06, S08**  Typical · EOS Aluminium AlSi10Mg, thermal conductivity and coefficient of thermal expansion tables. Conductivity is the vertical as-manufactured typical without a test temperature. Expansion uses ASTM E228 intervals starting at 25 °C. Treatment for expansion is unspecified.
- **S07**  Measured · helium pycnometry · Thermophysical Properties of Laser Powder Bed Fused Ti-6Al-4V and AlSi10Mg Alloys Made with Varying Laser Parameters. Akwaboa et al., Table 3, setting 7. RT helium pycnometry. Open porosity may affect the result.
- **S09**  Measured · uniaxial tensile · High-Temperature Mechanical Properties of Stress-Relieved AlSi10Mg Produced via Laser Powder Bed Fusion Additive Manufacturing. Reported room-temperature tensile modulus. The test label supplies no absolute temperature.
- **S10, S12**  Measured · Table A2 and section 2. High-Temperature Mechanical Properties of Stress-Relieved AlSi10Mg Produced via Laser Powder Bed Fusion Additive Manufacturing
- **S11**  Measured · reported yield, offset unspecified · Table A2 and section 2. High-Temperature Mechanical Properties of Stress-Relieved AlSi10Mg Produced via Laser Powder Bed Fusion Additive Manufacturing
- **S13, S14, S15, S17**  Model · Wu et al. (2022), Tables 2–3. Finite-element inputs. The static model uses one Poisson ratio throughout the table. No direction or test specimen is established. Expansion convention unspecified. Numerical input for an SLM model. The selected printed condition has no matching value.
- **S16**  Constant model · Wu et al. (2022), Tables 2–3. Finite-element inputs. The static model uses one Poisson ratio throughout the table. No direction or test specimen is established. Expansion convention unspecified. Numerical input for an SLM model. The selected printed condition has no matching value.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [alsi10mg-lpbf-sr-0deg](../material_sources.md#record-alsi10mg-lpbf-sr-0deg)<br>E, sigma_uts, sigma_y | **LPBF** · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 0° polar from Z, azimuth 10° |
| [alsi10mg-lpbf-sr-45deg](../material_sources.md#record-alsi10mg-lpbf-sr-45deg)<br>E, sigma_uts, sigma_y | **LPBF** · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 45° polar from Z, azimuth 10° |
| [alsi10mg-lpbf-sr-90deg](../material_sources.md#record-alsi10mg-lpbf-sr-90deg)<br>E, sigma_uts, sigma_y | **LPBF** · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 90° polar from Z, azimuth 10° |

| Specimen source, route and pack | Results |
| --- | ---: |
| [lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf) · LPBF · `experimental` | 16 (1 held) |
| [dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) · LPBF · `reversals` | 72 (0 held) |
| [as-di](https://www.confer.cz/metal/2022/download/4433-evaluation-of-high-temperature-tensile-properties-of-heat-treated-alsi10mg-alloy-produced-by-laser-based-powder-bed-fusion.pdf) · LPBF · `tensile` | 6 (0 held) |
| [lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) · LPBF · `thermal` | 105 (16 held) |
| [aa-adams](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf) · unknown · `cryogenic` | 20 (0 held) |
| [aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf) · unknown · `cryogenic` | 12 (10 held) |

```python
import opensolids as osl

record = "alsi10mg-lpbf-sr-0deg"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="AlSi10Mg"
)
print(len(groups))
```

[← GRCop-42 AM](grcop-42-am.md) · [All materials](README.md) · [SS316L AM →](ss316l-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `3dfb8ae285f88328`
