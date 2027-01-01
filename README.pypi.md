[![OpenSolids · Materials field guide](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/brand/opensolids.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/README.md)

**OpenSolids** is a Python library for looking up metal properties by temperature. Use it offline in heat transfer, thermal stress and propulsion calculations.

[Material catalog](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/README.md) · [Plots](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md) · [Python guide](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/profiles.md) · [Examples](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/README.md) · [Data sources](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/material_sources.md)

## Quick start

Install on Python 3.11 or newer. One package includes the library and its data.

```sh
python -m pip install opensolids
```

Look up conductivity, specific heat and density for a printed Inconel 718 wall.

```python
import opensolids as osl

wall = osl.get("IN718 as-deposited")
T = 473.15  # K (200 °C)

print(wall.k(T))   # 13.965 W/(m·K)
print(wall.cp(T))  # 489.665 J/(kg·K)
print(wall.rho(T))  # 8140.0 kg/m³
```

[![As-deposited Inconel 718 thermal conductivity from 323.15 to 1173.15 K. The highlighted point is 13.965 W/(m·K) at 473.15 K.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/plots/718-conductivity.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-718-as-deposited.md#temperature-plots)

Redrawn from [Arrizubieta et al., Table A1](https://doi.org/10.3390/app15031372) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Dots mark the reported values. The profile uses linear interpolation between them.

## Use a temperature array

Pass a list of temperatures in kelvin to get a NumPy array. Use `estimate` to see which dataset supplied a value.

```python
import opensolids as osl

wall = osl.get("IN718 as-deposited")
T = [473.15, 673.15, 873.15]
print(wall.k(T))
# [13.965 16.762 22.999]

point = wall.estimate("k", 473.15)
print(point.source.url)
print(point.source.locator)
```

[Run the sweep](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/15_temperature_sweep.py) · [Choose units](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/profiles.md#know-the-units) · [Keep one source](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/profiles.md#stay-with-one-dataset)

## Pick a metal

Open a profile for its Python call, available temperatures and sources. List profiles with `osl.profiles(process="AM")` or `osl.profiles(process="conventional")`.

- **[Additive manufacturing](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/README.md#additive-manufacturing)** · [CuCrZr](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/cucrzr-am.md) · [GRCop-42](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/grcop-42-am.md) · [GRCop-84](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/grcop-84-am.md) · [Inconel 718](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-718-am.md) · [625](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-625-am.md) · [316L](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/ss316l-am.md) · [AlSi10Mg](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/alsi10mg-am.md) · [6061 AM](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/6061-am.md) · [A6061-RAM2](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/a6061-ram2.md)
- **CuCrZr LPBF** · [As-built](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/cucrzr-as-built.md) · [Direct aged](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/cucrzr-direct-aged.md) · [Solution annealed](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/cucrzr-solution-annealed.md) · [Solution + aged](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/cucrzr-solution-aged.md)
- **[Conventional](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/README.md#conventional)** · [C10100](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/c10100.md) · [C11000](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/c11000.md) · [CuCrZr](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/cucrzr.md) · [Inconel 718](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-718.md) · [625](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-625.md) · [316](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/ss316.md) · [316L](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/ss316l.md) · [6061-T6](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/6061-t6.md) · [6061-T6511](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/6061-t6511.md)
- **[Compare properties](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/properties.md)** · [Conductivity](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/properties.md#thermal-conductivity) · [Specific heat](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/properties.md#specific-heat) · [Density](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/properties.md#density) · [Young’s modulus](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/properties.md#youngs-modulus)

## Compare cryogenic properties

Which printed CuCrZr treatment conducts heat best at **77 K**? In [Kim et al. (2024)](https://doi.org/10.9714/psac.2024.26.2.024), solution treatment followed by aging gave the highest conductivity. Direct aging gave the highest yield strength.

```python
import opensolids as osl

for name in ("CuCrZr direct aged", "CuCrZr solution + aged"):
    part = osl.get(name)
    print(name, part.k(77), part.sigma_y(77, units="MPa"))
# CuCrZr direct aged 258.3 412.0
# CuCrZr solution + aged 414.4 114.0
```

[![Four LPBF CuCrZr treatments from 20 to 90 K. Conductivity appears alongside the 77 K tensile results.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/plots/cucrzr-lpbf-cold.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/low_temperature.md#printed-cucrzr)

The four profiles keep each treatment separate. `CuCrZr AM` uses direct-aged data for conductivity from 8 to 293 K. At 5 K it flags a conventional sheet estimate as a proxy. Check the [cryogenic guide](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/low_temperature.md) for test methods and limits.

[Plot data (CSV)](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/assets/tables/cucrzr-lpbf-cold.csv) · [Conventional CuCrZr](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#cucrzr-in-the-cold) · [718 conductivity](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#inconel-718-at-low-temperatures) · [Cold tensile tests](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#cold-tensile-tests)

### Printed Inconel 718

Use [IN718 LPBF aged](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-718-lpbf-aged.md) to keep one heat treatment. At **77 K** this build gives about **6.04 W/(m·K)** and **178 J/(kg·K)**. The strain is about **−2,150 µm/m** relative to 290 K. These estimates come from plots in [Weiss, Bagrets and Schulz (2024)](https://doi.org/10.1088/1757-899X/1302/1/012005), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

```python
import opensolids as osl

aged = osl.get("IN718 LPBF aged")
for key, result in aged.at(77).items():
    print(key, result, result.reference_K)
```

[![Conductivity, specific heat and thermal strain of printed and aged Inconel 718. The 77 K markers distinguish interpolation from a chart reading.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/plots/in718-lpbf-cold.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/low_temperature.md#printed-inconel-718)

**Need strength at 20 K?** `osl.get("IN718").sigma_y(20, units="MPa")` returns **1,432 MPa** from an [AMS 5663 forging](https://doi.org/10.14822/kjsass.54.632_259). Printed 718 has no strength result at this temperature.

[75 plot inputs](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/assets/tables/in718-lpbf-cold.csv) · [Full cold database (CSV)](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/low_temperature.csv) · [SQLite export](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/low_temperature.md#csv-and-sqlite) · [Strain references and limits](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/low_temperature.md#printed-inconel-718)

## Compare AM profiles at 500 K

[![Nine AM profiles at 500 K with conductivity, specific heat, density, diffusivity and Young’s modulus. Approximation signs mark chart inputs, asterisks flag proxies and dashes mark gaps.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/plots/am-500k.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#am-profiles-at-500-k)

Teal cells use an AM source. The ≈ symbol marks inputs read from a plot. A gold cell with an asterisk marks a **proxy** from another condition or model. A dash means the profile has no estimate at 500 K. For example, the [RAM2 HIP + T62](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/a6061-ram2-hip-t62.md) thermal series ends at 453.15 K.

[Values and sources (CSV)](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/assets/tables/am-500k.csv) · [All profile sources](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profile_sources.csv) · [More plots](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md)

## See the inputs behind an estimate

At **500 °C**, the GRCop-42 profile gives **86.2 mm²/s** for thermal diffusivity. The three build groups span **83.0 to 88.9 mm²/s**. Use `records()` to inspect their processing history.

```python
import opensolids as osl

copper = osl.get("GRCop-42 AM")
point = copper.estimate("diffusivity", 773.15, units="mm^2/s")
print(round(point.value, 1))  # 86.2
for row in point.records():
    print(row.condition_id, row.value, row.basis)
```

[![GRCop-42 and GRCop-84 thermal diffusivity after hot isostatic pressing. Markers show five build groups from 25 to 700 °C. Lines show the two profile means.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/plots/grcop-diffusivity.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#grcop-diffusivity)

Digitized from [Chen et al., Fig. 3](https://doi.org/10.1016/j.mtcomm.2023.106665) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Each marker has a chart-reading allowance of ±0.4 mm²/s. The spread between groups describes these builds only.

[Download the 40 inputs (CSV)](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/assets/tables/grcop-diffusivity.csv) · [Inspect 316L measurements](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#316l-diffusivity) · [Calculate free expansion](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#free-expansion)

## Keep gaps in a temperature sweep

The two GRCop-42 studies leave a gap at 250 K. Use `sweep` for a source at each temperature and `missing="none"` to keep the gap in your results.

```python
import opensolids as osl

cu = osl.get("GRCop-42")
T = [200, 250, 400]
rows = cu.sweep(
    "k", T, missing="none"
)
for row in rows:
    if row is None:
        print("gap")
    else:
        print(round(row.value, 2))
# 291.6
# gap
# 325.98
```

[![GRCop-42 conductivity in W/(m·K). The cryogenic series ends at 200 K. The seven-series mean starts at 298.15 K.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/plots/grcop-42-gap.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#grcop-42-conductivity)

The orange band spans the seven series at each reported temperature. Adapted from [Cortis et al.](https://doi.org/10.3390/met15060604) and [Bhandari et al.](https://doi.org/10.3390/jmmp7050160) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

[Plot it in Python](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/16_plot_sweep.py) · [Download points (CSV)](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/assets/tables/grcop-42-gap.csv) · [Sweep options](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/profiles.md#trace-a-temperature-sweep)

## Check the condition

The 27 profiles give **preliminary estimates**. Properties can come from different builds or treatments. A **proxy** marks an input borrowed from another condition or model. For example, 6061 AM uses a 6061-T6 conductivity fit at 300 K. The source leaves the manufacturing route unspecified.

```python
import opensolids as osl

al = osl.get("6061 AM")
k = al.estimate("k", 300)
print(k.value, k.units, k.proxy)
print(k.source.material)
print(k.source.url)
```

For a specific test, select a reference ID. This example uses [directly aged CuCrZr](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/lookups.md#check-an-exact-condition) at its only published test temperature, 25 °C.

```python
import opensolids as osl

test = osl.evaluate(
    "cucrzr-lpbf-dat-zheng",
    "k", 298.15,
    purpose="reference",
)
print(test.value, test.units)
print(test.row_ids)
print(test.uncertainty)
```

The result is 326.53 W/(m·K). Discrete references accept only listed temperatures. [Coverage by alloy](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/coverage.md) distinguishes reference points, equations, individual observations and review holds. OpenSolids supplies no design allowables or component qualification.

[![CuCrZr conductivity at 25 °C in W/(m·K). As-built 122.01, solution treated 192.03, solution treated and aged 310.58, directly aged 326.53.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.8.0/docs/assets/plots/cucrzr-treatments.svg)](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/lookups.md#check-an-exact-condition)

Redrawn from [Zheng et al., Table 4](https://doi.org/10.3390/coatings16060705) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The authors leave the statistical meaning of ± unspecified.

**More examples** · [GRCop thermal expansion](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#free-expansion) · [AlSi10Mg yield strength](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#alsi10mg-yield-strength) · [Inconel 625 routes](https://github.com/mind874/OpenSolids/blob/v0.8.0/examples/plots.md#inconel-625-by-process)

## Tools and installation

- Save the version and data revisions with `python -m opensolids verify`. [Upgrading from 0.3](https://github.com/mind874/OpenSolids/blob/v0.8.0/packages/README.md#migrating-existing-environments) covers older, separately installed data packs.
- Run `opensolids explore` for offline plots or use the [JSON commands](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/lookups.md#command-line) in scripts.
- Review the [numerical policies](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/numerics.md), [release checks](https://github.com/mind874/OpenSolids/blob/v0.8.0/docs/release.md) and [source-specific data terms](https://github.com/mind874/OpenSolids/blob/v0.8.0/NOTICE.md). The software is licensed under [GPL-3.0-only](https://github.com/mind874/OpenSolids/blob/v0.8.0/LICENSE).
