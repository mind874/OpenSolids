[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# A6061-RAM2 as-built

Horizontal LPBF tensile bars and polished cubes. The paper reports incomplete reaction of the additives. Cube pycnometry supplies an approximate density.

**Related profiles**  [6061 AM](6061-am.md) · [A6061-RAM2](a6061-ram2.md) · [A6061-RAM2 T6](a6061-ram2-t6.md) · [A6061-RAM2 HIP T62](a6061-ram2-hip-t62.md) · [6061-T6](6061-t6.md) · [6061-T6511](6061-t6511.md)

```python
import opensolids as osl

metal = osl.get("A6061-RAM2 as-built")
print(metal.at(298.15))
print(metal.estimate("E", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Young’s modulus (`E`) | 73 GPa | nominal room value | 01 · A6061-RAM2 · LPBF |
| Density (`rho`) | 2707 kg/m³ | **Proxy** · nominal room value | 02 · A6061-RAM2 · LPBF |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("E", 298.15, source="rosito-ram2")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `E` | ambient 293.15–303.15 K | A6061-RAM2 · LPBF | [rosito-ram2](https://doi.org/10.3390/met13061128) · As built, horizontal, Concept Laser Mlab Cusing R |
| 02 | `rho` | ambient 293.15–303.15 K | A6061-RAM2 · LPBF | **Proxy** · [rosito-ram2](https://doi.org/10.3390/met13061128) · As built, polished cubes, Concept Laser Mlab Cusing R, 90 W and 90 J/mm³ |

### How to read the sources

- **01**  Study · Rosito et al. (2023), §§2.2–2.3, 3.3, Tables 1 and 3, Fig. 4. Tensile test on six horizontal bars at 0.008/s. Reported ±6 GPa, type unspecified. Ambient temperature assumed. Reaction of the powder additions was incomplete. Table 1 lists 635 mm/s. The stated 90 W, 15 µm layers and 100 µm hatch at 90 J/mm³ imply about 667 mm/s via Eq. 1. Scan speed needs confirmation.
- **02**  Digitized · pycnometry · Rosito et al. (2023), §§2.2–2.3, 3.3, Tables 1 and 3, Fig. 4. Digitized Fig. 4, blue triangle at 90 J/mm³. Approx. 2.707 g/cm³. Reading tolerance 0.001 g/cm³ describes chart precision only. The authors cross-checked with Archimedes measurements but could not establish effective bulk density or porosity. Temperature unstated. The listed scan speed conflicts with Eq. 1. Room estimate from cube pycnometry. Effective bulk density and porosity remain unresolved.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

| Specimen source | Route | Pack | Results | Held |
| --- | --- | --- | ---: | ---: |
| [aa-adams](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf) | unknown | `cryogenic` | 20 | 0 |
| [aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf) | unknown | `cryogenic` | 12 | 10 |

```python
import opensolids as osl
groups = osl.observations.bundled().discover(material="Al6061-modified")
print(len(groups))
```

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `86ce0e9ba794da8d`
