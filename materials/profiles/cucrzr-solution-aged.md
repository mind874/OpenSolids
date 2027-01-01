[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# CuCrZr solution + aged

<img align="right" width="27%" src="../../docs/assets/materials/copper-fins.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 3 properties · 1 source

LPBF CuCr1Zr, solution annealed at 950 °C for 30 min, furnace cooled and aged at 500 °C for 2 h. Conductivity at 20–90 K and tensile strengths at 77 K. Separate specimens, no proxies.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [CuCrZr AM](cucrzr-am.md) · [CuCrZr as-built](cucrzr-as-built.md) · [CuCrZr direct aged](cucrzr-direct-aged.md) · [CuCrZr solution annealed](cucrzr-solution-annealed.md) · [CuCrZr](cucrzr.md)

**Example**  [Compare four LPBF conditions](../../examples/plots.md#printed-cucrzr)

## Use in Python

Thermal conductivity at 77 K · **414.4 W/(m·K)** · source point · [S01 · CuCrZr · LPBF](#s01)

```python
import opensolids as osl

alloy = "CuCrZr solution + aged"
metal = osl.get(alloy)
reading = metal.estimate("k", 77)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(77)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at -196.15 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S01 · CuCrZr · LPBF](#s01) | 414.4 W/(m·K) |
| **[Yield strength](properties.md#yield-strength)** `sigma_y`<br>source point · [S02 · CuCrZr · LPBF](#s02) | 114 MPa |
| **[Ultimate tensile strength](properties.md#ultimate-tensile-strength)** `sigma_uts`<br>source point · [S03 · CuCrZr · LPBF](#s03) | 311 MPa |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![CuCrZr solution + aged property inputs by temperature, with source numbers](plots/cucrzr-solution-aged.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 77, source="lt-kim")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>20–90 K | CuCrZr · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>CuCr1Zr, solution annealed at 950 °C for 30 min then aged at 500 °C for 120 min. Furnace cooled after solution annealing, 25 × 25 × 50 mm block |
| <a name="s02"></a>**S02** · `sigma_y`<br>77 K | CuCrZr · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>CuCr1Zr, solution annealed at 950 °C for 30 min then aged at 500 °C for 120 min. Furnace cooled after solution annealing, pin-loaded tensile bars |
| <a name="s03"></a>**S03** · `sigma_uts`<br>77 K | CuCrZr · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>CuCr1Zr, solution annealed at 950 °C for 30 min then aged at 500 °C for 120 min. Furnace cooled after solution annealing, pin-loaded tensile bars |

### How to read the sources

- **S01**  Derived · steady state · Mechanical and thermal properties of 3D printing metallic materials at cryogenic temperatures. Kim et al., Table 5. Reported comparison grid from the heat-flow test. Specimen count and heat-flow direction relative to build unresolved. CW106C powder specification, no C18150 certification. Mean porosity of 5.3% across six specimens, individual porosity unknown.
- **S02, S03**  Measured · uniaxial tensile · Mechanical and thermal properties of 3D printing metallic materials at cryogenic temperatures. Kim et al., mechanical Table 4. Means of three tests. The ± error type, yield offset in copper and build orientation are unresolved.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [cucrzr-lpbf-bhandari](../material_sources.md#record-cucrzr-lpbf-bhandari)<br>k | **LPBF** · solution 1000 °C 9 h, cooling unspecified |
| [cucrzr-lpbf-ab-zheng](../material_sources.md#record-cucrzr-lpbf-ab-zheng)<br>k | **LPBF** · as-built |
| [cucrzr-lpbf-dat-zheng](../material_sources.md#record-cucrzr-lpbf-dat-zheng)<br>k | **LPBF** · direct age 490 °C for 60 min, air cooled |
| [cucrzr-lpbf-sat-zheng](../material_sources.md#record-cucrzr-lpbf-sat-zheng)<br>k | **LPBF** · 980 °C for 30 min, water quenched, aged 490 °C for 60 min, air cooled |
| [cucrzr-lpbf-st-zheng](../material_sources.md#record-cucrzr-lpbf-st-zheng)<br>k | **LPBF** · 980 °C for 30 min, water quenched |

| Specimen source, route and pack | Results |
| --- | ---: |
| [lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) · LPBF · `cucrzr` | 40 (2 held) |
| [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) · LPBF · `cucrzr` | 35 (7 held) |
| [lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) · LPBF · `experimental` | 9 (0 held) |
| [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf) · LPBF · [`low-temperature`](../../docs/low_temperature.md) | 28 (0 held) |
| [lc-biffi](https://d-nb.info/1330136861/34) · LPBF · `tensile` | 6 (2 held) |
| [lt-han](https://mdpi-res.com/d_attachment/materials/materials-18-02648/article_deploy/materials-18-02648.pdf#page=6) · wrought · [`low-temperature`](../../docs/low_temperature.md) | 10 (0 held) |
| [lt-niu](https://public.magnet.fsu.edu/AToth/NSF%20publication%20access/2022/02%20Newly%20Entered%20Pubs%20February%202022/2022%20cited/2022_Cryogenic%20Temperature%20Properties.pdf#page=2) · wrought · [`low-temperature`](../../docs/low_temperature.md) | 6 (0 held) |
| [lt-umezawa](https://iopscience.iop.org/article/10.1088/1757-899X/102/1/012006/pdf) · wrought · [`low-temperature`](../../docs/low_temperature.md) | 77 (0 held) |

```python
import opensolids as osl

record = "cucrzr-lpbf-bhandari"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="CuCrZr"
)
print(len(groups))
```

[← CuCrZr solution annealed](cucrzr-solution-annealed.md) · [All materials](README.md) · [Inconel 718 AM →](inconel-718-am.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `116cc9b5112d1c29`
