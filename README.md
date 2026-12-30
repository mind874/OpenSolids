# OpenSolids

Look up a metal, plot its properties against temperature and trace a value back to its source. OpenSolids runs offline in Python 3.11+.

```python
import opensolids as osl

metal = osl.get("Inconel 718 AM")
print(metal.k(500))       # Thermal conductivity at 500 K, in W/(m·K)
print(metal.at(500))      # Every available estimate at 500 K, with sources
```

**[Browse all 22 profiles](materials/profiles/README.md)** · [Install](#install-and-verify) · [Python guide](docs/profiles.md) · [Exact records](materials/material_sources.md) · [JSON index](materials/profiles.json) · [Guide for AI tools](llms.txt)

## Pick a metal

Open a surface to see the plots, temperature ranges, sources and Python calls. Start with [additive manufacturing](materials/profiles/README.md#additive-manufacturing) or [stock and machined metals](materials/profiles/README.md#stock-and-machined).

| [![Open CuCrZr AM plots and sources](docs/assets/materials/copper-fins.jpg)](materials/profiles/cucrzr-am.md)<br>**[CuCrZr AM](materials/profiles/cucrzr-am.md)** | [![Open Inconel 718 AM plots and sources](docs/assets/materials/nickel-lattice.jpg)](materials/profiles/inconel-718-am.md)<br>**[Inconel 718 AM](materials/profiles/inconel-718-am.md)** | [![Open 6061 AM plots and sources](docs/assets/materials/aluminum-waves.jpg)](materials/profiles/6061-am.md)<br>**[6061 AM](materials/profiles/6061-am.md)** |
| :--- | :--- | :--- |
| [![Open A6061-RAM2 plots and sources](docs/assets/materials/aluminum-channels.jpg)](materials/profiles/a6061-ram2.md)<br>**[A6061-RAM2](materials/profiles/a6061-ram2.md)** | [![Open GRCop-42 AM plots and sources](docs/assets/materials/copper-wall.jpg)](materials/profiles/grcop-42-am.md)<br>**[GRCop-42 AM](materials/profiles/grcop-42-am.md)** | [![Open AlSi10Mg AM plots and sources](docs/assets/materials/aluminum-cells.jpg)](materials/profiles/alsi10mg-am.md)<br>**[AlSi10Mg AM](materials/profiles/alsi10mg-am.md)** |
| [![Open SS316L AM plots and sources](docs/assets/materials/steel-struts.jpg)](materials/profiles/ss316l-am.md)<br>**[SS316L AM](materials/profiles/ss316l-am.md)** | [![Open Inconel 625 AM plots and sources](docs/assets/materials/nickel-turning.jpg)](materials/profiles/inconel-625-am.md)<br>**[Inconel 625 AM](materials/profiles/inconel-625-am.md)** | [![Open GRCop-84 AM plots and sources](docs/assets/materials/copper-gyroid.jpg)](materials/profiles/grcop-84-am.md)<br>**[GRCop-84 AM](materials/profiles/grcop-84-am.md)** |
| [![Open 6061-T6 plots and sources](docs/assets/materials/milled.jpg)](materials/profiles/6061-t6.md)<br>**[6061-T6](materials/profiles/6061-t6.md)** | [![Open 6061-T6511 plots and sources](docs/assets/materials/extrusion.jpg)](materials/profiles/6061-t6511.md)<br>**[6061-T6511](materials/profiles/6061-t6511.md)** | [![Open C11000 plots and sources](docs/assets/materials/turned-copper.jpg)](materials/profiles/c11000.md)<br>**[C11000](materials/profiles/c11000.md)** |

[View every profile and temper](materials/profiles/README.md) · [More metals with exact records](materials/profiles/README.md#more-metals-with-exact-records) · [About the surface illustrations](docs/assets/materials/README.md)

**Open the interactive plots** with `osl.explore()` in Python or `opensolids explore "6061 AM"` in a terminal. Without Python, [download the standalone explorer](materials/explorer.html) and open it in a browser. On GitHub, choose **Download raw file**. Preview temperatures in °C, °F or K, then open a dataset to inspect the test records. The HTML contains the data, plots and source notices.

## Install and verify

From this checkout in a clean Python environment, run

```sh
python -m pip install .
python -m pip check
python -m opensolids verify
```

Version **0.5.0** bundles all runtime data in one wheel. Check `opensolids --version` before reproducing a result. For older installations with separate data packages, see [upgrading](packages/README.md) and [migration from 0.3](docs/migration/README.md).

## Start broad, then inspect the evidence

`osl.get` selects a **preliminary profile**. Each property can have a different test, treatment or source. For example, the [6061 AM profile](materials/profiles/6061-am.md) has a printed density estimate. Its conductivity at 300 K comes from a 6061-T6 fit with no specified manufacturing route.

```python
import opensolids as osl

al = osl.get("6061 AM")
print(al.available_properties(300))

result = al.estimate("k", 300)
print(result.value, result.units)
print(result.source.material, result.source.url)
print(result.proxy)       # Why another condition was used
```

The [T6](materials/profiles/6061-t6.md), [T6511](materials/profiles/6061-t6511.md) and [modified RAM2](materials/profiles/a6061-ram2.md) profiles have separate inputs. A plain `6061` lookup starts at T6. Use `osl.profiles(process="AM")` to list printed options.

| Goal | Call |
| --- | --- |
| Get a number in chosen units | `osl.get("RAM2").diffusivity(300, units="mm^2/s")` |
| See a temperature’s available values | `osl.get("CuCrZr AM").at(500)` |
| Stay with one dataset | `osl.get("6061 AM").estimate("k", 300, source="rong-6061")` |
| Explain an estimate | `osl.get("316L AM").estimate("E", 500, units="GPa")` |
| Find specific heat treatments and orientations | `osl.search("IN625", route="LPBF")` |
| Inspect raw observations and review holds | `osl.observations.bundled().find(material="SS316L")` |

Plain numbers mean kelvin. Profiles default to 298.15 K. A value can change source as temperature changes. Use [one source for a sweep](docs/profiles.md#stay-with-one-dataset) when you need comparable values. [How estimates work](docs/profiles.md) covers interpolation, room assumptions and missing values.

## Check an exact condition

At 25 °C there are five LPBF CuCrZr conductivity candidates. Specify which treatment you need. This example selects direct aging at 490 °C for 60 minutes with air cooling.

```python
import opensolids as osl
from opensolids.units import UREG

temperature = UREG.Quantity(25, "degC")
choices = osl.search("CuCrZr", route="LPBF", required_properties="k", temperature=temperature)
for item in choices:
    print(item.id, item.state)

result = osl.evaluate("cucrzr-lpbf-dat-zheng", "k", temperature, purpose="reference")
assert (result.value, result.units) == (326.53, "W/(m*K)")
assert result.uncertainty[0]["value"] == 0.40
assert result.row_ids == ("97ccb8b22fe6fcb9f451eecf",)
assert osl.point(result.row_ids[0], purpose="reference").value == result.value
print(result.as_dict())
```

[Zheng et al.](https://doi.org/10.3390/coatings16060705) report ±0.40 without identifying its statistical type. The trace keeps that distinction. This condition only supports the printed test point. A request for 300 K fails.

## Check availability before calculating

```python
import opensolids as osl

report = osl.coverage("IN718 AM", property_key="E", temperature=1073.15)
modulus = report["properties"]["E"]
assert modulus["status"] == "observations_only"
assert modulus["observations"]["matching"] == 6

tests = osl.observations.bundled()
bar = tests.get(specimen_id="IN_A_V_1", property="E", temperature=1073.15)
assert (bar.value, bar.unit, bar.method) == (142, "GPa", "dynamic_flexural")
print(bar.condition.orientation, bar.locator, bar.holds)
```

This is one bar’s dynamic flexural modulus. Its method and direction matter. The library does not use it as a generic static tensile modulus.

| Action | Python | Behavior |
| --- | --- | --- |
| Check a family | `coverage("Al6061-T6511", property_key="sigma_y")` | Separates references, observations, held data, unavailable temperatures and missing properties. |
| Choose a condition | `search("IN625", route="LPBF", required_properties="k")` | Returns candidates. A temperature filter requires all requested properties at every requested temperature. |
| Inspect support | `describe("in718-lpbf-as-deposited")` | Shows each property’s units, equation or exact temperatures, row IDs and sources. |
| Evaluate | `evaluate("ss316", "E", [40, 77], units="GPa", purpose="reference")` | Returns a trace with the resolved condition, inputs, data revision, sources and any range adjustments. |
| Inspect a test | `observations.bundled().find(material="SS316L", route="LPBF", held=False)` | Returns individual source results. `get` requires exactly one match. `discover` summarizes matching groups. |

Numeric test temperatures use absolute kelvin. Pass a single Pint quantity for other supported scales. The observation labels `"RT"` and `"unknown"` never match a numerical temperature. Unsupported requests fail by default. Exact reference tables have no interpolation, clamping or extrapolation. The [numerical contract](docs/numerics.md) details continuous-model policies, exact unit matching, array handling and strain references.

## Reference and observation coverage

These counts exclude the preliminary profiles. There are **81 numerical identities** with **460 exact reference points** and **21 NIST equations**. The [sixteen observation packs](docs/observations.md) contain **2,409 results** from 157 conditions and 34 source records. **217 are held** for reasons available on each record. Several outputs may come from the same specimen. These counts describe coverage. They cannot establish statistical independence or accuracy.

[Reference values and original units](materials/reference_points.csv) · [Supported temperatures](materials/property_coverage.csv) · [Observation methods and holds](docs/assets/data/observation_methods.csv)

<details>
<summary>Check the evidence and gaps for each alloy</summary>

| Material | Numerical reference support | Additional evidence and important gaps |
| --- | --- | --- |
| IN718 | LPBF conductivity, heat capacity, density and diffusivity at specific setpoints. Separate LPBF strength at 650 °C and two wire-arc orientations at 20, 650 and 1200 °C. | [Four vertical LPBF tensile bars](docs/tensile_observations.md) at 20 and 650 °C. [BAM dynamic moduli](docs/observations.md#one-bar-at-one-temperature) through 800 °C, [12 creep cases](docs/creep_observations.md) and [54 rotating beam tests](docs/bending_observations.md) including 16 runouts. Four inconsistent thermophysical cells in one 1000 °C row are excluded. Generic NIST data require `in718-nist`. |
| IN625 | Separate LPBF, DED and wrought conductivity series. LPBF strengths at 20 and 760 °C for two powders and three treatments. | [93 NIST AM Bench specimens](docs/ambench.md) have a room-temperature label. True and engineering stresses use different keys. [Six compression cylinders](docs/compression_observations.md) provide 57 values at 298, 523 and 773 K. |
| CuCrZr | Four LPBF treatment points at 25 °C plus a separate LPBF conductivity series. | [Room-temperature tension](docs/observations.md#six-additional-experimental-sources) keeps its original label. [Two further studies](docs/cucrzr_observations.md) separate processing, direction and temperature. Xie’s UTS conflicts at 600 °C. All three tensile results at 700 °C are held for ablation. [Two additional UTS values](docs/tensile_observations.md) are held because the plots disagree. |
| AlSi10Mg | Three stress-relieved LPBF orientations. Yield and UTS at 125, 250 and 450 °C. Elastic modulus only at 125 and 250 °C. | [T5 and rapid T6 tests](docs/tensile_observations.md) at 200 °C. [Nine thermal conditions](docs/thermal_observations.md) include 16 holds. [72 fatigue tests](docs/reversals_observations.md) count reversals. [Cryogenic studies](docs/cryogenic_observations.md) omit the exact printing process. All ten conductivity fits are held. |
| A6061-RAM2 | No strict numerical curve. See [preliminary profiles](materials/profiles/a6061-ram2.md) for the HIP + T62 thermal inputs and other treatments. | [20 K tensile tests and 77 K contraction](docs/cryogenic_observations.md). All ten conductivity fits remain on hold. |
| SS316L | [LPBF and cold-rolled conductivity](docs/decisions/ss316l.md) at 50 °C only. Separate DED conductivity at 25 °C and 100 °C steps from 100 to 1000 °C. | Dynamic moduli at selected temperatures up to 900 °C for LPBF and 800 °C for wrought. Density only at 24 °C. [Hot tension and creep](docs/service_observations.md) at 600 and 650 °C. [14 LPBF fatigue tests](docs/fatigue_observations.md) include one held interruption. |
| SS316 | [NIST](docs/nist.md) conductivity, specific heat and strain at 4–300 K, modulus at 8–294 K. Manufacturing route unspecified. | [Two wrought heats](docs/steel_observations.md) supply 59 conductivity observations. Both densities are held. No substitution for 316L or a dual grade. |
| C10100 | Annealed comparison disc conductivity at 300 and 873 K. Forming route unspecified. | [Fifteen disputed tensile results](docs/decisions/c101.md) are excluded. OFHC curves have their own identity and conductivity requires a specific RRR. |
| C11000 | No qualified numerical model in this edition. | Directional H2 sheet tests and [wire-deposited copper](docs/supplement_observations.md) with unknown test temperature. C11000 identifies the feed wire. Deposit chemistry is unverified and the upper result is held for a direction conflict. Three ETP indentation observations require grade confirmation. |
| 6061-T6 | NIST conductivity, specific heat and strain at 4–300 K, modulus at 2–295 K. Eight rod exposures give discrete hot tensile tests at 300 or 400 °F. | [Aerojet tests](docs/report_observations.md) retain product and temperature. LPBF 6061 without a verified temper remains separate. |
| 6061-T6511 | No tensile or thermal curve. Use the full alloy and temper. Bare `T6511` is ambiguous. | [Compression and hardness](docs/report_observations.md) at an initial 294 K. [Bare-bar tension](docs/supplement_observations.md) has no stated test temperature. |
| GRCop-42 / GRCop-84 | LPBF conductivity by series. GRCop-42 has separate low-temperature conductivity points from 40 to 200 K, elastic tests and tensile tests. | [Twelve room-temperature tensile groups](docs/tensile_observations.md) across both grades. The GRCop-42 strip has no 77 K result. [Cycled expansion data](docs/expansion_observations.md) include 96 mean coefficients. All 96 local slopes are held. |

A range in this table summarizes the study. Only a listed reference fit supports every temperature between endpoints.

</details>

The [priority matrix](materials/priority_coverage.csv) covers 12 family and route combinations across ten properties. It excludes unspecified routes from both AM and wrought scopes. **22** combinations have reference support, **23** have observation evidence only, **3** have held evidence only and **72** have no match. One value can populate a cell. The [review queue](docs/decisions/research_review.md) identifies six priority cells with measured leads in the local archive and 48 that need a new source.

## Command line

```sh
opensolids profiles --process AM
opensolids get "6061 AM" --temperature 300 --property k
opensolids get "RAM2" --describe
opensolids coverage "SS316L AM" --property sigma_y --temperature 600 --temperature-unit degC
opensolids search IN625 --route LPBF --property k --temperature 298.15
opensolids describe cucrzr-lpbf-dat-zheng
opensolids evaluate cucrzr-lpbf-dat-zheng k 25 --temperature-unit degC --purpose reference
opensolids observations --ambench --specimen-id 0-X.01-1 --property sigma_uts
opensolids observations --service --held --discover
```

Queries read installed data offline. The CLI emits JSON with escaped Unicode so redirected output preserves scientific symbols. Online source checks and local imports require separate staging paths. See the [data contribution guide](docs/contributing_data.md).

## Reliability and development

The [release checks](docs/release.md) compare the installed wheel with the source distribution, verify data digests and replay independent controls. The [migration report](docs/migration/README.md) explains why unsupported legacy lookups now fail. The optional historical research database is outside the wheel.

```sh
python -m pip install -e '.[dev,pdf,viz]'
python -m pytest -W error
python tools/profile_gate.py
python tools/profile_catalog.py --check
python tools/point_gate.py
python tools/nist_gate.py
python examples/12_export_material_catalog.py --check
python tools/catalog_explorer.py --check
```

**Use these results as references.** The package supplies no design allowables, certified engine-life predictions, qualification or statistical reliability guarantee. Recheck the source, lot, process, service environment and intended application.

[GPL-3.0-only software license](LICENSE) · [Source-specific data notices](NOTICE.md)
