[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# SS316L AM in 0.8.0

[Browse SS316L](ss316l.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:lt-316l-lpbf-ab`](ss316l.md#obs-lt-316l-lpbf-ab) | LPBF | As built | `sigma_y`, `sigma_uts` |
| [`obs:ss-bam-st-t-30-v-1`](ss316l.md#obs-ss-bam-st-t-30-v-1) | LPBF | 450°C/4h + furnace cooling | `E_dynamic`, `rho` |
| [`obs:ss-bam-st-t-30-v-2`](ss316l.md#obs-ss-bam-st-t-30-v-2) | LPBF | 450°C/4h + furnace cooling | `E_dynamic`, `rho` |
| [`obs:ss-bam-st-t-30-v-3`](ss316l.md#obs-ss-bam-st-t-30-v-3) | LPBF | 450°C/4h + furnace cooling | `E_dynamic`, `rho` |
| [`obs:tm-lens-316l`](ss316l.md#obs-tm-lens-316l) | LP-DED | post-build treatment unspecified | `diffusivity` |
| [`ref:ss316l-ded-bhandari`](ss316l.md#ref-ss316l-ded-bhandari) | DED | stress relief 899 °C 120 min, HIP, solution 1100 °C 120 min, quench | `k` |
| [`table:assda-ss316l`](ss316l.md#table-assda-ss316l) | stock | Annealed S31603 / 1.4404 | `alpha_mean` (proxy) |
| [`table:hayward-316l`](ss316l.md#table-hayward-316l) | LPBF | 1200 mm/s · isotropic RUS | `nu` → `nu_dynamic` |
| [`table:nain-316l`](ss316l.md#table-nain-316l) | simulation | SS316L model for directed energy deposition | `cp` (proxy), `E` (proxy), `nu` (proxy), `alpha_model` (proxy) |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/ss316l-am.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
