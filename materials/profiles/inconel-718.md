[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# Inconel 718 in 0.8.0

[Browse IN718](in718.md)

This historical name now leads to the individual conditions used by the earlier recipe. Choose one condition and check the temperatures it supports. The earlier selection order and room-temperature assumptions are available in the [migration guide](../../docs/migration/conditions.md).

| Input condition | Process | Reported state | Original role |
| --- | --- | --- | --- |
| [`obs:lt-in718-age-hardened`](in718.md#obs-lt-in718-age-hardened) | conventional | Age hardened, Rockwell C39 | `k` |
| [`obs:lt-in718-ams5663-20k`](in718.md#obs-lt-in718-ams5663-20k) | forged | AMS 5663 forging, solution treated at 1233 K. Aging schedule unspecified here | `sigma_y`, `sigma_uts` |
| [`obs:lt-in718-forged-transverse`](in718.md#obs-lt-in718-forged-transverse) | forged | Solution treated and double aged | `sigma_y`, `sigma_uts` |
| [`obs:lt-in718-hot-forged`](in718.md#obs-lt-in718-hot-forged) | forged | Hot forged after heating to 1473 K. Solution treated at 1233 K for 3.6 ks, water quenched, aged at 993 K then 898 K for 28.8 ks each | `sigma_y`, `sigma_uts` |
| [`obs:lt-in718-hot-rolled`](in718.md#obs-lt-in718-hot-rolled) | wrought | As received, hot rolled | `E_dynamic`, `nu_dynamic` |
| [`ref:in718-nist`](in718.md#ref-in718-nist) | unspecified | unspecified | `k`, `eps_th` |
| [`table:failla-718`](in718.md#table-failla-718) | simulation | IN718 model for residual stress during LPBF | `k`, `cp`, `rho`, `E`, `nu`, `alpha_model` |
| [`table:snp-718`](in718.md#table-snp-718) | unspecified | Handbook fit at 100% theoretical density, product and treatment unresolved | `k`, `cp`, `rho`, `E` → `E_unspecified`, `nu` → `nu_unspecified` |

[Archived 0.8.0 page](https://github.com/mind874/OpenSolids/blob/v0.8.0/materials/profiles/inconel-718.md) · [Archived numerical inputs](../../docs/migration/profiles-0.8.0.json)
