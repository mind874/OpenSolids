[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# A6061-RAM2 as-built

<img align="right" width="27%" src="../../docs/assets/materials/aluminum-channels.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 2 properties · 1 source

Horizontal LPBF tensile bars and polished cubes. The paper reports incomplete reaction of the additives. Cube pycnometry supplies an approximate density.

[Python](#use-in-python) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [6061 AM](6061-am.md) · [A6061-RAM2](a6061-ram2.md) · [A6061-RAM2 T6](a6061-ram2-t6.md) · [A6061-RAM2 HIP T62](a6061-ram2-hip-t62.md) · [6061-T6](6061-t6.md) · [6061-T6511](6061-t6511.md)

## Use in Python

Young’s modulus at 298.15 K · **73 GPa** · nominal room value · [S01 · A6061-RAM2 · LPBF](#s01)

```python
import opensolids as osl

alloy = "A6061-RAM2 as-built"
metal = osl.get(alloy)
reading = metal.estimate(
    "E", 298.15, units="GPa"
)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>nominal room value · [S01 · A6061-RAM2 · LPBF](#s01) | 73 GPa |
| **[Density](properties.md#density)** `rho`<br>**Proxy** · nominal room value · [S02 · A6061-RAM2 · LPBF](#s02) | 2707 kg/m³ |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

This profile only has nominal room values. There are no numerical test temperatures to plot.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("E", 298.15, source="rosito-ram2")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `E`<br>ambient 293.15–303.15 K | A6061-RAM2 · LPBF · [rosito-ram2](https://doi.org/10.3390/met13061128)<br>As built, horizontal, Concept Laser Mlab Cusing R |
| <a name="s02"></a>**S02** · `rho`<br>ambient 293.15–303.15 K | **Proxy** · A6061-RAM2 · LPBF · [rosito-ram2](https://doi.org/10.3390/met13061128)<br>As built, polished cubes, Concept Laser Mlab Cusing R, 90 W and 90 J/mm³ |

### How to read the sources

- **S01**  Study · Rosito et al. (2023), §§2.2–2.3, 3.3, Tables 1 and 3, Fig. 4. Tensile test on six horizontal bars at 0.008/s. Reported ±6 GPa, type unspecified. Ambient temperature assumed. Reaction of the powder additions was incomplete. Table 1 lists 635 mm/s. The stated 90 W, 15 µm layers and 100 µm hatch at 90 J/mm³ imply about 667 mm/s via Eq. 1. Scan speed needs confirmation.
- **S02**  Digitized · pycnometry · Rosito et al. (2023), §§2.2–2.3, 3.3, Tables 1 and 3, Fig. 4. Digitized Fig. 4, blue triangle at 90 J/mm³. Approx. 2.707 g/cm³. Reading tolerance 0.001 g/cm³ describes chart precision only. The authors cross-checked with Archimedes measurements but could not establish effective bulk density or porosity. Temperature unstated. The listed scan speed conflicts with Eq. 1. Room estimate from cube pycnometry. Effective bulk density and porosity remain unresolved.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Specimen source, route and pack | Results | Held |
| --- | ---: | ---: |
| [aa-adams](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf) · unknown · `cryogenic` | 20 | 0 |
| [aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf) · unknown · `cryogenic` | 12 | 10 |

```python
import opensolids as osl

tests = osl.observations.bundled()
groups = tests.discover(
    material="Al6061-modified"
)
print(len(groups))
```

[← A6061-RAM2](a6061-ram2.md) · [All materials](README.md) · [A6061-RAM2 T6 →](a6061-ram2-t6.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.6.0 · `86ce0e9ba794da8d`
