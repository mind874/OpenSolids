[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# GRCop-42 AM in 0.8.0

[Browse GRCop-42](grcop-42.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:sx-42-1`](grcop-42.md#obs-sx-42-1) | LPBF | thermally cycled, prior treatment unknown | `alpha_mean`, `eps_th` |
| [`obs:sx-42-4`](grcop-42.md#obs-sx-42-4) | LPBF | thermally cycled, prior treatment unknown | `alpha_mean`, `eps_th` |
| [`obs:sx-42-5`](grcop-42.md#obs-sx-42-5) | LPBF | thermally cycled, prior treatment unknown | `alpha_mean`, `eps_th` |
| [`obs:sx-42-7`](grcop-42.md#obs-sx-42-7) | LPBF | thermally cycled, prior treatment unknown | `alpha_mean`, `eps_th` |
| [`obs:tm-lpbf-42-6`](grcop-42.md#obs-tm-lpbf-42-6) | LPBF | HIP | `diffusivity` |
| [`obs:tm-lpbf-42-7`](grcop-42.md#obs-tm-lpbf-42-7) | LPBF | HIP | `diffusivity` |
| [`obs:tm-lpbf-42-8`](grcop-42.md#obs-tm-lpbf-42-8) | LPBF | HIP | `diffusivity` |
| [`ref:grcop-42-1-lpbf-bhandari`](grcop-42.md#ref-grcop-42-1-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-42-2-lpbf-bhandari`](grcop-42.md#ref-grcop-42-2-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-42-3-lpbf-bhandari`](grcop-42.md#ref-grcop-42-3-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-42-4-lpbf-bhandari`](grcop-42.md#ref-grcop-42-4-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-42-5-lpbf-bhandari`](grcop-42.md#ref-grcop-42-5-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-42-6-lpbf-bhandari`](grcop-42.md#ref-grcop-42-6-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-42-7-lpbf-bhandari`](grcop-42.md#ref-grcop-42-7-lpbf-bhandari) | LPBF | HIP per general family procedure, individual treatment unconfirmed | `k` |
| [`ref:grcop-42-lpbf-ht-elastic`](grcop-42.md#ref-grcop-42-lpbf-ht-elastic) | LPBF | 700 °C, 30 min in air, furnace cooled | `E`, `nu` |
| [`ref:grcop-42-lpbf-ht-k`](grcop-42.md#ref-grcop-42-lpbf-ht-k) | LPBF | 700 °C, 30 min in air, furnace cooled | `k` |
| [`ref:grcop-42-lpbf-ht-tensile`](grcop-42.md#ref-grcop-42-lpbf-ht-tensile) | LPBF | 700 °C, 30 min in air, furnace cooled | `sigma_y`, `sigma_uts` |
| [`table:chen-42`](grcop-42.md#table-chen-42) | calculated | Alloy composition mixture rule | `cp` (proxy) |
| [`table:velo3d-42`](grcop-42.md#table-velo3d-42) | LPBF | Sapphire system, 50 µm layers | `rho` |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/grcop-42-am.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
