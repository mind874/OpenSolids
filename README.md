# [![OpenSolids · Materials field guide](docs/assets/brand/opensolids.svg)](materials/profiles/README.md)

**OpenSolids** is a Python library for looking up metal properties by temperature. Use it offline in heat transfer, thermal stress and propulsion calculations.

[Pick a metal](#pick-a-metal) · [Plots](examples/plots.md) · [Python guide](docs/profiles.md) · [Examples](examples/README.md) · [Data sources](materials/material_sources.md) · [PyPI](https://pypi.org/project/opensolids/)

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

[![As-deposited Inconel 718 thermal conductivity from 323.15 to 1173.15 K. The highlighted point is 13.965 W/(m·K) at 473.15 K.](docs/assets/plots/718-conductivity.svg)](materials/profiles/inconel-718-as-deposited.md#temperature-plots)

Redrawn from [Arrizubieta et al., Table A1](https://doi.org/10.3390/app15031372) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Dots mark the reported values. The profile uses linear interpolation between them. [Run a temperature sweep](examples/15_temperature_sweep.py) or [inspect the source](materials/profiles/inconel-718-as-deposited.md#s01).

## Pick a metal

[![Browse additive manufacturing](docs/assets/brand/additive.svg)](materials/profiles/README.md#additive-manufacturing) | [![Browse conventional profiles](docs/assets/brand/stock.svg)](materials/profiles/README.md#conventional) | [![Browse by property](docs/assets/brand/properties.svg)](materials/profiles/properties.md)
:---: | :---: | :---:

Open any of the **27 profiles** for a Python call, sources and temperature limits. Plots show the available data. List printed or conventional profiles with `osl.profiles(process="AM")` or `osl.profiles(process="conventional")`. The [profile guide](docs/profiles.md#pick-the-level-of-detail) explains how to filter by manufacturing route.

| Family | Choose a profile |
| :--- | :--- |
| [<img src="docs/assets/materials/copper-fins.jpg" width="144" alt="Open CuCrZr AM">](materials/profiles/cucrzr-am.md)<br>**Copper** | **AM** · [CuCrZr AM](materials/profiles/cucrzr-am.md) · [GRCop-42 AM](materials/profiles/grcop-42-am.md) · [GRCop-84 AM](materials/profiles/grcop-84-am.md)<br>**CuCrZr LPBF** · [As-built](materials/profiles/cucrzr-as-built.md) · [Direct aged](materials/profiles/cucrzr-direct-aged.md) · [Solution annealed](materials/profiles/cucrzr-solution-annealed.md) · [Solution + aged](materials/profiles/cucrzr-solution-aged.md)<br>**Conventional** · [C10100](materials/profiles/c10100.md) · [C11000](materials/profiles/c11000.md) · [CuCrZr](materials/profiles/cucrzr.md) |
| [<img src="docs/assets/materials/nickel-lattice.jpg" width="144" alt="Open Inconel 718 AM">](materials/profiles/inconel-718-am.md)<br>**Nickel** | **AM** · [Inconel 718 AM](materials/profiles/inconel-718-am.md) · [718 LPBF aged](materials/profiles/inconel-718-lpbf-aged.md) · [718 as-deposited](materials/profiles/inconel-718-as-deposited.md) · [Inconel 625 AM](materials/profiles/inconel-625-am.md)<br>**Conventional** · [Inconel 718](materials/profiles/inconel-718.md) · [Inconel 625](materials/profiles/inconel-625.md) |
| [<img src="docs/assets/materials/aluminum-waves.jpg" width="144" alt="Open 6061 AM">](materials/profiles/6061-am.md)<br>**Aluminum** | **AM** · [6061 AM](materials/profiles/6061-am.md) · [AlSi10Mg AM](materials/profiles/alsi10mg-am.md) · [A6061-RAM2](materials/profiles/a6061-ram2.md)<br>**RAM2** · [As-built](materials/profiles/a6061-ram2-as-built.md) · [T6](materials/profiles/a6061-ram2-t6.md) · [HIP T62](materials/profiles/a6061-ram2-hip-t62.md)<br>**Conventional** · [6061-T6](materials/profiles/6061-t6.md) · [6061-T6511](materials/profiles/6061-t6511.md) |
| [<img src="docs/assets/materials/steel-struts.jpg" width="144" alt="Open SS316L AM">](materials/profiles/ss316l-am.md)<br>**Stainless steel** | **AM** · [SS316L AM](materials/profiles/ss316l-am.md)<br>**Conventional** · [SS316](materials/profiles/ss316.md) · [SS316L](materials/profiles/ss316l.md) |

[Full gallery](materials/profiles/README.md) · [More metals with exact records](materials/profiles/README.md#more-metals-with-exact-records) · [Compare a property](materials/profiles/properties.md) · [Surface credits](docs/assets/materials/README.md)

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

[![Four LPBF CuCrZr treatments from 20 to 90 K. Conductivity appears alongside the 77 K tensile results.](docs/assets/plots/cucrzr-lpbf-cold.svg)](docs/low_temperature.md#printed-cucrzr)

The four profiles keep each treatment separate. `CuCrZr AM` uses direct-aged data for conductivity from 8 to 293 K. At 5 K it flags a conventional sheet estimate as a proxy. Check the [cryogenic guide](docs/low_temperature.md) for test methods and limits.

[Plot data (CSV)](docs/assets/tables/cucrzr-lpbf-cold.csv) · [Conventional CuCrZr](examples/plots.md#cucrzr-in-the-cold) · [718 conductivity](examples/plots.md#inconel-718-at-low-temperatures) · [Cold tensile tests](examples/plots.md#cold-tensile-tests)

### Printed Inconel 718

Use [IN718 LPBF aged](materials/profiles/inconel-718-lpbf-aged.md) to keep one heat treatment. At **77 K** this build gives about **6.04 W/(m·K)** and **178 J/(kg·K)**. The strain is about **−2,150 µm/m** relative to 290 K. These estimates come from plots in [Weiss, Bagrets and Schulz (2024)](https://doi.org/10.1088/1757-899X/1302/1/012005), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

```python
import opensolids as osl

aged = osl.get("IN718 LPBF aged")
for key, result in aged.at(77).items():
    print(key, result, result.reference_K)
```

[![Conductivity, specific heat and thermal strain of printed and aged Inconel 718. The 77 K markers distinguish interpolation from a chart reading.](docs/assets/plots/in718-lpbf-cold.svg)](docs/low_temperature.md#printed-inconel-718)

**Need strength at 20 K?** `osl.get("IN718").sigma_y(20, units="MPa")` returns **1,432 MPa** from an [AMS 5663 forging](https://doi.org/10.14822/kjsass.54.632_259). Printed 718 has no strength result at this temperature.

[75 plot inputs](docs/assets/tables/in718-lpbf-cold.csv) · [Full cold database (CSV)](materials/low_temperature.csv) · [SQLite export](docs/low_temperature.md#csv-and-sqlite) · [Strain references and limits](docs/low_temperature.md#printed-inconel-718)

## Compare AM profiles at 500 K

[![Nine AM profiles at 500 K with conductivity, specific heat, density, diffusivity and Young’s modulus. Approximation signs mark chart inputs, asterisks flag proxies and dashes mark gaps.](docs/assets/plots/am-500k.svg)](examples/plots.md#am-profiles-at-500-k)

Teal cells use an AM source. The ≈ symbol marks inputs read from a plot. A gold cell with an asterisk marks a **proxy** from another condition or model. A dash means the profile has no estimate at 500 K. For example, the [RAM2 HIP + T62](materials/profiles/a6061-ram2-hip-t62.md) thermal series ends at 453.15 K.

[Values and sources (CSV)](docs/assets/tables/am-500k.csv) · [All profile sources](materials/profile_sources.csv) · [More plots](examples/plots.md)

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

[![GRCop-42 and GRCop-84 thermal diffusivity after hot isostatic pressing. Markers show five build groups from 25 to 700 °C. Lines show the two profile means.](docs/assets/plots/grcop-diffusivity.svg)](examples/plots.md#grcop-diffusivity)

Digitized from [Chen et al., Fig. 3](https://doi.org/10.1016/j.mtcomm.2023.106665) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Each marker has a chart-reading allowance of ±0.4 mm²/s. The spread between groups describes these builds only.

[Download the 40 inputs (CSV)](docs/assets/tables/grcop-diffusivity.csv) · [Inspect 316L measurements](examples/plots.md#316l-diffusivity) · [Calculate free expansion](examples/plots.md#free-expansion)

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

[![GRCop-42 conductivity in W/(m·K). The cryogenic series ends at 200 K. The seven-series mean starts at 298.15 K.](docs/assets/plots/grcop-42-gap.svg)](examples/plots.md#grcop-42-conductivity)

The orange band spans the seven series at each reported temperature. Adapted from [Cortis et al.](https://doi.org/10.3390/met15060604) and [Bhandari et al.](https://doi.org/10.3390/jmmp7050160) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

[Plot it in Python](examples/16_plot_sweep.py) · [Download points (CSV)](docs/assets/tables/grcop-42-gap.csv) · [Sweep options](docs/profiles.md#trace-a-temperature-sweep)

## Compare build orientations

At 450 °C the 45° group has the highest mean yield strength in this AlSi10Mg study. The whiskers show how widely the results varied.

[![AlSi10Mg yield strength for three build orientations at 125, 250 and 450 °C. At 450 °C, the 45° group averaged 37.96 MPa with a standard deviation of 18.21 MPa.](docs/assets/plots/alsi10mg-yield.svg)](examples/plots.md#alsi10mg-yield-strength)

Mean ± one standard deviation, redrawn from [Lehmhus et al., Table A2](https://doi.org/10.3390/ma15207386) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). [Get the nine means (CSV)](docs/assets/tables/alsi10mg-yield.csv).

**More worked examples** · [GRCop thermal expansion](examples/plots.md#free-expansion) · [Inconel 625 routes](examples/plots.md#inconel-625-by-process) · [CuCrZr treatments](examples/plots.md#cucrzr-heat-treatments) · [Evidence by alloy](docs/coverage.md#priority-materials)

## Trace a value

Profiles give **preliminary estimates**. A single profile can combine multiple treatments or sources. A **proxy** flags an input borrowed from another condition or model.

For example, [6061 AM](materials/profiles/6061-am.md) uses a 6061-T6 conductivity fit at 300 K. Its source does not specify how the metal was made. [A6061-RAM2](materials/profiles/a6061-ram2.md) has its own profile.

```python
import opensolids as osl

al = osl.get("6061 AM")
k = al.estimate("k", 300)
print(k.value, k.units)
print(k.source.material)
print(k.source.url)
print(k.proxy)
```

| I need… | Start here |
| --- | --- |
| One dataset across a temperature sweep | [Pin the source](docs/profiles.md#stay-with-one-dataset) · [Units](docs/profiles.md#know-the-units) |
| A specific process or heat treatment | [Compare CuCrZr treatments](docs/lookups.md#check-an-exact-condition) · [Exact records](materials/material_sources.md) |
| A specimen, test method or uncertainty | [Find a test](docs/lookups.md#check-availability-before-calculating) · [Observation guide](docs/observations.md) |
| Missing data and review decisions | [Coverage by alloy](docs/coverage.md) · [Priority matrix](materials/priority_coverage.csv) |
| A script or AI integration | [JSON commands](docs/lookups.md#command-line) · [Profile index](materials/profiles.json) · [AI guide](llms.txt) |

Plain temperatures use kelvin. Check the supported range, process and source before relying on a value. OpenSolids supplies no design allowables or component qualification.

For interactive plots, run `opensolids explore` after installation. The [offline gallery](materials/README.md#browse-the-field-guide) works without a server.

## Install and verify

Check an installation and save the version and data revisions with your calculation.

```sh
python -m pip check
python -m opensolids verify
```

[Install from source](packages/README.md) · [Upgrade from 0.3](docs/migration/README.md) · [Numerical policies](docs/numerics.md) · [Release checks](docs/release.md) · [Contribute data](docs/contributing_data.md)

[GPL-3.0-only software](LICENSE) · [Data licenses and credits](NOTICE.md) · [OpenSolids artwork](docs/assets/brand/README.md)
