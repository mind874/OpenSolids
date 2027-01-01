# Property plots

[OpenSolids](../README.md) · [All examples](README.md) · [Find a metal](../materials/profiles/README.md) · [Source index](../materials/profile_sources.csv)

Select a figure for the data or the full lookup. [Open the full-size plots](../docs/assets/plots) to zoom in. Run these examples after `python -m pip install opensolids`. Each code block works on its own. The examples distinguish preliminary estimates from values at exact test conditions.

| Question | Figure |
| --- | --- |
| What changes in the cold? | [Printed CuCrZr](#printed-cucrzr) · [Sheet and plate](#cucrzr-in-the-cold) · [Printed 718](#printed-inconel-718) · [718 conductivity](#inconel-718-at-low-temperatures) · [Tensile tests](#cold-tensile-tests) |
| What can I use at a given temperature? | [Nine AM profiles](#am-profiles-at-500-k) · [Evidence coverage](#temperature-coverage) |
| Can I trace a curve back to its sources? | [GRCop-42 across a gap](#grcop-42-conductivity) · [Inconel 718 from a single study](#inconel-718-thermal-properties) |
| How much do the individual inputs vary? | [GRCop after HIP](#grcop-diffusivity) · [316L flash readings](#316l-diffusivity) |
| How much would an unconstrained sample grow? | [GRCop-42 and GRCop-84](#free-expansion) |
| How do the reported tests compare? | [Inconel 625 routes](#inconel-625-by-process) · [AlSi10Mg orientations](#alsi10mg-yield-strength) · [CuCrZr treatments](#cucrzr-heat-treatments) |

## AM profiles at 500 K

[![Thermal and elastic estimates for nine additive profiles at 500 K. Gold asterisks flag borrowed inputs. Dashes mark gaps.](../docs/assets/plots/am-500k.svg)](../docs/assets/tables/am-500k.csv)

Each cell selects its own source. Teal estimates can include interpolation or an average of AM series. The ≈ symbol marks cells that depend on at least one digitized chart input. A gold asterisk marks a proxy. For example, [6061 AM](../materials/profiles/6061-am.md) has a conductivity estimate at 500 K, while [A6061-RAM2](../materials/profiles/a6061-ram2.md) has a gap. The library keeps those formulations separate.

```python
import opensolids as osl

names = ("6061 AM", "A6061-RAM2")
for name in names:
    data = osl.get(name).at(500)
    k = data.get("k")
    print(name)
    if k is None:
        print("no estimate")
    else:
        print(k.value, k.units)
        print(k.source.material)
        print(k.proxy)
```

[All 45 cells and sources (CSV)](../docs/assets/tables/am-500k.csv) · [Source terms](../NOTICE.md) · [Select one source](../docs/profiles.md#stay-with-one-dataset)

## Printed CuCrZr

[![Laser powder bed fused CuCr1Zr after four treatments. Conductivity between 20 and 90 K and mean tensile strengths at 77 K.](../docs/assets/plots/cucrzr-lpbf-cold.svg)](../docs/assets/tables/cucrzr-lpbf-cold.csv)

At 77 K the direct-aged material has a reported conductivity of **258.3 W/(m·K)** and a mean yield strength of **412 MPa**. The study used separate thermal blocks and tensile bars. Compare the treatments within this study before applying those values to another build.

```python
import opensolids as osl

for condition in ("as-built", "direct aged", "solution annealed", "solution + aged"):
    alloy = osl.get("CuCrZr " + condition)
    k = alloy.estimate("k", 77)
    strength = alloy.estimate("sigma_y", 77, units="MPa")
    print(alloy.name, k.value, strength.value, k.records()[0].locator)
```

Download the [inputs and reported tensile errors (CSV)](../docs/assets/tables/cucrzr-lpbf-cold.csv) or run `python examples/19_cryogenic_properties.py --printed`. The [source notes](../docs/low_temperature.md#printed-cucrzr) explain the temperature limits. See [Kim et al. (2024), pp. 26–28](https://doi.org/10.9714/psac.2024.26.2.024).

## CuCrZr in the cold

[![Three measured sheet traces resampled on a new grid. A separate plate study supplies 41 points below 56 K.](../docs/assets/plots/cucrzr-cryogenic.svg)](../docs/assets/tables/cucrzr-cryogenic.csv)

The horizontal axis is logarithmic. At 77 K the as-received, hardened and annealed sheet estimates differ by almost a factor of four. The purple markers come from a different composition and cold reduction. Each sheet curve has its own source ID.

```python
import opensolids as osl

metal = osl.get("CuCrZr")
for source in ("vonka-x", "vonka-h", "vonka-a", "lt-umezawa"):
    values = metal.sweep("k", [5, 20, 77], source=source, missing="none")
    print(source, [point.value if point else None for point in values])
```

[Sheet and plate inputs (CSV)](../docs/assets/tables/cucrzr-cryogenic.csv) · [Source selection and limits](../docs/low_temperature.md#cucrzr-conductivity) · [Export in Python](19_cryogenic_properties.py)

## Printed Inconel 718

[![Conductivity, specific heat and free strain for aged SLM Inconel 718. The highlighted values share a 77 K coordinate.](../docs/assets/plots/in718-lpbf-cold.svg)](../docs/assets/tables/in718-lpbf-cold.csv)

At 77 K the estimates are about 6.04 W/(m·K), 178 J/(kg·K) and −2,150 µm/m. The x direction is in the build plane. The specific heat comes from a separate cube. The plot ends each trace at its own support limit. The gap above 181 K in conductivity reflects the limit of the selected chart readings.

```python
import opensolids as osl

aged = osl.get("IN718 LPBF aged")
for T in (4, 20, 77, 200):
    print(T, aged.at(T))
assert aged.estimate("eps_th", 77).reference_K == 290
```

OpenSolids digitization of [Weiss, Bagrets and Schulz (2024), Figs. 7b, 9a and 10a](https://doi.org/10.1088/1757-899X/1302/1/012005), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [conditions and reading limits](../docs/low_temperature.md#printed-inconel-718). [Download all 75 inputs (CSV)](../docs/assets/tables/in718-lpbf-cold.csv) or use `python examples/19_cryogenic_properties.py --slm`.

## Inconel 718 at low temperatures

[![Inconel 718 thermal conductivity with the relative difference between the age-hardened table and NIST equation.](../docs/assets/plots/in718-cryogenic.svg)](../docs/assets/tables/in718-cryogenic.csv)

The line samples the NIST equation every kelvin. The circles show the 39 published values for an age-hardened specimen. The lower panel uses the 38 overlapping table temperatures. The largest relative differences occur at the cold end. Use `--nickel` with the [export script](19_cryogenic_properties.py) to reproduce the CSV.

```python
import opensolids as osl

alloy = osl.get("IN718")
for T in (20, 77):
    nist = alloy.estimate("k", T, source="nist-cryo-src:inconel-718")
    aged = alloy.estimate("k", T, source="lt-hust")
    print(T, nist.value, aged.value, aged.basis_K)
```

[Conductivity values (CSV)](../docs/assets/tables/in718-cryogenic.csv) · [How to interpret the difference](../docs/low_temperature.md#inconel-718-transport)

## Cold tensile tests

[![CuCrZr and Inconel 718 yield and ultimate strengths with separate rows for distinct conditions and temperatures.](../docs/assets/plots/tension-cryogenic.svg)](../docs/assets/tables/tension-cryogenic.csv)

Each pair belongs to one test group at the temperature shown. The CSV gives each input row with the group result alongside it. The transverse forging uses arithmetic means of the reported tests. The 20 K row shows [published means for an AMS 5663 forging](https://doi.org/10.14822/kjsass.54.632_259). The same paper repeats the 77 K stress pair from the 2004 study, so we count it once. The approximate sign marks values read from a chart. Use `--tension` with the [export script](19_cryogenic_properties.py).

```python
import opensolids as osl

for name, T in (("IN718", 76), ("IN718", 77), ("IN718 AM", 78.15)):
    result = osl.get(name).estimate("sigma_y", T, units="MPa")
    print(result.source.condition, result.value, result.input_basis)
    for test in result.records():
        print(test.row_id, test.original, test.locator)
```

[Tensile inputs (CSV)](../docs/assets/tables/tension-cryogenic.csv) · [Test methods and limitations](../docs/low_temperature.md#tensile-and-elastic-properties)

## GRCop diffusivity

[![Thermal diffusivity of three GRCop-42 and two GRCop-84 build groups after hot isostatic pressing. The mean of the selected GRCop-42 groups is higher at all eight temperatures.](../docs/assets/plots/grcop-diffusivity.svg)](../docs/assets/tables/grcop-diffusivity.csv)

Each symbol is one build group read from [Chen et al., Fig. 3](https://doi.org/10.1016/j.mtcomm.2023.106665) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The lines interpolate the equal-weight means of the readable series. The chart-reading allowance is ±0.4 mm²/s per marker. Other traces overlap. The two profiles use different inputs for conductivity and expansion.

```python
import opensolids as osl

for grade in ("GRCop-42 AM", "GRCop-84 AM"):
    alloy = osl.get(grade)
    d = alloy.estimate("diffusivity", 773.15, units="mm^2/s")
    print(grade, round(d.value, 1), d.units, d.input_basis)
    for r in d.records():
        print(r.history["block_label"], r.value, r.history["machine"])
```

[40 inputs and profile means (CSV)](../docs/assets/tables/grcop-diffusivity.csv) · [Selection and calibration](../docs/thermomechanical_observations.md#copper-diffusivity) · [Export script](18_diffusivity_inputs.py)

## 316L diffusivity

[![Laser flash data for 316L printed with LENS. The means are 4.945, 4.956 and 5.087 square millimetres per second at 40.2, 60.2 and 80.2 degrees Celsius.](../docs/assets/plots/316l-diffusivity.svg)](../docs/assets/tables/316l-diffusivity.csv)

Each strip shows three entries in the order printed in [Adamczyk et al., Table 3](https://doi.org/10.1016/j.measurement.2022.111955) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The horizontal position gives diffusivity. The offsets separate nearby values. The study does not identify the disk for each entry. OpenSolids averages within each temperature and keeps sintered filament results separate.

```python
import opensolids as osl
from opensolids.units import UREG

steel = osl.get("316L AM")
grid = UREG.Quantity([25, 40.2, 50.2, 60.2, 80.2, 100], "degC")
for t, point in zip(
    grid, steel.sweep("diffusivity", grid, units="mm^2/s", missing="none")
):
    print(t, "gap" if point is None else (round(point.value, 3), point.method))
```

[All nine readings (CSV)](../docs/assets/tables/316l-diffusivity.csv) · [Review the conflicting IN625 column](../docs/thermomechanical_observations.md#laser-deposition) · [Run example 18 with `--steel`](18_diffusivity_inputs.py)

## GRCop-42 conductivity

[![GRCop-42 thermal conductivity from 40 to 200 K and 298.15 to 973.15 K. No line crosses the gap.](../docs/assets/plots/grcop-42-gap.svg)](../docs/assets/tables/grcop-42-gap.csv)

The low-temperature study ends at 200 K. The next starts at 298.15 K. The profile interpolates within each series. Its high-temperature line uses the mean of seven series. Shading spans the minimum to maximum, so it describes the spread of the reported series.

```python
import opensolids as osl

metal = osl.get("GRCop-42")
T = [200, 250, 298.15, 400]
rows = metal.sweep(
    "k",
    T,
    missing="none",
)
for t, row in zip(T, rows):
    if row is None:
        print(t, "gap")
    else:
        print(t, row.value)
        print(row.method)
        print(row.source.identifier)
```

To save a figure, install the plotting extra with `python -m pip install "opensolids[viz]"`. From the repository root run the [Matplotlib script](16_plot_sweep.py).

```sh
cd examples
python 16_plot_sweep.py grcop.png
```

[Points, limits and row IDs (CSV)](../docs/assets/tables/grcop-42-gap.csv) · [GRCop-42 profile](../materials/profiles/grcop-42-am.md). Redrawn from [Cortis et al.](https://doi.org/10.3390/met15060604) and [Bhandari et al., Table 2](https://doi.org/10.3390/jmmp7050160) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Free expansion

[![Free extension of two 100 mm GRCop samples from 20 °C. At 850 °C the calculated increases are 1.569 mm for GRCop-42 and 1.495 mm for GRCop-84.](../docs/assets/plots/grcop-expansion.svg)](../docs/assets/tables/grcop-expansion.csv)

Start with a 100 mm length at 20 °C. For each endpoint, multiply the initial length by the **mean** expansion coefficient over the interval and the temperature change. The dots use averages for the selected cycled laser powder bed fusion (LPBF) specimens. Between dots the profile interpolates the coefficient, then calculates the extension. Only the dots use reported endpoints.

```python
import opensolids as osl

grades = ("GRCop-42", "GRCop-84")
for name in grades:
    metal = osl.get(name)
    r = metal.estimate(
        "alpha_mean",
        1123.15,
        source="sx-chen",
    )
    assert r.reference_K == 293.15
    assert r.units == "1/K"
    t0 = r.reference_K
    dT = r.temperature_K - t0
    change_mm = 100 * (r.value * dT)
    print(name, round(change_mm, 3))
```

This gives **free extension**. The calculation assumes a uniform temperature and no restraint. It cannot predict stress under constraint. The [expansion records](../docs/expansion_observations.md) keep interval means separate from local slopes.

[Export from Python](17_free_expansion.py) · [All 32 endpoints (CSV)](../docs/assets/tables/grcop-expansion.csv). Calculated from [Chen et al., Appendix A](https://doi.org/10.1016/j.mtcomm.2023.106665) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Inconel 625 by process

[![Conductivity differences between printed and wrought Inconel 625 at eleven common temperatures. All three values coincide at 800 °C.](../docs/assets/plots/in625-routes.svg)](../docs/assets/tables/in625-routes.csv)

Each bar subtracts the wrought conductivity from the LPBF or powder directed energy deposition (DED) result at the same temperature. An open circle means zero difference at the reported precision. These differences describe the particular materials and treatments in the study. A process change alone may give a different result.

```python
import opensolids as osl

routes = ("wrought", "lpbf", "ded")
for route in routes:
    test = osl.evaluate(
        f"in625-{route}-bhandari",
        "k",
        1073.15,
        purpose="reference",
    )
    print(route, test.value)
# All three report 23.0 W/(m·K).
```

[Values and differences (CSV)](../docs/assets/tables/in625-routes.csv) · [IN625 AM](../materials/profiles/inconel-625-am.md) · [Conventional IN625](../materials/profiles/inconel-625.md). Differences calculated from [Bhandari et al., Table 2](https://doi.org/10.3390/jmmp7050160) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## AlSi10Mg yield strength

[![Mean yield strength and one standard deviation by angle from the build axis. All three means are below 40 MPa at 450 °C.](../docs/assets/plots/alsi10mg-yield.svg)](../docs/assets/tables/alsi10mg-yield.csv)

Angles are measured from the build axis Z. The LPBF specimens were stress relieved on the build plate at 350 °C for two hours. Each whisker spans one reported standard deviation either side of the mean. The study reports a **151.70 MPa** mean and **4.11 MPa** standard deviation for 45° at 125 °C.

```python
import opensolids as osl

test = osl.evaluate(
    "alsi10mg-lpbf-sr-45deg",
    "sigma_y",
    398.15,
    units="MPa",
    purpose="reference",
)
print(test.value, test.units)
print(test.uncertainty)
```

[Means, standard deviations and row IDs (CSV)](../docs/assets/tables/alsi10mg-yield.csv) · [AlSi10Mg AM](../materials/profiles/alsi10mg-am.md). Redrawn from [Lehmhus et al., Table A2](https://doi.org/10.3390/ma15207386) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## CuCrZr heat treatments

[![LPBF CuCrZr conductivity at 25 °C. Four treatments range from 122.01 to 326.53 W/(m·K).](../docs/assets/plots/cucrzr-treatments.svg)](../docs/lookups.md#check-an-exact-condition)

All four points come from the same study. Select the treatment ID before comparing them. The source leaves the meaning of ± unspecified. The [lookup example](../docs/lookups.md#check-an-exact-condition) shows how to inspect the reported uncertainty.

```python
import opensolids as osl

test = osl.evaluate(
    "cucrzr-lpbf-dat-zheng",
    "k",
    298.15,
    purpose="reference",
)
print(test.value, test.units)
print(test.row_ids)
```

[CuCrZr records](../materials/material_sources.md#cucrzr) · [Reference points (CSV)](../materials/reference_points.csv). Redrawn from [Zheng et al., Table 4](https://doi.org/10.3390/coatings16060705) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Inconel 718 thermal properties

[![As-deposited Inconel 718 thermal conductivity. The highlighted point is 13.965 W/(m·K) at 473.15 K.](../docs/assets/plots/718-conductivity.svg)](15_temperature_sweep.py)

This as-deposited profile includes conductivity, specific heat and density from one study. The dots show reported inputs. The lines use profile interpolation.

```python
import opensolids as osl

wall = osl.get("IN718 as-deposited")
T = [473.15, 673.15, 873.15]
print(wall.k(T))
print(wall.cp(T))
print(wall.rho(T))
```

[Export a temperature table](15_temperature_sweep.py) · [As-deposited 718](../materials/profiles/inconel-718-as-deposited.md). Redrawn from [Arrizubieta et al., Table A1](https://doi.org/10.3390/app15031372) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Temperature coverage

[![120 priority combinations. 22 have reference support, 31 observations only, 5 held evidence only and 62 no match.](../docs/assets/plots/priority-evidence.svg)](../materials/priority_coverage.csv)

Counts are distinct temperatures for a property and route. Three LPBF 316L references at the same temperature contribute **one** setpoint. The two AM Inconel 625 conductivity series share **eleven** temperatures. Neither count implies a continuous curve.

```python
import opensolids as osl

cases = (
    ("316L", "LPBF"),
    ("IN625", "AM"),
)
for family, route in cases:
    report = osl.coverage(
        family,
        route=route,
        property_key="k",
    )
    k = report["properties"]["k"]
    grid = k["reference_grid"]
    print(family, grid["kind"])
    print(grid["temperatures_K"])
```

[Read the key](../docs/coverage.md#priority-materials) · [Full matrix (CSV)](../materials/priority_coverage.csv) · [Review decisions](../docs/decisions/research_review.md)

Every figure on this page comes from the [catalog generator](../tools/profile_catalog.py) and the [plot code](../tools/guide_plots.py). Run `python tools/profile_catalog.py --check` from a checkout to compare the saved figures with the installed data.
