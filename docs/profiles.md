# Find a metal and call a property

[Field guide](../materials/profiles/README.md) · [Plots](../examples/plots.md) · [Solver methods](solver.md) · [Upgrade from 0.8](migration/conditions.md)

## Select once

Use a familiar name if it identifies one condition. A **condition** records an alloy, its processing history and the specific material or test group for which the data apply.

```python
import opensolids as osl

wall = osl.get("IN718 as-deposited")
print(wall.id, wall.k(500))
print(wall.available_properties(500))
```

When several conditions match, `get` raises `AmbiguousMaterialError` with a tuple of IDs in `.candidates`. List the choices before selecting. No temperature or requested property breaks a tie.

```python
bars = osl.conditions("AlSi10Mg", process="LPBF", condition="stress_relieved")
for c in bars:
    print(c.id, c.orientation, c.properties)

bar = osl.get("AlSi10Mg", process="LPBF", condition="stress_relieved",
              orientation="0deg", source="curated-public-src:lc-lehmhus")
print(bar.id, bar.sigma_y(398.15, units="MPa"))
print(bar.identity.steps)
```

`process="AM"` and `process="conventional"` browse broad branches. `stock` is a search alias for conventional products. Use a specific route such as `LPBF`, `forged`, `rolled` or `extruded` when it matters. Unspecified routes and simulation inputs remain separate. A machined face is a surface detail. It does not tell you how the underlying metal was made.

`conditions` includes records with observations only, nominal data and held results. `profiles()` lists IDs with temperature-indexed numerical data. You can filter the list without using the first result as an automatic selection.

```python
for c in osl.conditions("CuCrZr", process="AM", property="k", temperature_range=(80, 293)):
    print(c.id, c.treatment, c.steps)
```

Search for a whole analysis when several inputs must work together. These two searches require k, cp and density on one condition, continuously from 400 to 700 K.

```python
wall_inputs = osl.conditions("IN718", analysis="transient_thermal", temperature_range=(400, 700))
assert wall_inputs == osl.conditions("IN718", properties=["k", "cp", "rho"], temperature_range=(400, 700))
for c in wall_inputs:
    print(c.id, c.kind, c.state)
```

With no range, the inputs must share at least one temperature. You can add `properties` to an `analysis` to require extra inputs. Matching entries may use published models. Review each condition before selecting it.

## Pick the level of detail

**Easy mode** is the default. **Engineering mode** exposes the same numerical rules and identity. Use `.identity`, `.datasets`, `.describe()` and `.estimate()` to inspect the process, units, source, test method, limits and hashes. A missing detail is unknown unless a source states otherwise. No matching based on nearest temperature, approximate processing parameters or a different temper occurs.

```python
m = osl.get("CuCrZr", process="LPBF", condition="direct_aged", source="lt-kim",
            mode="engineering", steps=[osl.Step("age", 773.15, 7200)])
assert m.id == "obs:lt-cucrzr-lpbf-da"
print(m.identity.as_dict())
print(m.identity.compatibility)
```

The selectors also accept `form`, `surface`, `variant`, `temper`, `orientation`, `build_direction`, `manufacturer`, `kind`, `pressure_Pa` and `parameters`. Parameters are exact name/value strings, including their source units. Steps must match the complete ordered cycle. `conditions` also accepts `family`, `numerical_only`, `property`, `nominal` and `temperature_range`. Use `conditions(family="Copper")` for the whole family. C10100, C11000, OFHC grades, CuCrZr and GRCop are distinct.

Use `m.identity.reported_designation` for the source's grade label and `m.identity.composition` for chemistry or a cited composition table. The chemistry description distinguishes nominal limits, feedstock, bulk and specimen values when reported. An empty field gives no composition. Matching designations never authorize pooling two lots.

With `source=` the selection is restricted to that source for all properties, observations and coverage checks. For example, `osl.get("study:ellis12-84-extruded", source="ellis00")` selects the thermal study alone. Omitting the filter permits the documented same-lot tensile study as well. The condition ID stays fixed. The revision and snapshot capture the restriction. `source=` on an individual property can narrow the selection further.

## Read an estimate

```python
r = wall.estimate("k", 500)
print(r.value, r.units, r.method)
print(r.basis_K, r.input_values, r.input_unit)
print(r.source.identifier, r.source.locator, r.source.url)
print(r.condition_id, r.dataset_hash, r.numerical_hash)
print(r.evidence, r.rights)
```

`r.records()` retrieves the contributing released reference or observation rows where row IDs exist. An equation or standalone publication can have no separate rows. Use `r.source`, `r.citation` and `r.evidence` in that case. For individual specimens and holds use `m.observations(include_held=True)`. Held rows stay ineligible for evaluation.

## Know the units

Pass plain kelvin, a NumPy array of kelvin, or one absolute Pint quantity. Use the original temperature quantity for exact setpoints. Rounding a Celsius or Fahrenheit conversion in advance can move a request off the point. The default temperature for ordinary lookups is 298.15 K. It receives the same checks as any explicit temperature.

```python
from opensolids.units import UREG

print(wall.cp(UREG.Quantity(200, "degC"), units="J/(g*K)"))
print(wall.value("diffusivity", [473.15, 500], units="mm^2/s"))
```

[Property directory](../materials/profiles/properties.md) lists SI units. A strain of 0.01 means 1%. `alpha` is an instantaneous coefficient, `alpha_mean` is an interval mean and `eps_th` is a length change divided by the reference length. Static, dynamic and method-unspecified elastic moduli have separate keys.

When a study publishes a one-sided 95% regression limit, `m.estimate(key, T).lower_95` uses the same units as the reading. Its `lower_95_kind` explains the interpretation. It is separate from specimen scatter, method uncertainty and supplier limits.

Use `m.sigma_y_02(T)` for a confirmed 0.2% offset or proof strength. It selects the same record and hash as `m.sigma_y(T)` only where the definition is explicit. `m.check_coverage(..., properties=["sigma_y_02"])` reports `offset_not_confirmed` for an unspecified yield definition. The property list and `m.at(T)` include both names if the offset is confirmed. Use `dataset_hash` to avoid counting the same strength twice. In a reading, `property_key` is the requested name and `source_property_key` is the stored key. Check `analyses["yield_02"]` for the narrower question. `stress_at_005` is stress at 0.5% total strain. No conversion between these definitions is assumed.

## Check availability

```python
report = bar.check_coverage(
    temperature_range=(80, 700),
    properties=["k", "cp", "rho", "E", "nu", "eps_th", "sigma_y"],
    require_continuous=True, allow_proxies=False,
)
print(report["properties"]["sigma_y"]["points_K"])
print(report["common"]["missing_K"])
print(report["analyses"]["linear_elastic"]["missing_properties"])
```

Each property has its full domain, the supported intervals and isolated points inside the request, the exact complement, internal gaps, branch discontinuities, reasons, source limitations and available uncertainty. Closed singletons count only at that temperature. A gap includes its endpoint only where `include_min` or `include_max` is true. `status` describes continuous support. With `require_continuous=False`, `supported` instead checks **only the two endpoints**. Any holes remain visible. Check each temperature of a discrete load path with `sweep`.

`common` intersects the requested properties. Each entry of `analyses` checks only its own dependencies. Steady conduction needs k. Transient conduction adds cp and density. Isotropic linear elasticity requires static E and ν, and the thermoelastic check adds reported free strain. Yield requires a supported yield value. Elastoplastic, fatigue, creep, stress rupture and creep–fatigue checks require additional model inputs. See [model limitations](mechanics.md). No report certifies phase stability, lifetime or suitability for a component.

`phase_events` lists reported transition intervals the request touches (`intersects`) or lies entirely above (`above`). Endpoints count. A liquid measurement can have full numerical coverage above a melting range. Check the phase before using it. An empty list gives no assurance about unreported transitions, aging or service life.

Check `common["model_inputs"]` or the corresponding field of an analysis before accepting numerical coverage. It lists dependencies supplied by a simulation, published survey model or user model. Each property gives its `basis` and `simulation_input` flag. For example, the [DLR panel](studies.md#dlr-copper-tests-and-model) uses an assumed Poisson ratio and a modulus calibrated to cyclic data. Its parameter set can reproduce the simulation inputs. It cannot establish a measured static elastic pair.

[Compare analyses by condition](../materials/profiles/analyses.md) · [Download all analysis checks](../materials/analysis_coverage.csv)

## Trace a temperature sweep

```python
for t, item in zip([293, 293.01, 293.15], m.sweep("k", [293, 293.01, 293.15], missing="none")):
    print(t, item.value if item else "gap")
```

An ordinary scalar, array or sweep raises `NoEstimateError` on an unsupported temperature. `missing="none"` in a sweep preserves order, duplicates and gaps. Unknown property names, incompatible units and bad inputs still raise. `.at(T)` returns just the supported readings at that temperature. `.nominal(key)` returns a reported value that lacks a usable temperature. It cannot fill a missing point. Use `osl.conditions("AlSi10Mg", property="k", nominal=True)` to find those reports separately. A nominal search rejects temperature ranges.

```sh
opensolids conditions AlSi10Mg --property k --nominal
opensolids get study:eos-alsi10mg-m290-30-t6-h --property k --nominal
```

## Stay with one dataset

The condition is fixed independently of the solver state. If a property has several segments they must be disjoint, share the same documented source and use the same reference convention. `interpolation="native"` uses the documented interpolation or published formula. `interpolation="point"` restricts tables to reported temperatures and preserves valid equations. Unverified strength interpolation is disabled.

In a dataset or exported snapshot, use `method` for the effective evaluation rule. The `points_only` field records an explicit restriction. A false value alone says nothing about interpolation. For example, tensile strengths can already have `method="point"` because of the test type. Use `check_coverage` to inspect the actual intervals.

```python
strict = osl.get(wall.id, interpolation="point")
assert strict.sweep("k", [473.15, 500], missing="none")[1] is None
print(wall.estimate("k", 500, source="curated-public-src:ni-718-thermal"))
ambient = osl.get(bar.id, source="lc-lehmhus")
print(ambient.nominal("E", units="GPa"))
```

For strict registry references, use [material and evaluate](lookups.md#check-an-exact-condition). For your own measurements, assumptions or a deliberately mixed sensitivity case, see [custom inputs](solver.md#custom-inputs).

## Save and restore

```python
import json

saved = json.dumps(wall.snapshot(), allow_nan=False)
again = osl.restore(json.loads(saved))
assert again.id == wall.id and again.revision == wall.revision
assert again.k(500) == wall.k(500)
```

Store the JSON alongside the exact distribution, dependencies, units and simulation inputs. Restoration checks the digest, version, definitions and current source pins. A digest detects changes, it does not authenticate an untrusted author. [Historical runs](migration/conditions.md) use their original version.

## Use with scripts and assistants

```sh
opensolids conditions CuCrZr --process LPBF --property k --range 80 293
opensolids conditions IN718 --analysis transient_thermal --range 400 700
opensolids conditions IN718 --property k --property cp --property rho --range 400 700
opensolids get obs:lt-cucrzr-lpbf-da --property k --temperature 77
opensolids sweep obs:lt-cucrzr-lpbf-da k 293 293.01 293.15 --missing none
opensolids check-coverage ref:in718-lpbf-as-deposited --range 400 900 --properties k cp rho
opensolids snapshot ref:in718-lpbf-as-deposited
```

JSON is written to standard output. Read errors from standard error and check the exit status. [Automation guide](../llms.txt) · [Offline plots and downloads](explorer.md).
