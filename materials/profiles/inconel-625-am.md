[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# Inconel 625 AM in 0.8.0

[Browse IN625](in625.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:ni-625-b2-xy-0`](in625.md#obs-ni-625-b2-xy-0) | LPBF | as-built, no stress relief | `E` |
| [`ref:in625-lpbf-bhandari`](in625.md#ref-in625-lpbf-bhandari) | LPBF | stress relief 1066 °C 90 min, HIP, solution 1177 °C 1 h, quench | `k` |
| [`ref:in625-lpbf-powder-1-st`](in625.md#ref-in625-lpbf-powder-1-st) | LPBF | stress relief 870 °C 1 h, forced air cool, solution 1120 °C 1 h, air cool | `sigma_y`, `sigma_uts` |
| [`table:malmelov-625`](in625.md#table-malmelov-625) | simulation | Alloy 625 process simulation | `cp` (proxy), `E` (proxy), `alpha_model` (proxy) |
| [`table:special-metals-625`](in625.md#table-special-metals-625) | wrought | solution treated | `nu` → `nu_dynamic` (proxy) |
| [`table:special-metals-625-nominal`](in625.md#table-special-metals-625-nominal) | unspecified | product and treatment unspecified | `rho` (proxy) |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-625-am.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
