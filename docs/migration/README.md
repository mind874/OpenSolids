# Migrating to OpenSolids 0.5

OpenSolids 0.5 adds [preliminary profiles](../profiles.md) for quick comparisons. Try `osl.get("6061 AM").at(300)` for the estimates available at 300 K. A profile may borrow a conventional property and marks each substitution in the result. Existing `material` and `evaluate` calls never opt into those approximations.

The reference interface retains the stricter behavior introduced in 0.4. A numerical result identifies a condition, its source and valid temperature support. Some 0.3 calls now raise an exception. **Do not treat the first search result as an automatic replacement.**

## Upgrade the environment

Install the root distribution in a clean Python environment and run `python -m opensolids verify`. Version 0.5 requires Pint 0.25.3 or later. Pint 0.23 can pass dependency checks alongside NumPy 2 and fail during import. Old standalone data packages can still claim files replaced during an upgrade. Follow the [repair procedure](../../packages/README.md#migrating-existing-environments) before reusing such an environment.

## Update existing scripts

| Old call or assumption | Reference behavior in 0.5 | Recommended action |
| --- | --- | --- |
| `material("IN718")`, `"CuCrZr"` or `"AlSi10Mg"` | A generic family cannot choose among manufacturing histories. | Call `search` and select the documented condition. Choose `in718-nist` only for the route-unspecified NIST reference. |
| `"SS316L"`, `"316L AM"` or `"316/316L"` | All are distinct from the Type 316 reference. | Select a DED condition for conductivity or a [specific LPBF or rolled series](../decisions/ss316l.md) at 50 °C. Inspect observations separately. |
| `"T6511"` | A temper alone leaves the alloy unresolved. | Use `coverage("Al6061-T6511")` for the presumed alloy. Keep heat-treated 6061-T6 and LPBF 6061 separate. |
| `material("C101")` or `material("C110")` | Generic grades resolve to no numerical model. | Inspect `c101-annealed-krishna` for the two annealed disc points. C110 observations have their own methods and limits. |
| `material("ofhc").k(T)` | Conductivity needs an explicit RRR selection. | Use a supported RRR identity only when that selection is justified. |
| Implicit clipping | `policy="raise"` is the default. Invalid strict vectors fail as one request. | Check `curve.supports(T)` before calculating. Handle a domain error explicitly. A discrete table never clips or extrapolates. |
| Implicit strength from a handbook | The MIL-HDBK-5 provider ships empty. | See the [retired IDs](../../materials/retired.csv). A local import is staged for review. It cannot activate an old record. |
| Strain assumed to be zero at 293.15 K | NIST uses a 293 K reference and retains small fit residuals. | Read `reference_temperature_K`. Request an explicit supported `T_ref` when rebasing. |
| Row counts as specimen counts | One test can contribute many rows. | Use specimen, condition, source, test definition and loading history together. Retain the revision with each result. |

The ordinary numerical shortcuts remain available. Use `evaluate` to retain the full trace.

```python
import opensolids as osl
from opensolids.units import UREG

matches = osl.search(
    "IN718 AM", route="WAAM", orientation="horizontal",
    required_properties=["sigma_y", "sigma_uts"],
    temperature=UREG.Quantity(650, "degC"),
)
assert [m.id for m in matches] == ["in718-waam-horizontal"]
trace = osl.evaluate(matches[0].id, "sigma_y", UREG.Quantity(650, "degC"),
                     purpose="reference", units="MPa")
print(trace.evidence[0]["locator"], trace.value, trace.units)
```

Pass the **original temperature quantity** to the API. Both 25 °C and 77 °F match 298.15 K. A value rounded by a previous conversion can miss an exact coordinate. For archived measurements preserve the row ID. `osl.point(id, purpose="reference")` is restricted to released reference points. Use `osl.observations.bundled().get(id)` for observations.

## What changed on the historical requests

The [frozen baseline](https://github.com/mind874/OpenSolids/tree/87d49703ab3b03c216131582a5cb35f419200442) produced numbers for 197 of 298 priority requests. In 73 of those results, at least one operand was clipped. With the old strict policy the 124 in-domain requests instead raised `AssertionError` through the [legacy policy fall-through](https://github.com/mind874/OpenSolids/blob/87d49703ab3b03c216131582a5cb35f419200442/src/opensolids/policies.py#L19-L39).

These outcomes were unchanged between 0.4.0 and 0.5.0 for all 330 historical requests and alias controls. Only the version fields and the NIST pack revision changed in the replay file. The 0.5.1, 0.6.0, 0.7.0 and 0.8.0 replays also match all 330 outcomes. Only the current version and revision identifiers changed from 0.5.0.

| Outcome for the same spelling and temperature | Requests in 0.5 |
| --- | ---: |
| Requires a more specific condition | 197 |
| Requested property unavailable on that identity | 42 |
| Outside the revised support | 57 |
| Reference result | 2 |
| Silently clipped | 0 |

The two numerical results are Type 316 conductivity at about 272.59 and 273.71 K. They use the NIST equation. The changes from the previous values are approximately −0.00537 and −0.00529 W/(m·K). No other unchanged query produces a number. This benchmark deliberately includes unsupported and ambiguous requests. It measures changes in lookup behavior. It cannot establish a scientific error rate.

The 974 original evidence rows associated with the priority requests include 311 current reference points linked to 136 requests, and 317 individual observations linked to 95 requests, including two holds. These are leads to inspect, never implied replacements. The 32 additional alias controls are analyzed separately. The old SS316L alias path returned 31 numbers, 24 with clipping. All 32 now require an explicit condition.

See the [per-request comparison](replay.csv), [per-family summary](summary.csv) and [coverage matrix](../../materials/priority_coverage.csv). The matrix also covers additional studies and observations with no numeric temperature. Its denominator differs from this historical replay.

## Reproduce the comparison

Run `python tools/replay.py` with the candidate installed and the historical commit present locally. The [replay tool](../../tools/replay.py) extracts that commit into a temporary directory inside the project, imports it in a separate Python process and compares both paths with frozen controls. It never checks out another branch or fetches history. Shallow checkouts without the commit need history before this optional audit can run.

When a changed result is intentional, review the cause and run `python tools/replay.py --write`. Preserve the original evidence and control hashes. To repeat the earlier 42 research checks, see the [release guide](../release.md).
