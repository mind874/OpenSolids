[All materials](README.md) / Additive manufacturing · [Python guide](../../docs/profiles.md) · [Machine index](../profiles.json)

# A6061-RAM2 HIP T62

One M290 specimen. Thermal estimates from 25 to 180 °C, with the original nine temperatures preserved.

**Related profiles**  [6061 AM](6061-am.md) · [A6061-RAM2](a6061-ram2.md) · [A6061-RAM2 as-built](a6061-ram2-as-built.md) · [A6061-RAM2 T6](a6061-ram2-t6.md) · [6061-T6](6061-t6.md) · [6061-T6511](6061-t6511.md)

```python
import opensolids as osl

metal = osl.get("A6061-RAM2 HIP T62")
print(metal.at(298.15))
print(metal.estimate("k", 298.15).source)
```

## Estimates at 25 °C

| Property | Value | Basis | Source |
| --- | ---: | --- | --- |
| Thermal conductivity (`k`) | 188 W/(m·K) | source point | 01 · A6061-RAM2 · LPBF |
| Specific heat (`cp`) | 1050 J/(kg·K) | source point | 02 · A6061-RAM2 · LPBF |
| Thermal diffusivity (`diffusivity`) | 66.2 mm²/s | source point | 03 · A6061-RAM2 · LPBF |

The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![A6061-RAM2 HIP T62 property inputs by temperature, with source numbers](plots/a6061-ram2-hip-t62.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use an ID in the last column to keep one dataset, for example `metal.estimate("k", 298.15, source="wsu-ram2-t62")`. Outside its support the call raises `NoEstimateError`.

| No. | Key | Support | Material and process | Source and condition |
| ---: | --- | --- | --- | --- |
| 01 | `k` | 298.15–453.15 K | A6061-RAM2 · LPBF | [wsu-ram2-t62](https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21) · EOS M290, HIP + T62, one specimen |
| 02 | `cp` | 298.15–453.15 K | A6061-RAM2 · LPBF | [wsu-ram2-t62](https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21) · EOS M290, HIP + T62, one specimen |
| 03 | `diffusivity` | 298.15–453.15 K | A6061-RAM2 · LPBF | [wsu-ram2-t62](https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21) · EOS M290, HIP + T62, one specimen |

### How to read the sources

- **01, 02, 03**  Secondary · Washington State University, HuLC 2025, Appendix B, p. 21, Table 1 reproducing Elementum 3D Table 11.1. Supplier data reported through a secondary source. DSC heat capacity, laser-flash diffusivity and calculated conductivity. Direction, density and uncertainty are unavailable. Keep the reported conductivity independent of any assumed density.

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

[Browse all materials](README.md) · [Source notices](../../NOTICE.md) · OpenSolids 0.5.0 · `0323eaf38728ea52`
