[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# Inconel 718 AM in 0.8.0

[Browse IN718](in718.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:el-bam-in-a-v-1`](in718.md#obs-el-bam-in-a-v-1) | LPBF | 1065°C/1.5h + air cooling to 50°C, 965°C/1h + forced air cooling to 50°C, 720°C/8h + controlled cooling to 620°C/8h + air cooling | `E_dynamic` |
| [`obs:el-bam-in-a-v-2`](in718.md#obs-el-bam-in-a-v-2) | LPBF | 1065°C/1.5h + air cooling to 50°C, 965°C/1h + forced air cooling to 50°C, 720°C/8h + controlled cooling to 620°C/8h + air cooling | `E_dynamic` |
| [`obs:in718-lpbf-aged-weiss`](in718.md#obs-in718-lpbf-aged-weiss) | LPBF | Solution treated at 980 °C for 1 h, aged at 720 °C for 8 h, cooled at 55 °C/h to 620 °C and held for 8 h | `k`, `cp`, `eps_th` |
| [`obs:lt-in718-age-hardened`](in718.md#obs-lt-in718-age-hardened) | conventional | Age hardened, Rockwell C39 | `k` (proxy) |
| [`obs:lt-in718-hot-rolled`](in718.md#obs-lt-in718-hot-rolled) | wrought | As received, hot rolled | `E_dynamic` (proxy), `nu_dynamic` (proxy) |
| [`obs:lt-in718-lp-ded`](in718.md#obs-lt-in718-lp-ded) | LP-DED | Heat treated | `sigma_y`, `sigma_uts` |
| [`ref:in718-lpbf-ab-pht1`](in718.md#ref-in718-lpbf-ab-pht1) | LPBF | LPBF as-built surface, solution 980 °C 1 h, air cool, 720 °C 8 h, furnace cool at 55 °C/h to 620 °C for 8 h, air cool | `sigma_y`, `sigma_uts` |
| [`ref:in718-lpbf-as-deposited`](in718.md#ref-in718-lpbf-as-deposited) | LPBF | as-deposited | `k`, `cp`, `rho`, `diffusivity` |
| [`ref:in718-lpbf-bhandari`](in718.md#ref-in718-lpbf-bhandari) | LPBF | stress relief 1066 °C 90 min, HIP, solution 1066 °C 1 h, quench, age 760 °C 10 h, cool to 649 °C to total 20 h | `k` |
| [`ref:in718-nist`](in718.md#ref-in718-nist) | unspecified | unspecified | `k` (proxy), `eps_th` (proxy) |
| [`table:failla-718`](in718.md#table-failla-718) | simulation | IN718 model for residual stress during LPBF | `cp` (proxy), `rho` (proxy), `E` (proxy), `nu` (proxy), `alpha_model` (proxy) |
| [`table:snp-718`](in718.md#table-snp-718) | unspecified | Handbook fit at 100% theoretical density, product and treatment unresolved | `k` (proxy), `cp` (proxy), `rho` (proxy), `E` → `E_unspecified` (proxy), `nu` → `nu_unspecified` (proxy) |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-718-am.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
