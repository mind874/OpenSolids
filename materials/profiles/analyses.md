[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# Which analyses have the required inputs?

This page checks each condition separately over **80–900 K**. A single point can be partial. Full means all required inputs have continuous numerical support across this interval. Model inputs can satisfy that check, so review the source before using them. A fatigue or creep test alone cannot establish a life model.

[All analyses and gaps](../analysis_coverage.csv) · [Published fits and limits](../published_models.csv) · [Browse by property](properties.md) · [Check a different range](../../docs/profiles.md)

| Analysis | Inputs | Full | Partial | Unavailable |
| --- | --- | ---: | ---: | ---: |
| Steady thermal | k | 1 | 120 | 653 |
| Transient thermal | k, cp, rho | 0 | 15 | 759 |
| Linear elastic | E, nu | 0 | 9 | 765 |
| Thermoelastic | E, nu, eps_th | 0 | 1 | 773 |
| Yield | sigma_y | 2 | 103 | 669 |
| Yield 02 | sigma_y_02 | 2 | 50 | 722 |
| Elastoplastic | E, nu, sigma_y, stress_strain, hardening | 0 | 0 | 774 |
| Fatigue | fatigue | 0 | 0 | 774 |
| Creep | creep | 0 | 0 | 774 |
| Rupture | rupture | 0 | 0 | 774 |
| Creep fatigue | creep_fatigue | 0 | 0 | 774 |

[![Transient thermal inputs across 80–900 K by condition, with model inputs on separate rows.](../../docs/assets/plots/transient-coverage.svg)](../analysis_coverage.csv)

## Shared temperature intervals

These selections have at least two required inputs or confirmed 0.2% yield. A dash means no common temperature in this window. Points are discrete. The CSV includes every temperature and discontinuity. Entries with a model label depend on simulation assumptions.

| Condition | Transient conduction | Linear elasticity | Thermoelastic stress | 0.2% yield |
| --- | --- | --- | --- | --- |
| [AMZIRC](amzirc.md#obs-degroh07-amzirc-935) · `obs:degroh07-amzirc-935` | — | — | — | 5 isolated points |
| [AMZIRC](amzirc.md#obs-degroh07-amzirc-ar) · `obs:degroh07-amzirc-ar` | — | — | — | 5 isolated points |
| [Al6061](al6061.md#table-hu-6061-t6) · `table:hu-6061-t6` | — | 293.15–773.15 K · **model** | — | — |
| [Al6061](al6061.md#table-rong-6061) · `table:rong-6061` | 293.15–755.35 K · **model** | — | — | — |
| [Al6061](al6061.md#ref-al-6061-t6-rod-continuous-300f-100h) · `ref:al-6061-t6-rod-continuous-300f-100h` | — | — | — | 422.0388888888889 K only |
| [Al6061](al6061.md#ref-al-6061-t6-rod-continuous-300f-200h) · `ref:al-6061-t6-rod-continuous-300f-200h` | — | — | — | 422.0388888888889 K only |
| [Al6061](al6061.md#ref-al-6061-t6-rod-continuous-400f-100h) · `ref:al-6061-t6-rod-continuous-400f-100h` | — | — | — | 477.59444444444443 K only |
| [Al6061](al6061.md#ref-al-6061-t6-rod-continuous-400f-200h) · `ref:al-6061-t6-rod-continuous-400f-200h` | — | — | — | 477.59444444444443 K only |
| [Al6061](al6061.md#ref-al-6061-t6-rod-intermittent-300f-100h) · `ref:al-6061-t6-rod-intermittent-300f-100h` | — | — | — | 422.0388888888889 K only |
| [Al6061](al6061.md#ref-al-6061-t6-rod-intermittent-300f-200h) · `ref:al-6061-t6-rod-intermittent-300f-200h` | — | — | — | 422.0388888888889 K only |
| [Al6061](al6061.md#ref-al-6061-t6-rod-intermittent-400f-100h) · `ref:al-6061-t6-rod-intermittent-400f-100h` | — | — | — | 477.59444444444443 K only |
| [Al6061](al6061.md#ref-al-6061-t6-rod-intermittent-400f-200h) · `ref:al-6061-t6-rod-intermittent-400f-200h` | — | — | — | 477.59444444444443 K only |
| [AlSi10Mg](alsi10mg.md#table-wu-alsi10mg) · `table:wu-alsi10mg` | 293.15–673.15 K · **model** | 293.15–673.15 K · **model** | — | — |
| [C10100](c10100.md#table-cda-c10100) · `table:cda-c10100` | 293.15 K only | — | — | — |
| [C11000](c11000.md#table-cda-c11000) · `table:cda-c11000` | 293.15 K only | — | — | — |
| [Cu-0.9Cr](cu-0-9cr.md#obs-degroh07-cucr-935) · `obs:degroh07-cucr-935` | — | — | — | 298.15, 473.15, 773.15 K only |
| [Cu-0.9Cr](cu-0-9cr.md#obs-degroh07-cucr-ar) · `obs:degroh07-cucr-ar` | — | — | — | 298.15, 473.15, 773.15 K only |
| [Cu-ETP](cu-etp.md#table-su-etp) · `table:su-etp` | 293.15–873.15 K · **model** | 293.15–873.15 K · **model** | — | — |
| [CuCrZr](cucrzr.md#study-pintsuk10-ic) · `study:pintsuk10-ic` | 373.15–773.15 K | — | — | — |
| [CuCrZr](cucrzr.md#study-tahtinen98-cucrzr-f) · `study:tahtinen98-cucrzr-f` | — | — | — | 295.15, 473.15, 623.15 K only |
| [CuCrZr](cucrzr.md#study-thiede19-cucrzr-tmf) · `study:thiede19-cucrzr-tmf` | 300.0–900.0 K · **model** | 300.0–900.0 K · **model** | 300.0–900.0 K · **model** | — |
| [CuCrZr](cucrzr.md#table-ferraiuolo-c18150) · `table:ferraiuolo-c18150` | 300.0–900.0 K · **model** | 300.0–900.0 K · **model** | — | — |
| [CuCrZr](cucrzr.md#obs-degroh07-cucrzr-935) · `obs:degroh07-cucrzr-935` | — | — | — | 298.15, 473.15, 773.15 K only |
| [CuCrZr](cucrzr.md#obs-degroh07-cucrzr-ar) · `obs:degroh07-cucrzr-ar` | — | — | — | 298.15, 473.15, 773.15 K only |
| [CuCrZr](cucrzr.md#obs-lt-cucrzr-cr20) · `obs:lt-cucrzr-cr20` | — | — | — | 293.0 K only |
| [CuCrZr](cucrzr.md#obs-lt-cucrzr-cr40) · `obs:lt-cucrzr-cr40` | — | — | — | 293.0 K only |
| [CuCrZr](cucrzr.md#obs-lt-cucrzr-cr60) · `obs:lt-cucrzr-cr60` | — | — | — | 293.0 K only |
| [CuCrZr](cucrzr.md#study-thiede19-cucrzr-plate) · `study:thiede19-cucrzr-plate` | 300.0–900.0 K | — | — | — |
| [GRCop-42](grcop-42.md#ref-grcop-42-lpbf-ab-elastic) · `ref:grcop-42-lpbf-ab-elastic` | — | 123.15–298.15 K | — | — |
| [GRCop-42](grcop-42.md#ref-grcop-42-lpbf-ht-elastic) · `ref:grcop-42-lpbf-ht-elastic` | — | 123.15–298.15 K | — | — |
| [GRCop-42](grcop-42.md#study-gradl-iac19-42-tensile) · `study:gradl-iac19-42-tensile` | — | — | — | 293.15, 473.15, 673.15, 873.15 K only |
| [GRCop-84](grcop-84.md#study-gradl-iac19-84-tensile) · `study:gradl-iac19-84-tensile` | — | — | — | 293.15, 473.15, 673.15, 873.15 K only |
| [GRCop-84](grcop-84.md#study-ellis12-84-hip) · `study:ellis12-84-hip` | — | — | — | 300.0–900.0 K |
| [GRCop-84](grcop-84.md#study-ellis12-84-hip-935) · `study:ellis12-84-hip-935` | — | — | — | 300.0–900.0 K |
| [GRCop-84](grcop-84.md#study-ellis12-84-extruded) · `study:ellis12-84-extruded` | — | — | — | 80.0–900.0 K |
| [GRCop-84](grcop-84.md#study-ellis12-84-extruded-935) · `study:ellis12-84-extruded-935` | — | — | — | 80.0–900.0 K |
| [GRCop-84](grcop-84.md#study-ellis05-84-plate) · `study:ellis05-84-plate` | — | — | — | 811.15 K only |
| [GRCop-84](grcop-84.md#study-ellis12-84-foil-l) · `study:ellis12-84-foil-l` | — | — | — | 773.15 K only |
| [GRCop-84](grcop-84.md#study-ellis12-84-foil-lt) · `study:ellis12-84-foil-lt` | — | — | — | 773.15 K only |
| [GRCop-84](grcop-84.md#table-snp-84) · `table:snp-84` | 293–900.0 K · **model** | — | — | — |
| [IN625](in625.md#study-poudel24-625-vertical) · `study:poudel24-625-vertical` | — | — | — | 293.15, 473.15, 698.15 K only |
| [IN625](in625.md#table-malmelov-625) · `table:malmelov-625` | 293.15–900.0 K · **model** | — | — | — |
| [IN718](in718.md#obs-ns-718-sonntag-z) · `obs:ns-718-sonntag-z` | — | — | — | 293.15 K only |
| [IN718](in718.md#ref-in718-lpbf-as-deposited) · `ref:in718-lpbf-as-deposited` | 323.15–900.0 K | — | — | — |
| [IN718](in718.md#study-song25-waam-718-plate-id-1e-2) · `study:song25-waam-718-plate-id-1e-2` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-plate-id-1e-3) · `study:song25-waam-718-plate-id-1e-3` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-plate-id-1e-4) · `study:song25-waam-718-plate-id-1e-4` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wall-gd-1e-2) · `study:song25-waam-718-wall-gd-1e-2` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wall-gd-1e-3) · `study:song25-waam-718-wall-gd-1e-3` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wall-gd-1e-4) · `study:song25-waam-718-wall-gd-1e-4` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wall-td-1e-2) · `study:song25-waam-718-wall-td-1e-2` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wall-td-1e-3) · `study:song25-waam-718-wall-td-1e-3` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wall-td-1e-4) · `study:song25-waam-718-wall-td-1e-4` | — | — | — | 773.15 K only |
| [IN718](in718.md#obs-lt-in718-forged-transverse) · `obs:lt-in718-forged-transverse` | — | — | — | 295.0 K only |
| [IN718](in718.md#obs-lt-in718-hot-forged) · `obs:lt-in718-hot-forged` | — | — | — | 293.0 K only |
| [IN718](in718.md#study-special-metals-718-forging-1800) · `study:special-metals-718-forging-1800` | — | — | — | 194.26111111111112 K only |
| [IN718](in718.md#study-special-metals-718-forging-1950) · `study:special-metals-718-forging-1950` | — | — | — | 194.26111111111112 K only |
| [IN718](in718.md#study-special-metals-718-reduced-a) · `study:special-metals-718-reduced-a` | — | — | — | 5 isolated points |
| [IN718](in718.md#study-special-metals-718-reduced-a-exposed) · `study:special-metals-718-reduced-a-exposed` | — | — | — | 302.59444444444443, 616.4833333333333 K only |
| [IN718](in718.md#study-special-metals-718-reduced-aa) · `study:special-metals-718-reduced-aa` | — | — | — | 6 isolated points |
| [IN718](in718.md#study-special-metals-718-reduced-aa-exposed) · `study:special-metals-718-reduced-aa-exposed` | — | — | — | 302.59444444444443, 616.4833333333333 K only |
| [IN718](in718.md#study-special-metals-718-round-4) · `study:special-metals-718-round-4` | — | — | — | 588.7055555555555, 810.9277777777778 K only |
| [IN718](in718.md#table-failla-718) · `table:failla-718` | 293.15–900.0 K · **model** | 294.15–900.0 K · **model** | — | — |
| [IN718](in718.md#table-snp-718) · `table:snp-718` | 80.0–100 K, 150–900.0 K · split at 294.0 K · **model** | — | — | — |
| [IN718](in718.md#study-song25-waam-718-wrought-1e-2) · `study:song25-waam-718-wrought-1e-2` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wrought-1e-3) · `study:song25-waam-718-wrought-1e-3` | — | — | — | 773.15 K only |
| [IN718](in718.md#study-song25-waam-718-wrought-1e-4) · `study:song25-waam-718-wrought-1e-4` | — | — | — | 773.15 K only |
| [SS316](ss316.md#table-moose-316) · `table:moose-316` | 298.15–900.0 K · **model** | — | — | — |
| [SS316L](ss316l.md#obs-ht-lpbf-tension) · `obs:ht-lpbf-tension` | — | — | — | 873.15 K only |
| [SS316L](ss316l.md#table-nain-316l) · `table:nain-316l` | — | 293.15–900.0 K · **model** | — | — |
| [SS316L](ss316l.md#obs-ht-hr-tension) · `obs:ht-hr-tension` | — | — | — | 873.15 K only |
