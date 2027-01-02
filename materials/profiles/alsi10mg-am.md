[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# AlSi10Mg AM in 0.8.0

[Browse AlSi10Mg](alsi10mg.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:aa-adams-si-xy`](alsi10mg.md#obs-aa-adams-si-xy) | unknown | printed, post-build treatment unknown | `E` (proxy) |
| [`obs:aa-shenton-si-xy`](alsi10mg.md#obs-aa-shenton-si-xy) | unknown | printed, post-build treatment unknown | `eps_th` (proxy) |
| [`obs:lc-akwaboa-7`](alsi10mg.md#obs-lc-akwaboa-7) | LPBF | as-fabricated, subsequent thermal history during testing unspecified | `k`, `cp`, `diffusivity`, `rho` |
| [`ref:alsi10mg-lpbf-sr-0deg`](alsi10mg.md#ref-alsi10mg-lpbf-sr-0deg) | LPBF | stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface | `E`, `sigma_y`, `sigma_uts` |
| [`table:eos-alsi10mg`](alsi10mg.md#table-eos-alsi10mg) | LPBF | EOS AlSi10Mg product data | `alpha_mean` |
| [`table:eos-alsi10mg-vertical`](alsi10mg.md#table-eos-alsi10mg-vertical) | LPBF | EOS M 290 · 30 µm · as manufactured · vertical | `k` |
| [`table:wu-alsi10mg`](alsi10mg.md#table-wu-alsi10mg) | simulation | AlSi10Mg model for selective laser melting | `k` (proxy), `cp` (proxy), `E` (proxy), `nu` (proxy), `alpha_model` (proxy) |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/alsi10mg-am.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
