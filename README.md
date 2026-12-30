# [![OpenSolids · Materials field guide](docs/assets/brand/opensolids.svg)](materials/profiles/README.md)

**OpenSolids** is a Python library for looking up metal properties by temperature. Use it offline in heat transfer, thermal stress and propulsion calculations.

[Pick a metal](#pick-a-metal) · [Python guide](docs/profiles.md) · [Examples](examples/README.md) · [Data sources](materials/material_sources.md) · [PyPI](https://pypi.org/project/opensolids/)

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

[![Browse additive manufacturing](docs/assets/brand/additive.svg)](materials/profiles/README.md#additive-manufacturing) | [![Browse stock and machined metals](docs/assets/brand/stock.svg)](materials/profiles/README.md#stock-and-machined) | [![Browse by property](docs/assets/brand/properties.svg)](materials/profiles/properties.md)
:---: | :---: | :---:

Open any of the **22 profiles** for a Python call, sources and temperature limits. Plots show the available data. Use `osl.profiles(process="AM")` to list the printed options in Python.

| Family | Choose a profile |
| :--- | :--- |
| [<img src="docs/assets/materials/copper-fins.jpg" width="144" alt="Open CuCrZr AM">](materials/profiles/cucrzr-am.md)<br>**Copper** | **AM** · [CuCrZr AM](materials/profiles/cucrzr-am.md) · [GRCop-42 AM](materials/profiles/grcop-42-am.md) · [GRCop-84 AM](materials/profiles/grcop-84-am.md)<br>**Stock** · [C10100](materials/profiles/c10100.md) · [C11000](materials/profiles/c11000.md) · [CuCrZr](materials/profiles/cucrzr.md) |
| [<img src="docs/assets/materials/nickel-lattice.jpg" width="144" alt="Open Inconel 718 AM">](materials/profiles/inconel-718-am.md)<br>**Nickel** | **AM** · [Inconel 718 AM](materials/profiles/inconel-718-am.md) · [718 as-deposited](materials/profiles/inconel-718-as-deposited.md) · [Inconel 625 AM](materials/profiles/inconel-625-am.md)<br>**Stock** · [Inconel 718](materials/profiles/inconel-718.md) · [Inconel 625](materials/profiles/inconel-625.md) |
| [<img src="docs/assets/materials/aluminum-waves.jpg" width="144" alt="Open 6061 AM">](materials/profiles/6061-am.md)<br>**Aluminum** | **AM** · [6061 AM](materials/profiles/6061-am.md) · [AlSi10Mg AM](materials/profiles/alsi10mg-am.md) · [A6061-RAM2](materials/profiles/a6061-ram2.md)<br>**RAM2** · [As-built](materials/profiles/a6061-ram2-as-built.md) · [T6](materials/profiles/a6061-ram2-t6.md) · [HIP T62](materials/profiles/a6061-ram2-hip-t62.md)<br>**Stock** · [6061-T6](materials/profiles/6061-t6.md) · [6061-T6511](materials/profiles/6061-t6511.md) |
| [<img src="docs/assets/materials/steel-struts.jpg" width="144" alt="Open SS316L AM">](materials/profiles/ss316l-am.md)<br>**Stainless steel** | **AM** · [SS316L AM](materials/profiles/ss316l-am.md)<br>**Stock** · [SS316](materials/profiles/ss316.md) · [SS316L](materials/profiles/ss316l.md) |

[Full gallery](materials/profiles/README.md) · [More metals with exact records](materials/profiles/README.md#more-metals-with-exact-records) · [Compare a property](materials/profiles/properties.md) · [Surface credits](docs/assets/materials/README.md)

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
