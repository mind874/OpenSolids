[![OpenSolids · Materials field guide](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/brand/opensolids.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/README.md)

**Temperature-dependent metal properties for Python.** Select a material condition once, check the temperature range, then pass numbers or NumPy arrays to a thermal or structural solver. The data and plots work offline.

[Browse materials](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/README.md) · [Plots](https://github.com/mind874/OpenSolids/blob/v0.9.0/examples/plots.md) · [Python guide](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/profiles.md) · [Examples](https://github.com/mind874/OpenSolids/blob/v0.9.0/examples/README.md) · [Source checks](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/studies.md) · [Upgrading from 0.8](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/migration/conditions.md)

## Quick start

Use Python 3.11 or later. Install the published package with

```sh
python -m pip install opensolids
```

```python
import opensolids as osl

wall = osl.get("IN718 as-deposited")
T = 473.15  # K, equivalent to 200 °C

print(wall.k(T))    # 13.965 W/(m·K)
print(wall.cp(T))   # 489.665 J/(kg·K)
print(wall.rho(T))  # 8140.0 kg/m³
```

[![Conductivity of LPBF as-deposited Inconel 718 from 323.15 to 1173.15 K. The marker shows the 473.15 K result.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/plots/718-conductivity.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/in718.md#am)

The dots come from [Arrizubieta et al., Table A1](https://doi.org/10.3390/app15031372) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). OpenSolids interpolates along this series. Choose `interpolation="point"` to restrict tabulated data to published coordinates.

## Pick a metal

[![Additive manufacturing](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/brand/additive.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/README.md#additive-manufacturing) | [![Conventional products](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/brand/stock.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/README.md#conventional-products) | [![Browse by property](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/brand/properties.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/properties.md)
:---: | :---: | :---:

| Family | Material pages |
| --- | --- |
| Copper | [CuCrZr](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/cucrzr.md) · [GRCop-42](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/grcop-42.md) · [GRCop-84](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/grcop-84.md) · [C10100](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/c10100.md) · [C11000](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/c11000.md) |
| Nickel | [Inconel 718](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/in718.md) · [Inconel 625](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/in625.md) · [Haynes 230](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/haynes-230.md) |
| Aluminum | [AlSi10Mg](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/alsi10mg.md) · [6061](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/al6061.md) · [A6061-RAM2](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/a6061-ram2.md) |
| Stainless steel | [316L](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/ss316l.md) · [316](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/ss316.md) · [304](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/ss304.md) |

A grade can have several builds, orientations and heat treatments. `osl.conditions()` lists the choices. `osl.get()` returns one matching condition or asks you to narrow the selection.

```python
for c in osl.conditions("AlSi10Mg", process="LPBF", condition="stress_relieved", property="E"):
    print(c.id, c.orientation)

bar = osl.get("ref:alsi10mg-lpbf-sr-0deg")
print(bar.E(398.15, units="GPa"))
```

## Check a range before solving

```python
check = wall.check_coverage((400, 900), ["k", "cp", "rho"])
if check["supported"]:
    conductivity = wall.curve("k")
    print(conductivity([473.15, 500, 873.15]))
    print(wall.enthalpy(900, reference_K=400))  # J/kg

print(check["analyses"]["linear_elastic"]["missing_properties"])
```

This study covers transient thermal inputs across that range. Static elastic properties need their own evidence. A missing value never causes a switch to another build, treatment or alloy.

[![Five thermal and elastic properties for nine selected AM conditions at 500 K. Empty cells mark unavailable values.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/plots/am-500k.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/assets/tables/am-500k.csv)

[Check all conditions](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/condition_coverage.csv) · [Compare analyses](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/analyses.md) · [Numerical methods and benchmarks](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/solver.md) · [Offline comparisons](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/explorer.md)

## Compare heat treatments

```python
for code in ("da", "saa"):
    copper = osl.get("obs:lt-cucrzr-lpbf-" + code)
    print(copper.id, copper.k(77), copper.sigma_y(77, units="MPa"))
```

[![Four LPBF CuCrZr treatments. Conductivity varies with temperature. The separate tensile tests are at 77 K.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/plots/cucrzr-lpbf-cold.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/low_temperature.md)

At 77 K these two [Kim et al. conditions](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/low_temperature.md#printed-cucrzr) report 258.3 and 414.4 W/(m·K), with yield strengths of 412 and 114 MPa. Their conductivity series both end at 293 K.

```python
direct = osl.get("obs:lt-cucrzr-lpbf-da")
rows = direct.sweep("k", [293, 293.01, 293.15], missing="none")
print([r.value if r else None for r in rows])  # [347.8, None, None]
```

[![Low-temperature conductivity, specific heat and thermal strain for one aged LPBF Inconel 718 campaign.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/plots/in718-lpbf-cold.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/low_temperature.md#printed-inconel-718)

The [Weiss study](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles/in718.md#am) gives three different temperature domains. Check their intersection before using the properties together. [Download the plotted inputs](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/assets/tables/in718-lpbf-cold.csv).

[GRCop yield strength](https://github.com/mind874/OpenSolids/blob/v0.9.0/examples/plots.md#grcop-yield-strength) · [GRCop fatigue tests](https://github.com/mind874/OpenSolids/blob/v0.9.0/examples/plots.md#grcop-fatigue-tests) · [All worked plots](https://github.com/mind874/OpenSolids/blob/v0.9.0/examples/plots.md)

## Follow a result to its source

```python
reading = wall.estimate("k", 500)
print(reading.condition_id, reading.method, reading.basis_K)
print(reading.source.url, reading.source.locator)
print(reading.dataset_hash)
```

[![Thermal diffusivity for individual GRCop-42 and GRCop-84 build groups, with separate markers for each group.](https://raw.githubusercontent.com/mind874/OpenSolids/v0.9.0/docs/assets/plots/grcop-diffusivity.svg)](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/assets/tables/grcop-diffusivity.csv)

Run `opensolids explore` for the optional offline gallery. For a scripted workflow, use `opensolids verify`, `opensolids conditions CuCrZr --property k` or `opensolids check-coverage ref:in718-lpbf-as-deposited --range 400 900 --properties k cp rho`. These commands return JSON.

| Task | Guide |
| --- | --- |
| Inspect an exact reference or individual specimen | [Lookup guide](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/lookups.md) · [Test records](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/observations.md) |
| Model stress, fatigue, creep or a thermal interface | [Engineering examples and limits](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/mechanics.md) |
| Reproduce a calculation | [Save a snapshot](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/profiles.md#save-and-restore) · [All profiles](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profiles.json) · [Machine-readable overview](https://github.com/mind874/OpenSolids/blob/v0.9.0/llms.txt) |
| Review data quality | [Evidence and gaps](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/studies.md) · [Dataset index](https://github.com/mind874/OpenSolids/blob/v0.9.0/materials/profile_sources.csv) · [Contribute data](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/contributing_data.md) |

**Scope.** Coverage confirms the listed numerical inputs. Check the source, processing history, directions, loading and uncertainty for your application. OpenSolids supplies no statistical design allowables or component qualification.

[Installation](https://github.com/mind874/OpenSolids/blob/v0.9.0/packages/README.md) · [Release checks](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/release.md) · [GPL-3.0-only software](https://github.com/mind874/OpenSolids/blob/v0.9.0/LICENSE) · [Data terms and credits](https://github.com/mind874/OpenSolids/blob/v0.9.0/NOTICE.md) · [Artwork](https://github.com/mind874/OpenSolids/blob/v0.9.0/docs/assets/brand/README.md) · [PyPI](https://pypi.org/project/opensolids/)
