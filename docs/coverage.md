# Reference and observation coverage

[OpenSolids](../README.md) · [Material gallery](../materials/profiles/README.md) · [Reference index](../materials/material_sources.md) · [Look up a condition](lookups.md#check-an-exact-condition)

Use this guide to check what a source supports before using a profile in a calculation. Each row groups evidence for a material family. A test on one specimen or treatment does not establish a property for the whole family.

The [condition matrix](../materials/condition_coverage.csv) and [analysis matrix](../materials/analysis_coverage.csv) include the wider catalog. The counts here cover the exact reference and observation layers. There are **81 numerical identities** with **460 exact reference points** and **21 NIST equations**. The [twenty-five observation packs](observations.md) contain **4,566 results** from 234 conditions and 59 source records. **294 are held** for reasons available on each record. Several outputs may come from the same specimen. These counts describe coverage. They cannot establish statistical independence or accuracy.

[Reference values and original units](../materials/reference_points.csv) · [Supported temperatures](../materials/property_coverage.csv) · [Observation methods and holds](assets/data/observation_methods.csv)

## Evidence and gaps by alloy

| Alloy | Reference coverage, observations and gaps |
| --- | --- |
| [IN718](../materials/profiles/in718.md) | **References** · LPBF conductivity, heat capacity, density and diffusivity at specific setpoints. Separate LPBF strength at 650 °C and two wire-arc orientations at 20, 650 and 1200 °C.<br>**Other evidence and gaps** · [Four vertical LPBF tensile bars](tensile_observations.md) at 20 and 650 °C. [BAM dynamic moduli](observations.md#one-bar-at-one-temperature) through 800 °C, [12 creep cases](creep_observations.md), [28 stress rupture tests and four in-phase fatigue cases](mechanics.md#in718-rupture-and-thermal-fatigue) and [54 rotating beam tests](bending_observations.md) including 16 runouts. Four inconsistent thermophysical cells in one 1000 °C row are excluded. Generic NIST data require `in718-nist`. The [aged LPBF study](low_temperature.md#printed-inconel-718) covers cold conductivity, specific heat, electrical conductivity and free strain. [Cold tests](low_temperature.md) separate an age-hardened specimen, ultrasonic rod, two distinct forgings and heat-treated LP-DED material at 78.15 and 298.15 K. Of 11 [compact-tension tests](low_temperature.md#fracture-toughness), four need review. |
| [IN625](../materials/profiles/in625.md) | **References** · Separate LPBF, DED and wrought conductivity series. LPBF strengths at 20 and 760 °C for two powders and three treatments.<br>**Other evidence and gaps** · [93 NIST AM Bench specimens](ambench.md) have a room-temperature label. True and engineering stresses use different keys. [Six compression cylinders](compression_observations.md) provide 57 values at 298, 523 and 773 K. [Deposited material](thermomechanical_observations.md#laser-deposition) has one initial density at unspecified temperature. Nine LENS diffusivity readings are held. |
| [CuCrZr](../materials/profiles/cucrzr.md) | **References** · Four LPBF treatment points at 25 °C plus a separate LPBF conductivity series.<br>**Other evidence and gaps** · [Room-temperature tension](observations.md#six-additional-experimental-sources) keeps its original label. [Two further studies](cucrzr_observations.md) separate processing, direction and temperature. Xie’s UTS conflicts at 600 °C. All three tensile results at 700 °C are held for ablation. [Two additional UTS values](tensile_observations.md) are held because the plots disagree. [Cold conductor and plate tests](low_temperature.md) are conventional. The sheet curves are estimates. The four [LPBF treatments](low_temperature.md#printed-cucrzr) have separate conductivity series and 77 K strength results. The LPBF treatments still lack cryogenic heat capacity and expansion. [Separate forged bar expansion and cold-worked plate tests](studies.md#dlr-copper-tests-and-model) do not fill these gaps. |
| [AlSi10Mg](../materials/profiles/alsi10mg.md) | **References** · Three stress-relieved LPBF orientations. Yield and UTS at 125, 250 and 450 °C. Elastic modulus only at 125 and 250 °C.<br>**Other evidence and gaps** · [T5 and rapid T6 tests](tensile_observations.md) at 200 °C. [Nine thermal conditions](thermal_observations.md) include 16 holds. [72 fatigue tests](reversals_observations.md) count reversals. [Cryogenic studies](cryogenic_observations.md) omit the exact printing process. All ten conductivity fits are held. |
| [A6061-RAM2](../materials/profiles/a6061-ram2.md) | **References** · No strict numerical curve. See [the RAM2 conditions](../materials/profiles/a6061-ram2.md) for the HIP + T62 thermal inputs and other treatments.<br>**Other evidence and gaps** · [20 K tensile tests and 77 K contraction](cryogenic_observations.md). All ten conductivity fits remain on hold. |
| [SS316L](../materials/profiles/ss316l.md) | **References** · [LPBF and cold-rolled conductivity](decisions/ss316l.md) at 50 °C only. Separate DED conductivity at 25 °C and 100 °C steps from 100 to 1000 °C.<br>**Other evidence and gaps** · Dynamic moduli at selected temperatures up to 900 °C for LPBF and 800 °C for wrought. BAM density at 24 °C. [Flash tests](thermomechanical_observations.md#laser-deposition) on LENS coupons span 40.2–80.2 °C. Sintered filament density has no test temperature, and its diffusivity has an ambient label. LPBF Poisson ratios retain gauge codes. The [77 K as-built tensile means](low_temperature.md#printed-cucrzr) come from three tests. [Hot tension and creep](service_observations.md) at 600 and 650 °C. [14 LPBF fatigue tests](fatigue_observations.md) include one held interruption. |
| [SS316](../materials/profiles/ss316.md) | **References** · [NIST](nist.md) conductivity, specific heat and strain at 4–300 K, modulus at 8–294 K. Manufacturing route unspecified.<br>**Other evidence and gaps** · [Two wrought heats](steel_observations.md) supply 59 conductivity observations. Both densities are held. No substitution for 316L or a dual grade. |
| [C10100](../materials/profiles/c10100.md) | **References** · Annealed comparison disc conductivity at 300 and 873 K. Forming route unspecified.<br>**Other evidence and gaps** · [Fifteen disputed tensile results](decisions/c101.md) are excluded. OFHC curves have their own identity and conductivity requires a specific RRR. |
| [C11000](../materials/profiles/c11000.md) | **References** · No qualified numerical model in this edition.<br>**Other evidence and gaps** · Directional H2 sheet tests and [wire-deposited copper](supplement_observations.md) with unknown test temperature. C11000 identifies the feed wire. Deposit chemistry is unverified and the upper result is held for a direction conflict. Three ETP indentation observations require grade confirmation. |
| [6061-T6](../materials/profiles/al6061.md) | **References** · NIST conductivity, specific heat and strain at 4–300 K, modulus at 2–295 K. Eight rod exposures give discrete hot tensile tests at 300 or 400 °F.<br>**Other evidence and gaps** · [Aerojet tests](report_observations.md) retain product and temperature. LPBF 6061 without a verified temper remains separate. |
| [6061-T6511](../materials/profiles/al6061.md) | **References** · No tensile or thermal curve. Use the full alloy and temper. Bare `T6511` is ambiguous.<br>**Other evidence and gaps** · [Compression and hardness](report_observations.md) at an initial 294 K. [Bare-bar tension](supplement_observations.md) has no stated test temperature. |
| [GRCop-42](../materials/profiles/grcop-42.md) / [GRCop-84](../materials/profiles/grcop-84.md) | **References** · LPBF conductivity by series. GRCop-42 has separate low-temperature conductivity points from 40 to 200 K, elastic tests and tensile tests.<br>**Other evidence and gaps** · [Twelve room-temperature tensile groups](tensile_observations.md) across both grades. The GRCop-42 strip has no 77 K result. [Cycled expansion data](expansion_observations.md) include 96 mean coefficients. The 96 reconstructed strains share those tests. All 96 local slopes are held. [Five HIP build groups](thermomechanical_observations.md#copper-diffusivity) give digitized diffusivity from 25 to 700 °C. |

A range in this table summarizes the study. Only a listed reference fit supports every temperature between endpoints.

## Priority materials

The [priority matrix](../materials/priority_coverage.csv) covers 12 family and route combinations across ten properties. It excludes unspecified routes from both AM and wrought scopes. **22** combinations have reference support, **31** have observation evidence only, **5** have held evidence only and **62** have no match. One value can populate a cell. The [review queue](decisions/research_review.md) identifies five priority cells with measured leads in the local archive and 41 that need a new source.

[![Distinct temperatures by family, route and property. References take priority over observations. Gaps and held-only cells are marked separately.](assets/plots/priority-evidence.svg)](../materials/priority_coverage.csv)

Read across one row. The columns are conductivity, specific heat, density, diffusivity, expansion derivative, thermal strain, Young’s modulus, Poisson’s ratio, yield strength and ultimate tensile strength. A mean expansion coefficient has a different definition from the derivative and cannot fill the α column.

- **Teal** counts distinct reference temperatures. Two AM IN625 conductivity series share eleven temperatures. The count is 11. All 22 reference cells here contain only discrete points.
- **Gold** counts distinct numerical temperatures with unheld observations where there are no references. When a cell has only labels, `RT` means room temperature and `?` means an unspecified temperature. The library keeps both labels separate from numeric temperatures.
- **H** marks evidence awaiting review. A dash means there is no matching reference or observation in this scope. Check the condition matrix for separate publications outside these two layers.

The seven combinations added to unheld evidence in 0.7.0 include two derived free-strain series, one density and one set of Poisson ratios without numeric test temperatures, and three diffusivity series. All 22 reference combinations are unchanged. [Details and release holds](thermomechanical_observations.md)

The 0.8.0 [cryogenic additions](low_temperature.md) include four LPBF CuCrZr treatments, 77 K strengths for LPBF 316L and 78.15 and 298.15 K tensile results for LP-DED 718. Free strain in aged LPBF 718 moves one AM cell from missing to observations only. The other new temperatures expand existing coverage. Only evidence for a matching route counts here.

## Inspect the grid

```python
import opensolids as osl

result = osl.coverage("316L", property_key="k", route="LPBF", temperature=500)
cell = result["properties"]["k"]
assert cell["status"] == "temperature_unavailable"
assert len(cell["support"]) == 3
assert cell["reference_grid"]["temperatures_K"] == [323.15]
print(cell["reference_ids"])  # [] at 500 K
```

`reference_grid` covers the entire requested family, route and property, even when filtering on a temperature. Its `kind` is `none`, `single_temperature`, `discrete`, `continuous` (equations only) or `mixed` (equations and points). `continuous_fits` counts equations. Check each entry in `support` for its own interval or list of temperatures. The `reference_ids` list contains only matches for the request.

Under `observations`, `unheld_temperatures_K` lists distinct numerical temperatures with at least one unheld result. `held_only_temperatures_K` lists temperatures where every observation is held. These two arrays also cover the full scope. Use `matching` and `held_matching` for the filtered counts. A matching result may describe a different specimen, treatment or orientation from the reference.

[Download all 120 cells](../materials/priority_coverage.csv) · [Compare specific AM conditions](../examples/plots.md#am-profiles-at-500-k)
