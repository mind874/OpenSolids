[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# CuCrZr AM in 0.8.0

[Browse CuCrZr](cucrzr.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:lc-xie-thermal`](cucrzr.md#obs-lc-xie-thermal) | LPBF | direct age 500 °C for 1 h, furnace cool under nitrogen | `cp`, `diffusivity` |
| [`obs:lt-cucrzr-cr20`](cucrzr.md#obs-lt-cucrzr-cr20) | wrought | Aged then cold rolled, 20% final reduction | `k` (proxy) |
| [`obs:lt-cucrzr-lpbf-da`](cucrzr.md#obs-lt-cucrzr-lpbf-da) | LPBF | Direct aged at 500 °C for 120 min | `k`, `sigma_y`, `sigma_uts` |
| [`ref:cucrzr-lpbf-bhandari`](cucrzr.md#ref-cucrzr-lpbf-bhandari) | LPBF | solution 1000 °C 9 h, cooling unspecified | `k` |
| [`table:aurubis-c18150`](cucrzr.md#table-aurubis-c18150) | stock | PNA 372 / C18150, rolled stock | `cp` (proxy), `rho` (proxy), `E` → `E_unspecified` (proxy), `alpha_mean` (proxy) |
| [`table:ferraiuolo-c18150`](cucrzr.md#table-ferraiuolo-c18150) | simulation | Precipitation-hardened C18150 liner model | `cp` (proxy), `rho` (proxy), `alpha_model` (proxy), `E` (proxy), `nu` (proxy) |
| [`table:vonka-a`](cucrzr.md#table-vonka-a) | wrought | CuCrZr-A, solution annealed at 980 °C for 1.5 h, water quenched | `k` (proxy) |
| [`table:vonka-h`](cucrzr.md#table-vonka-h) | wrought | CuCrZr-H, solution annealed at 980 °C for 1.5 h, water quenched, then hardened at 480 °C for 5 h and slowly air cooled | `k` (proxy) |
| [`table:vonka-x`](cucrzr.md#table-vonka-x) | wrought | CuCrZr-X, as received from supplier | `k` (proxy) |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/cucrzr-am.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
