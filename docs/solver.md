# Use a fixed condition in a solver

[Python API](profiles.md) · [Model bounds](mechanics.md) · [Exact registry numerics](numerics.md) · [Coverage matrix](../materials/condition_coverage.csv)

For measurement-based work, inspect `model_inputs` on the requested analysis and the evidence for each property. A numerical model can supply a parameter without a corresponding static test. For example, `study:thiede19-cucrzr-tmf` contains a cyclic calibration and an assumed ν. Keep it distinct from the source plate regressions and tensile tests.

## Validate once and reuse

```python
import numpy as np
import opensolids as osl

wall = osl.get("ref:in718-lpbf-as-deposited")
check = wall.check_coverage((400, 900), ["k", "cp", "rho"])
if not check["analyses"]["transient_thermal"]["supported"]:
    raise ValueError(check["common"]["missing_K"])

k = wall.curve("k")
t = np.linspace(400, 900, 1000).reshape(20, 50)
field = k(t)
print(k.condition_id, k.dataset_hashes)
print(k(500), k.derivative(500))
print(k.integral(400, 900))                  # W/m
print(wall.enthalpy([500, 700], reference_K=400))  # J/kg
```

The callable keeps the original bounds, property, interpolation rule, revision, guards and output unit. It stores no last temperature, cursor or mutable result array. Reuse one selection across threads and calls. Scalars return floats and arrays keep their input shape. Arrays are read-only. Copy before updating an external solver buffer. Use chunks for meshes that exceed memory. Per-point `estimate` and `sweep` objects carry evidence and cost more than numeric arrays.

**Derivatives.** `m.derivative(key, T)` and `curve.derivative(T)` differentiate with respect to kelvin. Choose `side="left"` or `"right"` at a corner. At a discontinuous equation join only the owning branch's one-sided derivative is available. An isolated point has no derivative.

**Integrals.** `integral` accepts broadcastable bounds, reverses sign when swapped and refuses paths through gaps or discontinuities. Linear and interval-mean expansions use analytic pieces, as do direct polynomial models. Remaining equations use bounded quadrature with two orders as a consistency check. `conductivity_integral` integrates k dT. `enthalpy` integrates sensible heat capacity relative to the given reference. Neither function models phase change or supplies latent heat.

**Expansion.** `thermal_strain(T)` reads the reported or explicitly derived strain relative to the source's length. To rebase a supported curve to another supported temperature, supply `reference_K`. The length ratio gives (ε₂ − ε₁)/(1 + ε₁). An interval-mean coefficient multiplies the difference from its own reference temperature. Never integrate it as instantaneous expansion. When integrating `alpha` instead, supply a reference and choose `convention="engineering"` for a coefficient per initial length or `"logarithmic"` for one per current length. Verify the source definition first.

```python
al = osl.get("ref:al-6061-t6")
print(al.thermal_strain(200, reference_K=250))
print(al.derive("alpha", 200, convention="logarithmic", units="ppm/K").value)
print(al.derive("alpha_mean", 200, units="ppm/K").value)
print(wall.derive("diffusivity", 500, units="mm^2/s").as_dict())
```

For [tangent and secant expansion](https://doc.comsol.com/6.4/doc/com.comsol.help.sme/sme_ug_modeling.05.168.html), `derive("alpha_mean", T)` divides the reported free strain ε by T − Tref and refuses the zero span. `derive("alpha", T, convention="engineering")` differentiates ε per unit reference length. The logarithmic convention gives (dε/dT)/(1 + ε) per unit current length. These are slopes of the chosen representation. Differentiation can amplify measurement and digitization errors. Point data alone supply no tangent. At internal table knots choose `side="left"` or `"right"` and inspect the adjacent reading in `slope_support`.

`derive` reports its formula and inputs. The diffusivity relation assumes a common effective volume basis. Isotropic shear and bulk modulus require explicit `isotropic=True`, static E and static ν for the same condition. These extra calculations leave the directly supported keys and coverage report unchanged. See [isotropic elasticity](https://docs.itascacg.com/itasca910/common/models/elastic/doc/modelelastic.html) and the [transport relation](https://gen3csp.gatech.edu/inconel-alloy-625/).

## Custom inputs

These arbitrary values illustrate the API only. Keep a stable source identifier and record the actual test method, cycle, direction, limits, rights and units for real inputs.

```python
test = osl.custom(
    "Example coupon",
    [osl.table("k", [300, 400], [10, 15], method="linear"),
     osl.table("k", [500, 600], [20, 21], method="linear")],
    process="LPBF", condition="experimental", source="synthetic-example",
    orientation="Z", parameters={"layer": "30 µm"},
)
assert test.k(350) == 12.5
assert not test.check_coverage((300, 600), ["k"])["supported"]
assert osl.restore(test.snapshot()) == test
```

The default `table` method is `point`. Use `linear` explicitly for justified segments. Supply the property unit as the fourth argument and use separate tables for gaps. Strength and failure tests stay discrete. An uncertainty vector uses the same units as the property and requires `uncertainty_kind`. `n` is the sample count if known.

```python
case = osl.composite(
    "Sensitivity case only",
    {"k": test, "cp": wall},
    assumptions="Deliberately vary conductivity while keeping the 718 heat capacity.",
)
assert case.estimate("k", 350).component_id == test.id
assert not case.check_coverage((350, 400), ["k", "cp"])["supported"]
trial = case.check_coverage((350, 400), ["k", "cp"], allow_proxies=True)
assert trial["supported"] and not trial["condition_compatible"]
```

A composite chooses the entire property from each declared component, including all gaps. It has a separate content-based ID, keeps the assumptions and component hashes, and issues a warning on direct numerical access. `allow_proxies=True` admits that experimental selection for a coverage calculation. It never creates a fallback on a regular material. Local definitions cannot overwrite the packaged catalog.

## Performance

Median timings for the installed 0.9.0 wheel on one arm64 macOS machine, Python 3.11.16, NumPy 2.4.6. Each row evaluates conductivity. Five timed repetitions follow a warm-up. Both varying-temperature scalar paths use the same 10,000 temperatures covering the domain. The repeated column holds the input at the midpoint. Vector time includes result allocation for one million float64 temperatures.

| Condition | Direct µs/call | Prepared µs/call | Repeated µs/call | Vector ms/million |
| --- | ---: | ---: | ---: | ---: |
| Kim direct-aged CuCrZr, 8–293 K | 4.53 | 1.53 | 1.53 | 3.95 |
| Thiede plate fit, 300–1000 K | 14.00 | 0.35 | 0.36 | 2.65 |
| NIST 6061-T6, 4–300 K | 35.07 | 3.41 | 3.44 | 12.36 |
| NIST OFHC RRR 100, 4–300 K | 44.07 | 3.41 | 3.45 | 13.42 |

Each input or output vector occupies 8,000,000 bytes. Temporary arrays depend on the model. These timings exclude import, catalog initialization, plotting and evidence lookup. Hardware, libraries and mesh shape affect the result.

```sh
python tools/benchmark_conditions.py --count 1000000 --scalar 10000 --repeat 5
```

The [benchmark](../tools/benchmark_conditions.py) verifies vector equality against direct calls, compares scalar and vector samples, and rejects immediate exterior neighbors. [Raw measurements](decisions/benchmark-0.9.0.json) include the numerical dataset hashes. The samples agreed exactly on this machine. Floating-point implementations on other platforms can differ. [Solver tests](../tests/unit/test_condition_solver.py) check each linear segment against endpoint means, slopes and trapezoid areas. They also exercise independent quadrature, derivatives, discontinuities, boundaries and concurrent calls.
