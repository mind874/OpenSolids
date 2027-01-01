[![OpenSolids · Materials field guide](../../docs/assets/brand/opensolids.svg)](../../README.md)

# Material library

[Additive](#additive-manufacturing) · [Conventional](#conventional) · [By property](properties.md) · [More metals](#more-metals-with-exact-records) · [Exact records](../material_sources.md)

Pick a metal to get a Python example, or choose a treatment under its name. The counts link to plots and sources. [Install OpenSolids](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Worked plots](../../examples/plots.md)

These are preliminary estimates. **Proxy** marks a borrowed input. The [surface illustrations](../../docs/assets/materials/README.md) are for navigation only.

## Additive manufacturing

| [![Open CuCrZr AM plots and sources](../../docs/assets/materials/copper-fins.jpg)](cucrzr-am.md) | [![Open Inconel 718 AM plots and sources](../../docs/assets/materials/nickel-lattice.jpg)](inconel-718-am.md) | [![Open 6061 AM plots and sources](../../docs/assets/materials/aluminum-waves.jpg)](6061-am.md) |
| :---: | :---: | :---: |
| **[CuCrZr AM](cucrzr-am.md)**<br>[10 plots](cucrzr-am.md#temperature-plots) · [7 sources](cucrzr-am.md#sources-and-conditions)<br>[as-built](cucrzr-as-built.md) · [direct aged](cucrzr-direct-aged.md) · [solution annealed](cucrzr-solution-annealed.md) · [solution + aged](cucrzr-solution-aged.md) | **[Inconel 718 AM](inconel-718-am.md)**<br>[12 plots](inconel-718-am.md#temperature-plots) · [16 sources](inconel-718-am.md#sources-and-conditions)<br>[as-deposited](inconel-718-as-deposited.md) · [LPBF aged](inconel-718-lpbf-aged.md) | **[6061 AM](6061-am.md)**<br>[8 plots](6061-am.md#temperature-plots) · [5 sources](6061-am.md#sources-and-conditions) |
| [![Open A6061-RAM2 plots and sources](../../docs/assets/materials/aluminum-channels.jpg)](a6061-ram2.md) | [![Open GRCop-42 AM plots and sources](../../docs/assets/materials/copper-wall.jpg)](grcop-42-am.md) | [![Open AlSi10Mg AM plots and sources](../../docs/assets/materials/aluminum-cells.jpg)](alsi10mg-am.md) |
| **[A6061-RAM2](a6061-ram2.md)**<br>[5 plots](a6061-ram2.md#temperature-plots) · [5 sources](a6061-ram2.md#sources-and-conditions)<br>[as-built](a6061-ram2-as-built.md) · [T6](a6061-ram2-t6.md) · [HIP T62](a6061-ram2-hip-t62.md) | **[GRCop-42 AM](grcop-42-am.md)**<br>[9 plots](grcop-42-am.md#temperature-plots) · [6 sources](grcop-42-am.md#sources-and-conditions) | **[AlSi10Mg AM](alsi10mg-am.md)**<br>[10 plots](alsi10mg-am.md#temperature-plots) · [7 sources](alsi10mg-am.md#sources-and-conditions) |
| [![Open SS316L AM plots and sources](../../docs/assets/materials/steel-struts.jpg)](ss316l-am.md) | [![Open Inconel 625 AM plots and sources](../../docs/assets/materials/nickel-turning.jpg)](inconel-625-am.md) | [![Open GRCop-84 AM plots and sources](../../docs/assets/materials/copper-gyroid.jpg)](grcop-84-am.md) |
| **[SS316L AM](ss316l-am.md)**<br>[11 plots](ss316l-am.md#temperature-plots) · [8 sources](ss316l-am.md#sources-and-conditions) | **[Inconel 625 AM](inconel-625-am.md)**<br>[7 plots](inconel-625-am.md#temperature-plots) · [5 sources](inconel-625-am.md#sources-and-conditions) | **[GRCop-84 AM](grcop-84-am.md)**<br>[6 plots](grcop-84-am.md#temperature-plots) · [7 sources](grcop-84-am.md#sources-and-conditions) |

[↑ Material library](#material-library) · [Compare properties](properties.md) · [Coverage by alloy](../../docs/coverage.md)

<a name="stock-and-machined"></a>

## Conventional

Use `osl.profiles(process="conventional")`. This group includes wrought products, alloy models and records without a stated route. Check each source for the actual manufacturing history. [How to filter](../../docs/profiles.md#pick-the-level-of-detail)

| [![Open 6061-T6 plots and sources](../../docs/assets/materials/milled.jpg)](6061-t6.md) | [![Open 6061-T6511 plots and sources](../../docs/assets/materials/extrusion.jpg)](6061-t6511.md) | [![Open C11000 plots and sources](../../docs/assets/materials/turned-copper.jpg)](c11000.md) |
| :---: | :---: | :---: |
| **[6061-T6](6061-t6.md)**<br>[8 plots](6061-t6.md#temperature-plots) · [4 sources](6061-t6.md#sources-and-conditions) | **[6061-T6511](6061-t6511.md)**<br>[6 plots](6061-t6511.md#temperature-plots) · [3 sources](6061-t6511.md#sources-and-conditions) | **[C11000](c11000.md)**<br>[7 plots](c11000.md#temperature-plots) · [2 sources](c11000.md#sources-and-conditions) |
| [![Open C10100 plots and sources](../../docs/assets/materials/copper-rods.jpg)](c10100.md) | [![Open SS316 plots and sources](../../docs/assets/materials/ground-steel.jpg)](ss316.md) | [![Open SS316L plots and sources](../../docs/assets/materials/steel-coil.jpg)](ss316l.md) |
| **[C10100](c10100.md)**<br>[6 plots](c10100.md#temperature-plots) · [4 sources](c10100.md#sources-and-conditions) | **[SS316](ss316.md)**<br>[7 plots](ss316.md#temperature-plots) · [7 sources](ss316.md#sources-and-conditions) | **[SS316L](ss316l.md)**<br>[8 plots](ss316l.md#temperature-plots) · [6 sources](ss316l.md#sources-and-conditions) |
| [![Open CuCrZr plots and sources](../../docs/assets/materials/milled-copper.jpg)](cucrzr.md) | [![Open Inconel 718 plots and sources](../../docs/assets/materials/turned-nickel.jpg)](inconel-718.md) | [![Open Inconel 625 plots and sources](../../docs/assets/materials/nickel-bars.jpg)](inconel-625.md) |
| **[CuCrZr](cucrzr.md)**<br>[9 plots](cucrzr.md#temperature-plots) · [5 sources](cucrzr.md#sources-and-conditions) | **[Inconel 718](inconel-718.md)**<br>[11 plots](inconel-718.md#temperature-plots) · [12 sources](inconel-718.md#sources-and-conditions) | **[Inconel 625](inconel-625.md)**<br>[5 plots](inconel-625.md#temperature-plots) · [3 sources](inconel-625.md#sources-and-conditions) |

[↑ Material library](#material-library) · [Compare properties](properties.md) · [Coverage by alloy](../../docs/coverage.md)

## More metals with exact records

These materials have individual tests or equations. Open a link for the exact temperatures and units. Use `osl.search` to choose a condition.

| Material | Routes | Keys |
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

matches = osl.search(
    "Haynes 230", route="LPBF"
)
for item in matches:
    data = osl.describe(item.id)
    keys = list(data["properties"])
    print(item.id, keys)
```

## Exact lookups

Use [the reference index](../material_sources.md) to look up an individual condition. The [observation guide](../../docs/observations.md) covers individual specimens, uncertainty and review holds. The [priority matrix](../priority_coverage.csv) counts only the separate reference and observation records.

[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

[Profile guide](../../docs/profiles.md) · [JSON](../profiles.json) · [Offline plots](../README.md#browse-the-field-guide)
