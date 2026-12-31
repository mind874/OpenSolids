[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# A6061-RAM2 HIP T62

<img align="right" width="27%" src="../../docs/assets/materials/aluminum-channels.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 3 properties · 1 source

One M290 specimen. Thermal estimates from 25 to 180 °C, with the original nine temperatures preserved.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [6061 AM](6061-am.md) · [A6061-RAM2](a6061-ram2.md) · [A6061-RAM2 as-built](a6061-ram2-as-built.md) · [A6061-RAM2 T6](a6061-ram2-t6.md) · [6061-T6](6061-t6.md) · [6061-T6511](6061-t6511.md)

## Use in Python

Thermal conductivity at 298.15 K · **188 W/(m·K)** · source point · [S01 · A6061-RAM2 · LPBF](#s01)

```python
import opensolids as osl

alloy = "A6061-RAM2 HIP T62"
metal = osl.get(alloy)
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S01 · A6061-RAM2 · LPBF](#s01) | 188 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>source point · [S02 · A6061-RAM2 · LPBF](#s02) | 1050 J/(kg·K) |
| **[Thermal diffusivity](properties.md#thermal-diffusivity)** `diffusivity`<br>source point · [S03 · A6061-RAM2 · LPBF](#s03) | 66.2 mm²/s |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![A6061-RAM2 HIP T62 property inputs by temperature, with source numbers](plots/a6061-ram2-hip-t62.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="wsu-ram2-t62")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>298.15–453.15 K | A6061-RAM2 · LPBF · [wsu-ram2-t62](https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21)<br>EOS M290, HIP + T62, one specimen |
| <a name="s02"></a>**S02** · `cp`<br>298.15–453.15 K | A6061-RAM2 · LPBF · [wsu-ram2-t62](https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21)<br>EOS M290, HIP + T62, one specimen |
| <a name="s03"></a>**S03** · `diffusivity`<br>298.15–453.15 K | A6061-RAM2 · LPBF · [wsu-ram2-t62](https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21)<br>EOS M290, HIP + T62, one specimen |

### How to read the sources

- **S01, S02, S03**  Secondary · Washington State University, HuLC 2025, Appendix B, p. 21, Table 1 reproducing Elementum 3D Table 11.1. Supplier data reported through a secondary source. DSC heat capacity, laser-flash diffusivity and calculated conductivity. Direction, density and uncertainty are unavailable. Keep the reported conductivity independent of any assumed density.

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

[← A6061-RAM2 T6](a6061-ram2-t6.md) · [All materials](README.md) · [GRCop-42 AM →](grcop-42-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.6.0 · `0323eaf38728ea52`
