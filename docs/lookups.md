# From a profile to a source

[OpenSolids](../README.md) · [Python guide](profiles.md) · [Coverage by alloy](coverage.md) · [Examples](../examples/README.md)

| What do you need? | Where to start |
| --- | --- |
| A value with its condition and source | [Selection](#start-broad-then-inspect-the-evidence) |
| A published value for a specific heat treatment | [CuCrZr at 25 °C](#check-an-exact-condition) |
| A test method, specimen or review decision | [Inconel 718 at 800 °C](#check-availability-before-calculating) |
| JSON for a script | [Command line](#command-line) |

## Start broad, then inspect the evidence

`osl.conditions` finds alternatives. `osl.get` requires one condition. Filter by process, treatment or study, then reuse the returned object. [6061](../materials/profiles/al6061.md) and [modified RAM2](../materials/profiles/a6061-ram2.md) have separate lists.

```python
import opensolids as osl

for option in osl.conditions("CuCrZr", process="LPBF"):
    print(option.id, option.state)

part = osl.get("obs:lt-cucrzr-lpbf-da")
result = part.estimate("k", 77)
print(part.id, result.value, result.units)
print(result.source.url, result.source.locator)
print(result.records())
```

Plain numbers mean kelvin. Check temperature support before running a [sweep](profiles.md). A missing point stays missing. See the [plot gallery](../examples/plots.md) for comparisons of independent studies.

## Check an exact condition

Five laser powder bed fusion (LPBF) records give [CuCrZr conductivity at 25 °C](../materials/material_sources.md#cucrzr). Four come from one study. The plot shows how much the choice of heat treatment matters even within that study.

[![CuCrZr conductivity at 25 °C in W/(m·K). As-built 122.01, solution treated 192.03, solution treated and aged 310.58, directly aged 326.53.](assets/plots/cucrzr-treatments.svg)](../materials/material_sources.md#record-cucrzr-lpbf-dat-zheng)

Redrawn from [Zheng et al., Table 4](https://doi.org/10.3390/coatings16060705) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The paper reports ± values without specifying the statistical measure.

Use the ID for the treatment you need. This example selects direct aging at 490 °C for 60 minutes with air cooling.

```python
import opensolids as osl
from opensolids.units import UREG

temperature = UREG.Quantity(25, "degC")
choices = osl.search(
    "CuCrZr", route="LPBF", required_properties="k", temperature=temperature
)
for item in choices:
    print(item.id, item.state)

result = osl.evaluate("cucrzr-lpbf-dat-zheng", "k", temperature, purpose="reference")
assert (result.value, result.units) == (326.53, "W/(m*K)")
assert result.uncertainty[0]["value"] == 0.40
assert result.row_ids == ("97ccb8b22fe6fcb9f451eecf",)
assert osl.point(result.row_ids[0], purpose="reference").value == result.value
print(result.as_dict())
```

The trace preserves the reported ±0.40 and its unspecified type. Only the published test temperature is supported for this condition. A request for 300 K fails.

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

### Select a condition and inspect individual tests

```python
import opensolids as osl

# Distinguish missing properties, unsupported temperatures and held results.
coverage = osl.coverage("Al6061-T6511", property_key="sigma_y")

# A temperature filter requires every property at every requested temperature.
matches = osl.search("IN625", route="LPBF", required_properties="k")

# Inspect units, temperatures, row IDs and sources before using a condition.
record = osl.describe("in718-lpbf-as-deposited")
trace = osl.evaluate("ss316", "E", [40, 77], units="GPa", purpose="reference")
print(trace.as_dict())

# find returns individual results, get requires one match and discover groups them.
tests = osl.observations.bundled()
readings = tests.find(material="SS316L", route="LPBF", held=False)
```

Numeric test temperatures use absolute kelvin. Pass a single Pint quantity for other supported scales. The observation labels `"RT"` and `"unknown"` never match a numerical temperature. Unsupported requests fail by default. Exact reference tables have no interpolation, clamping or extrapolation. The [numerical contract](numerics.md) details continuous-model policies, exact unit matching, array handling and strain references.

## Command line

```sh
opensolids profiles --process AM
opensolids profiles --process conventional
opensolids sweep obs:lt-cucrzr-lpbf-da k 200 250 400 --missing none
opensolids get obs:lt-cucrzr-lpbf-da --temperature 77 --property k
opensolids get ref:in718-nist --describe
opensolids check-coverage obs:lt-cucrzr-lpbf-da --range 8 293 --properties k cp
opensolids coverage "SS316L AM" --property sigma_y --temperature 600 --temperature-unit degC
opensolids search IN625 --route LPBF --property k --temperature 298.15
opensolids describe cucrzr-lpbf-dat-zheng
opensolids evaluate cucrzr-lpbf-dat-zheng k 25 --temperature-unit degC --purpose reference
opensolids observations --ambench --specimen-id 0-X.01-1 --property sigma_uts
opensolids observations --service --held --discover
```

`sweep` takes the profile name, property and one or more temperatures. It preserves order. Use `--temperature-unit degC` for Celsius inputs, `--units` for output units and `--source` to pin one dataset. The default rejects a gap. With `--missing none`, a missing estimate becomes JSON `null`.

Queries read installed data offline. The CLI emits JSON with escaped Unicode so redirected output preserves scientific symbols. Online source checks and local imports require separate staging paths. See the [data contribution guide](contributing_data.md).
