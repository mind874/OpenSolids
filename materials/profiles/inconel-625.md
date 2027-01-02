[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# Inconel 625 in 0.8.0

[Browse IN625](in625.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`ref:in625-wrought-bhandari`](in625.md#ref-in625-wrought-bhandari) | wrought | annealed 1010 °C 1 h, quenched | `k` |
| [`table:malmelov-625`](in625.md#table-malmelov-625) | simulation | Alloy 625 process simulation | `cp`, `E`, `alpha_model` |
| [`table:special-metals-625`](in625.md#table-special-metals-625) | wrought | solution treated | `nu` → `nu_dynamic` |
| [`table:special-metals-625-nominal`](in625.md#table-special-metals-625-nominal) | unspecified | product and treatment unspecified | `rho` |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-625.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
