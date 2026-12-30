# Material library

Open a material to see its temperature plots, original sources and Python examples. The surface illustrations help you navigate. They do not identify tested specimens.

[Quickstart](../../README.md) · [Profile conventions](../../docs/profiles.md) · [JSON](../profiles.json) · [Offline explorer](../explorer.html)

## Additive manufacturing

| [![Open CuCrZr AM plots and sources](../../docs/assets/materials/copper-fins.jpg)](cucrzr-am.md)<br>**[CuCrZr AM](cucrzr-am.md)** | [![Open Inconel 718 AM plots and sources](../../docs/assets/materials/nickel-lattice.jpg)](inconel-718-am.md)<br>**[Inconel 718 AM](inconel-718-am.md)** | [![Open 6061 AM plots and sources](../../docs/assets/materials/aluminum-waves.jpg)](6061-am.md)<br>**[6061 AM](6061-am.md)** |
| :--- | :--- | :--- |
| [![Open A6061-RAM2 plots and sources](../../docs/assets/materials/aluminum-channels.jpg)](a6061-ram2.md)<br>**[A6061-RAM2](a6061-ram2.md)** | [![Open GRCop-42 AM plots and sources](../../docs/assets/materials/copper-wall.jpg)](grcop-42-am.md)<br>**[GRCop-42 AM](grcop-42-am.md)** | [![Open AlSi10Mg AM plots and sources](../../docs/assets/materials/aluminum-cells.jpg)](alsi10mg-am.md)<br>**[AlSi10Mg AM](alsi10mg-am.md)** |
| [![Open SS316L AM plots and sources](../../docs/assets/materials/steel-struts.jpg)](ss316l-am.md)<br>**[SS316L AM](ss316l-am.md)** | [![Open Inconel 625 AM plots and sources](../../docs/assets/materials/nickel-turning.jpg)](inconel-625-am.md)<br>**[Inconel 625 AM](inconel-625-am.md)** | [![Open GRCop-84 AM plots and sources](../../docs/assets/materials/copper-gyroid.jpg)](grcop-84-am.md)<br>**[GRCop-84 AM](grcop-84-am.md)** |

**Single-condition profiles**  [A6061-RAM2 as-built](a6061-ram2-as-built.md) · [A6061-RAM2 T6](a6061-ram2-t6.md) · [A6061-RAM2 HIP T62](a6061-ram2-hip-t62.md) · [Inconel 718 as-deposited](inconel-718-as-deposited.md)

## Stock and machined

| [![Open 6061-T6 plots and sources](../../docs/assets/materials/milled.jpg)](6061-t6.md)<br>**[6061-T6](6061-t6.md)** | [![Open 6061-T6511 plots and sources](../../docs/assets/materials/extrusion.jpg)](6061-t6511.md)<br>**[6061-T6511](6061-t6511.md)** | [![Open C11000 plots and sources](../../docs/assets/materials/turned-copper.jpg)](c11000.md)<br>**[C11000](c11000.md)** |
| :--- | :--- | :--- |
| [![Open C10100 plots and sources](../../docs/assets/materials/copper-rods.jpg)](c10100.md)<br>**[C10100](c10100.md)** | [![Open SS316 plots and sources](../../docs/assets/materials/ground-steel.jpg)](ss316.md)<br>**[SS316](ss316.md)** | [![Open SS316L plots and sources](../../docs/assets/materials/steel-coil.jpg)](ss316l.md)<br>**[SS316L](ss316l.md)** |
| [![Open CuCrZr plots and sources](../../docs/assets/materials/milled-copper.jpg)](cucrzr.md)<br>**[CuCrZr](cucrzr.md)** | [![Open Inconel 718 plots and sources](../../docs/assets/materials/turned-nickel.jpg)](inconel-718.md)<br>**[Inconel 718](inconel-718.md)** | [![Open Inconel 625 plots and sources](../../docs/assets/materials/nickel-bars.jpg)](inconel-625.md)<br>**[Inconel 625](inconel-625.md)** |

## More metals with exact records

These materials have individual tests or equations. Open a link for the exact temperatures and units. Use `osl.search` to choose a condition.

| Material | Processes | Properties |
| --- | --- | --- |
| [15-5, H1150](../material_sources.md#15-5-h1150) | LP-DED | k |
| [17-4, H1150](../material_sources.md#17-4-h1150) | LP-DED | k |
| [Hastelloy X](../material_sources.md#hastelloy-x) | LP-DED, LPBF, wrought | k |
| [Haynes 230](../material_sources.md#haynes-230) | LP-DED, LPBF, wrought | k |
| [Haynes 282](../material_sources.md#haynes-282) | LPBF | k |
| [IN939](../material_sources.md#in939) | LPBF | k |
| [JBK-75](../material_sources.md#jbk-75) | LP-DED | k |
| [NASA HR-1](../material_sources.md#nasa-hr-1) | LP-DED | k |
| [OFHC](../material_sources.md#ofhc) | unspecified | alpha, cp, k |
| [SS304](../material_sources.md#ss304) | unspecified | E, cp, eps_th, k |

```python
import opensolids as osl

for match in osl.search("Haynes 230", route="LPBF"):
    print(match.id, osl.describe(match.id)["properties"].keys())
```

## Exact lookups

Use [the reference index](../material_sources.md) to look up an individual condition. The [observation guide](../../docs/observations.md) covers individual specimens, uncertainty and review holds. The [priority matrix](../priority_coverage.csv) counts only the separate reference and observation records.
