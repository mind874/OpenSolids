[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# GRCop-84 AM in 0.8.0

[Browse GRCop-84](grcop-84.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:sx-84-1`](grcop-84.md#obs-sx-84-1) | LPBF | thermally cycled, prior treatment unknown | `alpha_mean`, `eps_th` |
| [`obs:sx-84-2`](grcop-84.md#obs-sx-84-2) | LPBF | thermally cycled, prior treatment unknown | `alpha_mean`, `eps_th` |
| [`obs:tm-lpbf-84-1`](grcop-84.md#obs-tm-lpbf-84-1) | LPBF | HIP | `diffusivity` |
| [`obs:tm-lpbf-84-2`](grcop-84.md#obs-tm-lpbf-84-2) | LPBF | HIP | `diffusivity` |
| [`ref:grcop-84-1-lpbf-bhandari`](grcop-84.md#ref-grcop-84-1-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-84-2-lpbf-bhandari`](grcop-84.md#ref-grcop-84-2-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`table:chen-84`](grcop-84.md#table-chen-84) | calculated | Alloy composition mixture rule | `cp` (proxy) |
| [`table:snp-84`](grcop-84.md#table-snp-84) | unspecified | Handbook fit at 100% theoretical density, product and treatment unresolved | `k` (proxy), `cp` (proxy), `rho` (proxy) |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/grcop-84-am.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
