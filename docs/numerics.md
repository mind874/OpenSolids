# Numerical reference evaluations

This page describes exact conditions and reference equations. For preliminary estimates that can include multiple sources, start with [`opensolids.get`](profiles.md). Its interpolation, proxy and ambient rules apply only to profiles.

Use `opensolids.evaluate` or `Material.evaluate` to retain a trace. The required purpose is `"reference"`. A design allowable request raises `ValueError`. For original experimental observations, see the [observation API](observations.md).

```python
import json
import opensolids as osl
from opensolids.units import UREG

material = osl.material("nist-cryo:stainless-steel-316")
answer = material.evaluate(
    "E", UREG.Quantity([40, 50, 80], "K"),
    purpose="reference", units="GPa",
)
print(answer.value, answer.units)
print(answer.data_revision, answer.code_version)
saved = json.dumps(answer.as_dict(), allow_nan=False)
```

`material.E(T, units="GPa")` and `material.curve("E")(T, units="GPa")` return just the numerical result. These shortcuts use the same input validation, policy, model and source checks. Choose `evaluate` for adjustments that need a recorded mask. See the [NIST fits](nist.md) for the branch choices in this example.

## Inputs and failures

- Plain real numbers, rectangular lists or tuples and NumPy numeric arrays mean absolute kelvin. One Pint quantity can carry a scalar or the entire array in a standard absolute temperature unit. The loader checks registry definitions for kelvin, recognized SI prefixes of kelvin, Celsius, Fahrenheit, Rankine and correctly defined Réaumur. Custom or overridden scales are rejected. Convert separately unitized elements into a single quantity first. Use `UREG.Quantity(25, "degC")` for 298.15 K.
- Temperature differences, non-temperature dimensions, booleans, strings, masked arrays, object arrays, complex values, nonfinite numbers and temperatures below absolute zero are rejected. A kelvin difference already stripped of its interval marker is indistinguishable from an absolute kelvin value. Logarithmic fits require positive temperature.
- Scalars and zero-dimensional arrays return Python floats. Arrays retain their shape, including empty dimensions. Outputs are read-only float64 arrays. No partial vector is returned on failure. Strict range errors identify every offending coordinate and kelvin value by dependency.
- Direct results default to the curve's units. Derived results default to SI. `units=` accepts compatible multiplicative Pint units, including `"MPa"`, `"mm^2/s"`, `"ppm/K"`, `"percent"` and `"1"` where appropriate. Mismatched dimensions, angular units, nonlinear conversions and detected numerical overflow or underflow fail. Integers that cannot be represented exactly in float64 are refused. Fractions and wider floating types must match the binary64 value or its shortest round-trip decimal spelling.
- Missing properties raise `KeyError`. Invalid requests and unsupported temperatures raise `ValueError`. A withdrawn handle raises `WithdrawnError`, a subclass of `KeyError`. A previous result is a historical snapshot. Re-evaluate against an active registry before relying on it.

When using the CLI, a temperature must survive a decimal to float64 to decimal round trip without changing the reading. For example, `77.000` and `7.7e1` both match 77, while `77.000000000000001` fails. Python float literals may already have rounded before OpenSolids sees them. Preserve the original coordinate, unit and row ID when reproducing a measurement. Spell options out in full. The CLI refuses a second single-valued selector. `search` accepts repeated `--property` and `--temperature` options.

## Domains and migration

Since version 0.4, the reference interface defaults to `policy="raise"`. Earlier implicit endpoint clipping can change an apparent success into a refusal. Inspect `material.available_properties()`, then `curve.valid_T_min`, `curve.valid_T_max`, `curve.temperatures` and `curve.dependencies`. A recommended interval is descriptive. The valid interval is closed. For a nonempty request, `curve.supports(T)` checks the native temperature domain and any default integration reference. A calculation can still fail a numerical check.

| Request | Behavior |
| --- | --- |
| Strict or omitted policy | Every requested point must belong to the supported domain. |
| `policy="clamp"` | For continuous intervals, move the target once to the nearest endpoint of the common domain. The trace retains both temperatures and the `clamped` mask. |
| `policy="extrapolate"` | Outside the valid interval, the direct record must specify both `extrapolation_T_min` and `extrapolation_T_max` in kelvin. They must enclose and extend the valid interval. Reject requests beyond those limits. The trace supplies the `extrapolated` mask. |
| Singleton or discrete measurements | Only exact points are accepted under every policy. A discrete model has strictly increasing `temperatures` and corresponding `values`. Its endpoints match the declared limits. `curve.temperatures` lists the actual support. |
| Piecewise or derived property | Extrapolation beyond the domain is unavailable. Every piecewise join needs exactly one owner. A default branch must be last and reachable. |

Pass a temperature quantity in its original scale. For example, `UREG.Quantity(77, "degF")` and `UREG.Quantity(25, "degC")` both select the 298.15 K point. Exact comparisons use the published coordinate expressed in the requested scale. Adjacent representable temperatures are distinct. A continuous query on the far side of a boundary is kept on that side even if raw unit conversion rounds to the boundary. Preconverting with arithmetic or `.to("K")` can round differently. Numeric kelvin must match `curve.temperatures` exactly at discrete points. The observation archive instead uses its stored 12-place kelvin coordinate. No nearest-point tolerance is applied. For a released row ID, `osl.point(row_id, purpose="reference")` retrieves the exact point directly.

## Derived values and references

A direct record takes precedence. Implicit derivations require continuous inputs on a common domain with matching condition identifiers. Conflicting route, grade, orientation, surface, form or treatment labels disable implicit derivation. The provider is responsible for confirming physical compatibility. A discrete series never supplies an implicit derived curve.

- Diffusivity uses `k / (rho * cp)` after converting each operand to SI. If a record expressly supplies positive `density_ref` in kg/m³ and lacks a density curve, the trace identifies a constant-density assumption. That scalar supplies no measured density curve. Missing or disjoint operands disable the derivation.
- A direct engineering strain fit retains its native reference and fit residual. For another scalar reference R within the model domain, OpenSolids converts strain to dimensionless units and evaluates `(ε(T) − ε(R)) / (1 + ε(R))`. The reference itself is never clipped. Rebasing a discrete observation is unsupported.
- Integration requires a local engineering strain derivative. A sourced α curve needs `metadata.alpha_definition = "engineering_derivative"` and an in-range `reference_temperature` in kelvin. Integration uses the declared length normalization and adjusts the denominator when rebasing. A supplied secant or unknown coefficient has no automatic integral. Unsourced synthetic inputs default to an engineering derivative normalized at the requested reference, with 293.15 K as the default when the record omits a reference.
- The full interval including the reference must be supported. The integrator divides it at knots and branch boundaries. It uses polynomial quadrature on direct polynomial, linear and PCHIP segments and adaptive quadrature for other continuous representations. Any nonconvergence rejects the request.

## Reading a trace

The immutable result records the lookup query, resolved material, property, policy, temperature arrays, reference, applicable sources including registered ancestors, code version and data revision. The `provenance` mapping includes material metadata, nominal limits, model types, operand source IDs, normalization scales, native units and thermal reference handling. The provider supplies its revision. A standalone synthetic material receives a digest of its local snapshot.

When a discrete record supplies the printed temperature, value or uncertainty alongside its normalized value, the loader checks agreement in the declared units. Temperatures must reproduce the exact converted knot. Printed property values and absolute uncertainty magnitudes allow a relative rounding tolerance of 10⁻¹³.

Discrete `evidence` and `row_ids` follow flattened row-major query order, preserving repeated points. Where a source supplies numerical uncertainty in SI, `uncertainty` contains the corresponding entries converted to result units, with the reported definition and text retained. Missing entries stay `None`. If none are available, the field is `None`. Fit errors stay in source metadata. The evaluator infers no confidence level, combines no independent errors and assigns no uncertainty to an arbitrary interpolation or derived quantity.

Copies of live equation handles retain the original bounds and withdrawal checks. Pickling a live guarded model is refused because a detached model could miss a withdrawal. Save the result instead. `as_dict()` returns a detached JSON-ready copy. Preserve the exact package and data revision with every saved analysis. [Numerical regression tests](../tests/unit/test_numeric_contract.py) cover boundaries, mixed units, shape preservation, model validation, reference changes, withdrawal and source traces.
