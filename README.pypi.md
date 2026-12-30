# OpenSolids

Use OpenSolids to look up metals by name, compare properties at a temperature and trace each result to its source. The Python library works offline.

Version 0.5.0 includes 22 preliminary material profiles, 460 exact reference points, 21 NIST fits and a separate catalog of 2,409 experimental results. The observation catalog keeps 217 review holds visible. No result establishes a design allowable or certifies an engine component.

## Installation

Use a clean Python 3.11+ environment. Install only the root distribution and verify its packaged data.

```sh
python -m pip install opensolids
python -m opensolids verify
```

Upgrading from 0.3 with separately installed data packs? Follow the [migration and repair instructions](https://github.com/mind874/OpenSolids/blob/main/packages/README.md#migrating-existing-environments) to avoid overlapping files.

## Explore the plots

Run `opensolids explore` in a terminal or call `osl.explore("6061 AM")` after importing OpenSolids. The included HTML opens in your browser. It works offline and needs no server. Use `opensolids explore --url-only` to get its local address.

## Pick a metal

```python
import opensolids as osl

metal = osl.get("Inconel 718 AM")
print(metal.k(500))  # W/(m·K) at 500 K
print(metal.at(500))

aluminum = osl.get("6061 AM")
result = aluminum.estimate("k", 300)
print(result.value, result.units, result.proxy)
print(result.source.condition, result.source.url)
```

[Browse the materials and plots](https://github.com/mind874/OpenSolids/blob/main/materials/profiles/README.md) or use `osl.profiles(process="AM")`. A bare number means kelvin. The default is 298.15 K. A preliminary profile can use different treatments, room assumptions or model inputs for different properties. The [profile guide](https://github.com/mind874/OpenSolids/blob/main/docs/profiles.md) covers sources, warnings and gaps. For example, `6061 AM` uses a T6 fit for conductivity at 300 K. `A6061-RAM2` has a separate recipe.

## Find a material condition

```python
import opensolids as osl
from opensolids.units import UREG

t = UREG.Quantity(25, "degC")
for item in osl.search("CuCrZr", route="LPBF", required_properties="k", temperature=t):
    print(item.id, item.state)

result = osl.evaluate("cucrzr-lpbf-dat-zheng", "k", t, purpose="reference")
assert result.value == 326.53
print(result.units, result.row_ids, result.uncertainty)
print(result.as_dict())
```

The selected treatment is direct aging at 490 °C for 60 minutes with air cooling. Its conductivity applies at the published 25 °C test point. A neighboring temperature raises an error. Use `osl.describe(id)` to inspect temperatures, units and sources.

## Inspect an observation

```python
import opensolids as osl

availability = osl.coverage("IN718 AM", property_key="E", temperature=1073.15)
assert availability["properties"]["E"]["status"] == "observations_only"
tests = osl.observations.bundled()
observation = tests.get(specimen_id="IN_A_V_1", property="E", temperature=1073.15)
assert observation.method == "dynamic_flexural"
print(observation.value, observation.unit, observation.holds)
```

For an original record use `find` or `get`, which preserve method, specimen and review status. Selected unheld observations can contribute to a separate estimate. The labels `RT` and `unknown` remain distinct from numerical temperatures.

## Moving from 0.3

The reference interface defaults to strict temperature checks. Out-of-range queries, ambiguous conditions and missing properties may now fail where an older installation supplied a clipped or mixed-source value. An unqualified grade does not imply an AM route. Specify 316 or 316L, C10100 or C11000, and 6061-T6 or 6061-T6511 explicitly. Use a separate RRR selection for OFHC conductivity.

See the [catalog and examples](https://github.com/mind874/OpenSolids#readme), [migration guide](https://github.com/mind874/OpenSolids/blob/main/docs/migration/README.md) and [numerical checks](https://github.com/mind874/OpenSolids/blob/main/docs/release.md).

The software is licensed under GPL-3.0-only. See the included LICENSE and NOTICE.md for source-specific data terms and adaptations.
