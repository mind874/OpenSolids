# CuCrZr and Inconel 718 at cryogenic temperatures

[OpenSolids](../README.md) · [Data (CSV)](../materials/low_temperature.csv) · [SQLite](#csv-and-sqlite) · [Plots and CSV files](../examples/plots.md#printed-cucrzr) · [Python example](../examples/19_cryogenic_properties.py) · [All observations](observations.md)

**Choose the product and treatment before the temperature.** Use `osl.conditions("CuCrZr")` to list alternatives. A selection keeps its identity across all calls. Use the observation catalog to inspect individual results, methods and holds. Temperatures are in kelvin unless marked otherwise.

```python
import opensolids as osl

sheet = osl.get("table:vonka-x")
print(sheet.estimate("k", 77))                         # ≈ 246 W/(m·K)
print(osl.get("table:vonka-h").estimate("k", 77))     # ≈ 268 W/(m·K)
print(osl.get("ref:in718-nist").estimate("k", 77))    # ≈ 6.43 W/(m·K)

part = osl.get("obs:lt-cucrzr-lpbf-da")
printed = part.estimate("k", 77)
assert printed.value == 258.3 and printed.source.route == "LPBF"
print(printed.source.condition, printed.input_basis)
assert part.sweep("k", [5], missing="none") == (None,)
```

The conductivity of a sheet and the strength of a conductor describe different products. Check the condition ID, `source.condition`, `input_basis` and `records()`. Displayed digits help reproduce a chart reading. **No result here is a design allowable.**

The [Oak Ridge survey](studies.md#oak-ridge-nickel-survey) also reports estimated and compiled values for IN625 and IN718. They have separate IDs from the experiments below.

## What can I call?

| Property | Source within a condition | Support in K | What it represents |
| --- | --- | --- | --- |
| [CuCrZr AM](../materials/profiles/cucrzr.md#obs-lt-cucrzr-lpbf-da) `k` | `lt-kim` | 8–293 | Direct-aged LPBF block. Three other treatments have separate profiles covering 20–90 K |
| Four [LPBF CuCrZr treatments](#printed-cucrzr) `sigma_y`, `sigma_uts` | `lt-kim` | 77 only | Means of three tests on bars per treatment |
| [SS316L AM](../materials/profiles/ss316l.md#obs-lt-316l-lpbf-ab) `sigma_y`, `sigma_uts` | `lt-kim` | 77 only | As-built LPBF, separate from Type 316 |
| [CuCrZr](../materials/profiles/cucrzr.md) `k` | `vonka-x`, `vonka-h`, `vonka-a` | 5–293.15, 6–285, 6–293.15 | Estimated sheet curves, as received, hardened and solution annealed respectively |
| CuCrZr `k` | `lt-umezawa` | ≈4.47–55.2 | Steady-state markers for a plate with 20% final cold reduction |
| CuCrZr `E`, `sigma_y`, `sigma_uts` | `lt-han` | 77 and ≈295 only | Formed conductor, unload/reload modulus and tensile strengths |
| CuCrZr `sigma_y`, `sigma_uts` | `lt-umezawa` | 4, 77 and 293 only | Tension along the rolling direction for the 20% plate |
| [IN718 LPBF aged](../materials/profiles/in718.md#obs-in718-lpbf-aged-weiss) `k`, `cp`, `eps_th` | `lt-weiss` | ≈3.38–181, ≈3.55–270 and 4–300 respectively | Digitized SLM inputs. Conductivity and strain in x, strain reference 290 K |
| [IN718](../materials/profiles/in718.md#ref-in718-nist) `k` | `nist-cryo-src:inconel-718` | 6–275 | Existing NIST equation, manufacturing route unspecified |
| IN718 `k`, `electrical_resistivity` | `hust70` | 6–280 | Vacuum annealed. A separate density point applies at 293.15 K |
| IN718 `k` | `lt-hust` | 7–280 | Smoothed table for an age-hardened specimen |
| IN718 `E_dynamic`, `nu_dynamic` | `lt-weston` | 4–295 | Pulse-echo dynamic modulus and Poisson ratio of hot-rolled rod |
| IN718 `sigma_y`, `sigma_uts` | `lt-tobler` | 4, 76 and 295 only | Means of the individual transverse tensile results for one forging |
| IN718 `sigma_y`, `sigma_uts` | `lt-ono` | 4, 77 and 293 only | Second hot forging, double aged. Reported 0.2% proof stress and UTS |
| IN718 `sigma_y`, `sigma_uts` | `lt-ono-2006` | 20 only | AMS 5663 forging. Mean 0.2% proof stress and UTS at liquid hydrogen temperature |
| [IN718 AM](../materials/profiles/in718.md#obs-lt-in718-lp-ded) `sigma_y`, `sigma_uts` | `lt-ahmad` | 78.15 and 298.15 only | Heat-treated laser powder directed energy deposition (LP-DED), approximate chart readings |

The [existing NIST strain equation](nist.md) for IN718 covers 4–300 K. The [NASA handbook profiles](decisions/handbook.md) offer separate estimates of specific heat, density and electrical resistivity from 5 K, plus `E_unspecified`, `G_unspecified` and `nu_unspecified` from 100 K. Their conductivity spans 5–100 K and 150–1350 K with one point at 1367 K. Neither those handbook fits nor ultrasonic results fill static `E` or `nu`. A strength request between test temperatures fails. The 77 K conductor result has no interpolation to room temperature.

**What is missing?** Printed CuCrZr lacks cryogenic heat capacity and expansion here. The [conventional forged bar](studies.md) has separate low-temperature expansion data. Conventional IN718 results and handbook estimates remain independent of printed products. No lookup uses pure copper, substitutes another grade or infers thermal conductivity from electrical conductivity.

## Printed CuCrZr

[![Four LPBF treatments compared at shared temperatures, with yield and ultimate strengths from separate tensile tests at 77 K.](assets/plots/cucrzr-lpbf-cold.svg)](assets/tables/cucrzr-lpbf-cold.csv)

[Kim, Lee and Kim (2024)](https://doi.org/10.9714/psac.2024.26.2.024) report laser powder bed fusion of CuCr1Zr and 316L. The [paper, pp. 26–28](https://koreascience.or.kr/article/JAKO202423274140713.pdf#page=3) uses Table 4 twice. The first gives heat treatments, the second gives mechanical results. Table 5 supplies conductivity at comparison temperatures. The thermal and tensile specimens have different shapes and distinct condition IDs.

| Call `osl.get(...)` with | Treatment | Temperature range of `k` (K) |
| --- | --- | --- |
| [`"obs:lt-cucrzr-lpbf-ab"`](../materials/profiles/cucrzr.md#obs-lt-cucrzr-lpbf-ab) | No post-build treatment | 20–90 |
| [`"obs:lt-cucrzr-lpbf-da"`](../materials/profiles/cucrzr.md#obs-lt-cucrzr-lpbf-da) | 500 °C for 2 h | 8–293 |
| [`"obs:lt-cucrzr-lpbf-sa"`](../materials/profiles/cucrzr.md#obs-lt-cucrzr-lpbf-sa) | 950 °C for 30 min, furnace cooled | 20–90 |
| [`"obs:lt-cucrzr-lpbf-saa"`](../materials/profiles/cucrzr.md#obs-lt-cucrzr-lpbf-saa) | Same solution treatment and cooling, then 500 °C for 2 h | 20–90 |

```python
import opensolids as osl

part = osl.get("obs:lt-cucrzr-lpbf-ab")
samples = part.sweep("k", [8, 20, 40, 77, 90, 111], missing="none")
print([r.value if r else None for r in samples])
# [None, 20.7, 38.1, 53.3, 58.2, None]

for key, result in part.at(77).items():
    row, = result.records()
    print(key, result.value, result.units, row.condition_id, row.locator)
```

**Choose a treatment.** The block and bar results share the study's stated manufacturing and treatment group. Tests use distinct specimens. A single selected treatment has a fixed conductivity domain. A request above 293 K on the direct-aged block fails even if another condition has data there.

The CW106C powder specification alone cannot establish a C18150 grade or an individual build’s composition. Average porosities were 5.3% for the copper alloy and 2.8% for 316L, each from six randomly selected specimens. Individual coupon porosities, printing orientation and scan parameters remain unknown.

**Heat flow.** The authors used steady-state conduction and a temperature difference across a 25 × 25 × 50 mm block. We mark their comparison values `derived`. A comparison temperature may differ from the original test setpoint. The four shared temperatures are 20, 40, 77 and 90 K. Direct aging also includes 8, 111, 200 and 293 K. Intermediate estimates use straight lines within each series. At 293 K the solution-annealed table entry conflicts with the curve in Fig. 8. It is excluded. Keep the distinct [Zheng et al. room-temperature study](lookups.md#check-an-exact-condition) separate.

**Strength.** The 77 K bars were tested in liquid nitrogen with a 25 mm gauge length. Each group mean comes from three tests. The paper gives ± errors without a statistical definition. We retain the printed errors without interpreting them as standard deviations. The authors describe 0.2% offset yield for 316L. The copper yield definition is unresolved. The 316L means, 753 MPa yield and 1,103 MPa ultimate, are available only for `SS316L AM` at this coordinate. The records keep the original label STS 316L.

## CuCrZr conductivity

[![CuCrZr sheet conductivity by treatment and steady-state readings for a cold-rolled plate.](assets/plots/cucrzr-cryogenic.svg)](assets/tables/cucrzr-cryogenic.csv)

At 77 K the three sheet estimates run from about **70 to 268 W/(m·K)**. Compare the 20% plate and the three sheets separately. The plate has measurements below 5 K and no estimate at 77 K.

```python
import opensolids as osl

temperatures = [4, 5, 20, 77, 100]
for name in ("obs:lt-cucrzr-cr20", "table:vonka-x", "table:vonka-h", "table:vonka-a"):
    points = osl.get(name).sweep("k", temperatures, missing="none")
    print(name, [p.value if p is not None else None for p in points])
```

**Sheet.** [J. Voňka, Brno University of Technology (2011), pp. 21–28, Fig. 3.4](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29) describes 0.8 mm cold-rolled sheet with 0.71% Cr and 0.23% Zr. X is the supplied condition. A was annealed at 980 °C for 1.5 h and water quenched. H adds 5 h at 480 °C and slow cooling in air. No UNS designation is assumed.

OpenSolids locates the three measured symbol sets on the two logarithmic axes, excludes the calculated residual-resistivity-ratio (RRR) lines, resamples in log space and rounds to three significant digits. These standalone series have `origin="chart_estimate"` and no observation IDs. The library uses linear interpolation in K between the resampled values. The [source check](../tools/low_temperature_sources.py) compares the reconstructed curves against the measured markers. Its numerical tolerance tests the transcription only.

**Plate.** [Umezawa (2015), §§2–3 and Figs. 4–7](https://doi.org/10.1088/1757-899X/102/1/012006) reports precipitation-hardened Cu–0.3Cr–0.1Zr with minor Mg and Si. Final cold reductions of 20%, 40% and 60% have separate condition IDs. Only the 20% plate supplies thermal conductivity. The 41 included markers are on the lower trace in Fig. 7 within the stated 3.5–60 K test interval. Higher-temperature markers and the OFHC comparison are excluded. Both coordinates are approximate. The three-pixel reading allowance corresponds to about 7% in temperature and 8% in conductivity. The [conference slides](https://indico.cern.ch/event/344330/contributions/806887/attachments/677962/931458/presen.pdf#page=6) provide a second rendering of the tensile data.

## Printed Inconel 718

[![Conductivity, specific heat and strain for one aged SLM build with the three 77 K estimates highlighted.](assets/plots/in718-lpbf-cold.svg)](assets/tables/in718-lpbf-cold.csv)

[Weiss, Bagrets and Schulz (2024)](https://doi.org/10.1088/1757-899X/1302/1/012005) used selective laser melting (SLM) and cut specimens from an approximately 40 mm cube. They describe a 980 °C solution treatment for 1 h and aging for 8 h at 720 °C, cooling at 55 °C/h to 620 °C and holding there for 8 h. Table 5 gives typical composition limits. The powder chemistry, density of individual coupons and statistical scatter remain unknown here. The paper calls the build direction z and the in-plane direction x.

Choose `obs:in718-lpbf-aged-weiss` for this treatment and direction. The z strain has its own ID, `obs:lt-in718-slm-z-strain`. LP-DED tension, tests on other builds and handbook density belong to separate entries.

```python
import opensolids as osl

aged = osl.get("obs:in718-lpbf-aged-weiss")
for key in ("k", "cp", "eps_th"):
    point = aged.estimate(key, 77)
    print(key, point, point.reference_K)
    for row in point.records():
        print(row.T_K, row.unit, row.locator, row.history["reading_allowance"])
```

| At 77 K | Estimate | What supports it |
| --- | ---: | --- |
| Thermal conductivity, x | ≈ 6.04 W/(m·K) | Line between digitized markers at about 60.4 and 77.5 K |
| Specific heat | ≈ 178 J/(kg·K) | Line between markers at about 76.6 and 85.7 K. The paper gives J/(g·K) |
| Free strain, x | ≈ −2,150 µm/m | Chart reading relative to 290 K |
| Free strain, z | ≈ −2,110 µm/m | Separate chart reading in the observation catalog |

**Comparing length changes.** The NIST fit uses 293 K. The SLM result uses the explicit 290 K zero in Fig. 9a. For a common reference, rebase the SLM result within its own valid range. Keep the two material identities separate.

```python
import opensolids as osl

metal = osl.get("obs:in718-lpbf-aged-weiss")
cold, start = metal.sweep("eps_th", [77, 293], source="lt-weiss")
assert cold.reference_K == start.reference_K == 290
strain_from_293 = (cold.value - start.value) / (1 + start.value)
previous = osl.get("ref:in718-nist").estimate("eps_th", 77)
assert previous.reference_K == 293
print(strain_from_293, previous.value)
```

**Reading the plots.** The [paper, pp. 4–7](https://publikationen.bibliothek.kit.edu/1000180048/157840319#page=5) gives instrument and preparation details. The available plots contain markers and traces. The following limits describe what we could digitize. They do not establish the original instrument setpoints.

- **Conductivity.** Fig. 7b uses four probes. We kept 22 filled x markers, excluding the open z symbols, the bulk comparison line and the merged high-temperature tail. Section 3 describes the lower end as about 4 K. The database retains three lower plotted positions near 2.61, 2.87 and 3.23 K for inspection only. The profile begins at the nearest marker below 4 K, about 3.38 K, and ends near 181 K.
- **Specific heat.** Fig. 10a has 37 selected blue markers, about 3.55–270 K. We omit the overlapping tail. Section 4.4 describes one bulk property. The legend shows one 718 SLM series. The general x/z wording in the caption cannot establish two heat-capacity series.
- **Strain.** The two halves of the Fig. 9a legend match violet to x and blue to z, consistent with Fig. 8b. We read the violet trace from 4 to 300 K. Its 290 K zero follows directly from the reference definition. We retain the blue trace only through 90 K to avoid overlap. The difference at 77 K is comparable to the reading allowance. These estimates cannot demonstrate a directional effect.
- **Electrical conductivity.** Fig. 8b supplies 20 selected coordinates per direction on logarithmic axes. At 77 K the readings are roughly 1.07 and 1.06 MS/m. Query `property="electrical_conductivity"` in the catalog. The bulk comparison dots are excluded.

**How much precision?** Section 3 describes method uncertainties below 1% for transport in the selected range, about 0.5% for specific heat and about 30 µm/m for strain. Our additional two-pixel allowance corresponds to roughly 4% in temperature on the log axes, 4% in thermal conductivity, 9% in specific heat and 1% in electrical conductivity. On the strain plot it corresponds to about 2 K and 40 µm/m. These are reading allowances, with no assigned probability or confidence level. They do not cover specimen variation, interpolation or transfer to another build.

OpenSolids digitization and replot of *Cryogenic thermo-physical properties of additive manufactured materials*, K.-P. Weiss, N. Bagrets and C. Schulz, IOP Conference Series: Materials Science and Engineering **1302** (2024) 012005, [DOI](https://doi.org/10.1088/1757-899X/1302/1/012005), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Export the plotted inputs](assets/tables/in718-lpbf-cold.csv) or run `python examples/19_cryogenic_properties.py --slm`.

## Inconel 718 transport

[![The NIST fit and the age-hardened NBS tabulation with their signed relative differences at shared temperatures.](assets/plots/in718-cryogenic.svg)](assets/tables/in718-cryogenic.csv)

The [NIST cryogenic fit](https://trc.nist.gov/cryogenics/materials/Iconel%20718/Inconel718_rev.htm) has its own entry, `ref:in718-nist`. At 20 K the fit gives about **2.96 W/(m·K)**. [Hust, Weitzel and Powell (1971), Table 8](https://nvlpubs.nist.gov/nistpubs/jres/75A/jresv75An4p269_A1b.pdf#page=5) give **2.40** for their age-hardened specimen. Their 39 published coordinates include 75 and 80 K. A request at 77 K on `lt-hust` interpolates those two entries. The lower panel computes `100 × (table / NIST − 1)` only where both sources have support. The difference cannot establish an uncertainty interval or independent replication.

```python
import opensolids as osl

nickel = osl.get("obs:lt-in718-age-hardened")
result = nickel.estimate("k", 77, source="lt-hust")
assert result.basis_K == (75, 80)
for row in result.records():
    print(row.T_K, row.value, row.unit, row.locator, row.basis)
```

The NBS values describe one specimen, Rockwell C39. Table 8 contains smoothed results. We retain 5.86 W/(m·K) at 65 K because printing precision in the published coefficients can explain the rounding difference. The electrical resistivity column agrees with powers `i−1` of log temperature while the printed Eq. 2 shows `i+1`. We keep the table, flag the discrepancy and supply no revised equation. The derived Lorenz number is consistent with conductivity times resistivity divided by temperature within the rounding of the printed columns.

All **39 thermopower entries are held**. The displayed Eq. 3 and coefficients do not reproduce the absolute column in our check. The original experiment used a silver reference. Resolving the fitted quantity, reference conversion and units requires further evidence. Use `held=False` for an unheld selection. This still includes fitted and derived results.

**Check on the silver reference.** Page 275 cites [Borelius et al. (1932), Tables II and III](https://dwc.knaw.nl/DL/publications/PU00016184.pdf#page=4) for the normal silver wire. Taking the difference between the Inconel 718 and Hastelloy X columns in Tables 8 and 9 cancels a common additive reference term. We tested the hypothesis that this difference is 0.1 times the difference of the two Eq. 3 evaluations using Tables 4 and 5. Across 39 shared temperatures the largest absolute residual is 0.00826 µV/K. Rounding each column to 0.01 µV/K permits up to 0.01 µV/K in the difference. This comparison constrains the **difference** only. The scale factor and absolute correction remain unverified. The check changes no stored value.

**After vacuum annealing.** [Hust and Sparks, NBS 9775, §§3–5 and Table 7](https://ntrs.nasa.gov/api/citations/19710024976/downloads/19710024976.pdf#page=31) describe a previously tested specimen annealed at 1035 °C for 1 h in vacuum and air cooled. Select `study:hust70-718-annealed`. At 20 K the table gives 2.93 W/(m·K). Its 40 temperatures cover 6–280 K. The authors’ 95% measurement estimates are 0.25% for resistivity and 0.70% for conductivity from 50 to 200 K. No fit or interpolation uncertainty is inferred. Density is available only at 20 °C. The specimen's B85 mark stays in the metadata.

The hashes cover the [specimen facts](../tests/fixtures/nbs9775-specimen.csv) and [normalized numerical columns](../tests/fixtures/nbs9775-table7.csv) checked against the two NASA text renderings. Several Table 3 fit coefficients are unclear. We interpolate Table 7. At eight temperatures the printed Lorenz ratios disagree with the rounding intervals of `k × resistivity / T` at the final decimal place. The ratios are diagnostic only. Thermopower is outside this transcription.

## Tensile and elastic properties

[![Eight test groups at 4 K, 20 K, 76 K, 77 K and 78.15 K. Yield and ultimate strengths use separate symbols.](assets/plots/tension-cryogenic.svg)](assets/tables/tension-cryogenic.csv)

**CuCrZr.** [Han et al. (2025), Table 1](https://doi.org/10.3390/ma18112648) report 134 GPa unload/reload modulus, 655 MPa yield and 708 MPa ultimate strength at 77 K for CuCrZr_21017. The batch has nominal 0.5% Cr and 0.05% Zr. The table leaves the yield offset unresolved. Its electrical measurement is expressed in % IACS and converted with [100% IACS = 58 MS/m](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular447.pdf). The Umezawa plate series use 0.2% offset proof stress. The chart reading allowances are ±10 MPa and ±2 percentage points in elongation and area reduction. The small differences among reductions can fall within those limits.

**Drawn wires.** [Niu, Toplosky and Han (2022), Table I](https://doi.org/10.1109/TASC.2022.3152992) report unload/reload modulus and strengths at 77 K. The larger wire (`CCZL`) was age hardened before drawing. The smaller wire (`CCZS`) came from a separate batch and was aged after drawing. The authors give a range for the aging time. The two sections and the 2025 conductor stay separate. The reported ± terms have no stated statistical interpretation. Both wire conditions are available through `obs.low_temperature()`. In the condition catalog, `obs:lt-cucrzr-cczl` and `obs:lt-cucrzr-cczs` also include the 295 K mechanical points and the 77 and 295 K fracture elongations and electrical results from Tables I–II. The two temperatures remain isolated. The original observation rows and their identifiers are unchanged.

**Forged IN718.** [Tobler (1976), Table 1](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir76-839.pdf#page=108) reports 0.2% offset tensile tests transverse to a solution-treated, double-aged forging. The 76 K summary pairs 1.342 GPa with 197.4 ksi. The individual GPa cells give 1.3425 GPa, about 194.7 ksi. The profile averages only individual values. At 295 K one test lacks yield strength, so two tests contribute yield and three contribute ultimate strength. Identical ultimate strengths on two 76 K rows remain separate tests.

[Ono et al. (2004), §2 and Table 2](https://www.jstage.jst.go.jp/article/matertrans/45/2/45_2_342/_pdf#page=2) report a separate hot forging. They solution treated it at 1,233 K, water quenched it and aged it at 993 K and 898 K for eight hours each. The 77 K proof stress is 1,327 MPa and ultimate strength is 1,640 MPa. The paper leaves the tensile specimen count and orientation unspecified. At 4 K both studies have data. Choose the forging explicitly. The current `obs:lt-in718-hot-forged` also supplies elongation and area reduction directly from Table 2. [High-cycle results](studies.md#cryogenic-fatigue-of-in718) have separate IDs.

**At 20 K.** [Ono et al. (2006), §§2–4.1 and Table 1](https://www.jstage.jst.go.jp/article/kjsass/54/632/54_259/_pdf#page=2) report **1,432 MPa** 0.2% proof stress, **1,820 MPa** ultimate strength, **16%** total elongation and **15%** reduction of area for an AMS 5663 forging. The lower panel identifies INCONEL 718. The upper panel concerns a titanium alloy. Section 4.1 describes averages and identifies a 1,233 K solution treatment. The paper leaves the sample count, spread, orientation and aging schedule unresolved. The strength pairs at 4, 77 and 293 K match the 2004 paper exactly. The low-temperature tensile pack takes only the four 20 K results from 2006, without assuming the two studies used the same specimens or copying the earlier aging schedule. No 20 K strength transfers to printed 718.

```python
import opensolids as osl

for suffix in ("forged-transverse", "hot-forged", "ams5663-20k"):
    nickel = osl.get("obs:lt-in718-" + suffix)
    points = nickel.sweep("sigma_y", [4, 20, 76, 77], units="MPa", missing="none")
    print(nickel.id,
          [p.value if p else None for p in points])
# obs:lt-in718-forged-transverse [1408.0, None, 1342.5, None]
# obs:lt-in718-hot-forged [1414.0, None, None, 1327.0]
# obs:lt-in718-ams5663-20k [None, 1432.0, None, None]
```

**Printed IN718.** [Ahmad et al. (2022), Fig. 5b](https://doi.org/10.1016/j.msea.2022.143528) report the LP-DED condition at −195 °C and 25 °C. The [related NASA presentation](https://ntrs.nasa.gov/citations/20220016353) helps identify the process. Reading allowances of ±15 MPa and ±2 percentage points are separate from specimen scatter. The build direction, heat-treatment schedule, sample count and yield offset are left unresolved here. Keep laser powder bed fusion (LPBF) separate. At 77 K the ordinary IN718 profile selects Ono. The AM strength profile has a gap.

**Dynamic response.** [Weston and Ledbetter (1975), Figs. 1–5](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir75-810.pdf#page=193) report 10 MHz pulse-echo measurements on as-received hot-rolled rod. We read only the solid 718 curves at 22 chosen coordinates, excluding X-750. Those coordinates describe fitted curves. They do not identify individual tests. The observation keys `E`, `nu`, `shear_modulus`, `bulk_modulus` and `longitudinal_modulus` all carry `method="dynamic_ultrasonic"` and `basis="digitized_fit"`. The profile exposes the first two as `E_dynamic` and `nu_dynamic`. Each row records the allowance for reading the scan.

**Density and hardness.** [Weston and Ledbetter, Table 1](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir75-810.pdf#page=198) list 8.229 g/cm³ at 294 K for this rod. `osl.get("obs:lt-in718-hot-rolled").rho(294)` returns 8,229 kg/m³. The 425 DPH measurement at 1 kg has no temperature, so use `.nominal("vickers_hardness", units="kgf/mm^2")`. [Hust et al., Table 1](https://nvlpubs.nist.gov/nistpubs/jres/75A/jresv75An4p269_A1b.pdf#page=2) give 39 HRC for a different age-hardened specimen. Use `osl.get("obs:lt-in718-age-hardened").nominal("rockwell_c")`. The two hardness scales and two product histories remain distinct.

## Fracture toughness

[Tobler, Table 2, pp. 92 and 99](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir76-839.pdf#page=109) gives 11 compact-tension results for the forging at 4, 76, 195 and 295 K. We retain the reported values in MPa·√m, thickness, crack geometry, load ratio and original specimen numbers. The report states an acceptable crack-length-to-width ratio of 0.45–0.55. Its text mentions three exceptions. Four tabulated ratios exceed 0.55, so specimens 2, 8, 9 and 14 carry the `lt-tobler-geometry` hold. The remaining seven are historical test results. No profile provides a fracture-toughness curve or a modern qualification judgment.

```python
from opensolids import observations as obs

db = obs.low_temperature()
tests = db.find(property="fracture_toughness", temperature=4, held=False)
assert len(tests) == 2
for test in tests:
    print(test.specimen_id, test.value, test.unit, test.history["a_over_W"])
```

## Inspect the database

The `low-temperature` pack has **568 records from 11 sources and 27 conditions**, including ambient comparisons and 43 holds. There are 74 measured results, 60 derived values, 207 digitized markers or trace readings, 110 readings from fitted curves and 117 tabulated fit values. The Voňka estimates, NIST equation and two optional local thesis readers are separate. The older [printed aluminum pack](cryogenic_observations.md) remains available as `obs.cryogenic()`. Use `obs.bundled()` to search all installed packs together.

```python
from opensolids import observations as obs

db = obs.low_temperature()
assert len(db.find(held=False)) == 525
for row in db.find(material="CuCrZr", property="sigma_y", temperature=77):
    print(row.condition_id, row.value_SI / 1e6, "MPa", row.basis)

row = db.get(condition_id="lt-in718-lp-ded", property="sigma_y", temperature=78.15)
print(row.original, row.history, row.source.url)
```

| Condition ID | Rows | Unheld quantities |
| --- | ---: | --- |
| `lt-cucrzr-lpbf-da-k` | 8 | Conductivity from the direct-aged block |
| `lt-cucrzr-lpbf-ab-k`, `lt-cucrzr-lpbf-sa-k`, `lt-cucrzr-lpbf-saa-k` | 4 each | Conductivity for each of the other treatments |
| `lt-cucrzr-lpbf-ab`, `lt-cucrzr-lpbf-da`, `lt-cucrzr-lpbf-sa`, `lt-cucrzr-lpbf-saa` | 2 each | Yield and ultimate strength for each treatment |
| `lt-316l-lpbf-ab` | 2 | Yield and ultimate strength for as-built 316L |
| `lt-cucrzr-21017` | 10 | Modulus, yield, ultimate strength, area reduction, electrical conductivity |
| `lt-cucrzr-cczl`, `lt-cucrzr-cczs` | 3 each | Unload/reload modulus and tensile strengths at 77 K for the two drawn wires |
| `lt-cucrzr-cr20` | 53 | Yield, ultimate strength, elongation, area reduction and thermal conductivity |
| `lt-cucrzr-cr40`, `lt-cucrzr-cr60` | 12 each | The four tensile quantities for each final reduction |
| `lt-in718-age-hardened` | 156 | Conductivity, electrical resistivity and Lorenz number. The total includes 39 held thermopower entries |
| `lt-in718-hot-rolled` | 110 | Five dynamic elastic quantities |
| `lt-in718-forged-transverse` | 27 | Individual yield, ultimate strength, elongation and area reduction |
| `lt-in718-hot-forged` | 6 | Proof and ultimate strengths, second forging |
| `lt-in718-ams5663-20k` | 4 | Mean proof stress, UTS, total elongation and reduction of area at 20 K |
| `lt-in718-forged-compact` | 11 | Seven individual fracture results. Four additional results carry geometry holds |
| `lt-in718-lp-ded` | 6 | Yield, ultimate strength and elongation |
| `lt-in718-slm-x-transport`, `lt-in718-slm-z-transport` | 42 and 20 | Thermal conductivity in x only, electrical conductivity in each direction |
| `lt-in718-slm-heat` | 37 | Specific heat, one series |
| `lt-in718-slm-x-strain`, `lt-in718-slm-z-strain` | 19 and 7 | Axial strain with a 290 K reference |

```sh
opensolids get "obs:lt-cucrzr-lpbf-saa" --property k --temperature 77
opensolids observations --low-temperature --condition-id lt-cucrzr-cr40 --temperature 77
opensolids observations --low-temperature --property sigma_y --temperature -195 --temperature-unit degC --unheld
opensolids get "IN718" --property k --temperature 20 --source lt-hust
```

## CSV and SQLite

[Download all 568 records as CSV](../materials/low_temperature.csv) or generate the same rows locally from the installed library. The [export script](../examples/20_export_low_temperature.py) uses the Python standard library and OpenSolids. Run it from the checkout. Use a new filename for the SQLite database.

```sh
python examples/20_export_low_temperature.py --sqlite cryogenic.sqlite
```

Query `unheld` for the 525 rows without review holds. The `observations` table includes every row, and `sources` gives the 11 source credits. For example, this query selects the four printed copper treatments at 77 K.

```sql
SELECT state, value_SI, unit_SI, method, basis, condition_id, row_id
FROM unheld
WHERE material = 'CuCrZr' AND route = 'LPBF' AND property = 'k' AND T_K = 77
ORDER BY value_SI DESC;
```

In both formats `value`, `temperature` and `uncertainty` keep original units and the text of the transcription or chart reading. Use `value_SI`, `unit_SI`, `T_K` and `uncertainty_SI` for numerical work. For strain, `reference_K` is the reference temperature and `expansion_kind` describes the quantity. Missing uncertainties stay blank in CSV or null in SQLite. The `history`, `flags`, `holds` and `transformations` fields contain JSON. A zero in `held` still permits digitized and fitted values. Filter by `basis` and `method` as well. These exports are a snapshot of the installed pack and cannot be opened as the separate historical research archive.

## Read the optional CuCrZr thesis

[Pedro Henrique Fernandes Oliveira (2021), UFSCar](https://repositorio.ufscar.br/items/0dacd081-6011-48ac-b925-82ee23002596) tested hot-rolled CuCrZr before equal-channel angular extrusion. The [original thesis](https://repositorio.ufscar.br/server/api/core/bitstreams/857a3298-24cb-420e-a3ed-094a963753ab/content#page=138) separates compression from in situ tension. The material in Table 3.2 differs from the printed alloy. See the repository’s [CC BY-NC-ND 3.0 BR terms](https://creativecommons.org/licenses/by-nc-nd/3.0/br/).

Install `opensolids[pdf]` and use a local copy of the original PDF. With `from opensolids import observations as obs`, call `local = obs.oliveira("oliveira.pdf")` and `local.find(property="sigma_y_true", temperature=123.15)` to see all three tensile treatments. The CLI equivalent is `opensolids observations --oliveira oliveira.pdf --property sigma_y_true --temperature -150 --temperature-unit degC`. The reader verifies the original file, treatment labels and two tables in memory. It makes no network request. The PDF and its 26 results are outside the bundled database and profiles.

| Source and test | Temperatures as printed | Fields in the local catalog |
| --- | --- | --- |
| Table 4.1, p. 106, compression of the solution-treated alloy | −196, −150, −80 and 25 °C | `compressive_yield` and `stress_compressive_true_65`, positive true stress magnitudes in MPa. The yield heading includes 0.002. The second column is for a compressive strain magnitude of 0.65 |
| Table 4.2, p. 110, tension along the rolling direction | −150 and 25 °C | `sigma_y_true`, `sigma_uts_true` in MPa and `uniform_true_strain` as a fraction. The solution-treated condition and the two aging schedules (450 °C for 120 min and 500 °C for 90 min) remain separate |

**How to compare.** The compression panel excludes the separate pure copper results. The initial strain rate is 0.001 per second. The source describes the colder tensile test as approximately −150 °C. At its printed precision this converts to 123.15 K. Likewise, −196 °C gives 77.15 K. Neither conversion establishes the temperature to hundredths of a kelvin. The ± terms lack a verified statistical definition. The table identifies true stresses. Keep them separate from engineering strengths and preserve the table’s strain convention. The related [conference paper, Fig. 1](https://www.metallum.com.br/24cbecimat/anais/PDF/IIId09-012.pdf#page=3) plots nominal stress with a different composition label and rounded temperatures. We extract no extra values from that plot.

## Read the optional LPBF thesis

[Fernanda Mariano Pereira (2025), UEPG, Table 6](https://ri.uepg.br/handle/123456789/5943) compares aged forgings, as-built LPBF and aged LPBF at −180 °C, −75 °C and a room-temperature label. To inspect an original local copy, install `opensolids[pdf]` and call `obs.pereira("thesis.pdf")` or `opensolids observations --pereira thesis.pdf --unheld`. The reader checks the original file and normalized table, reads in memory and makes no network request. It preserves RT as a label. The nine ultimate strengths remain held because the table and the peaks in Figs. 80–82 need reconciliation. The summary statistic is unspecified. The thesis and its 18 values are excluded from the distributed database and profiles. See the repository’s [CC BY-NC-ND 3.0 BR terms](https://creativecommons.org/licenses/by-nc-nd/3.0/br/).

## Other sources screened

- [Wells, Wright and Hastings, NASA/TM-2005-213948, p. 3](https://ntrs.nasa.gov/citations/20060008099) give two average strengths for nonstandard-aged sheet tested in liquid hydrogen. The materials paragraph identifies the fluid. The following temperature table covers crack-growth experiments. Assigning the latter temperatures to the tensile averages would require another source.
- [Dryad, version 4, DOI 10.5061/dryad.jm63xsjk3](https://doi.org/10.5061/dryad.jm63xsjk3) lists stress–displacement files and microscopic deformation fields. The listed displacement alone cannot establish the specimen strain required for a tensile modulus or an offset yield calculation. These files are outside the pack.
- [Preston, Bretherton and Forty, VTT Symposium 220, p. 101](https://publications.vtt.fi/pdf/symposiums/2002/S220.pdf#page=102) describe CuCrZr heat capacity and expansion measurements from room temperature up to 400 °C. They provide no basis for extending either property into the cryogenic range.
- [Thiede, DLR-FB 2019-23, pp. 50–54](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf#page=70) lists CuCrZr thermal parameters at 0 and 160 K in [Table 4.1](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf#page=73). The 160 K heat capacity, 428.16 J/(kg·K), follows directly from the cooling regression in Eq. 4.9. The calorimetry plotted in Fig. 4.2 begins near 300 K. [Kringe, DLR-FB 2025-10, Table 4.4](https://elib.dlr.de/213982/1/DLR-FB-2025-10%282%29.pdf#page=80) cites Thiede and rounds that value to 0.428 kJ/(kg·K). The adjacent Table 4.3 concerns Cu-HCP. Neither publication establishes an independent low-temperature measurement of CuCrZr heat capacity. We exclude these model inputs from the cold curves.
- The [NIMS Space Use Materials Strength Data Sheets](https://sds.nims.go.jp/) list further 718 tests. Our 20 K results come from the [published Table 1](https://doi.org/10.14822/kjsass.54.632_259). The index alone gives no values. The service requires registration and restricts bulk collection. No gated data are packaged.

## Reproduce the checks

Run `python tools/low_temperature_observations.py` in the checkout for a byte-for-byte offline rebuild check. [Controls and source URLs](../tools/data/low_temperature.json) record each filename and SHA-256. To repeat the primary-source checks with local copies, place all files from `sources` and `checks` in one directory using their `filename` fields. The IOP digest uses normalized body text and the four grayscale panels to omit the personalized cover sheet. The other files use the original bytes.

```sh
python tools/low_temperature_observations.py --raw /path/to/originals
python tools/observation_gate.py
python tools/condition_gate.py
```

To test the optional readers with original PDFs, set `OPENSOLIDS_OLIVEIRA_PDF` and `OPENSOLIDS_PEREIRA_PDF` to their respective paths and run `python -m pytest tests/unit/test_oliveira.py tests/unit/test_pereira.py` with the PDF extra installed. The offline tests use invented tables.

The optional raw check requires PyMuPDF, Pillow, NumPy, SciPy and OpenSolids. It checks table cells against the PDFs, publisher XML or scan, tests equations and units, and replays chart calibration and extraction. The [controls](../tests/fixtures/verification/README.md) include independent 77 K sheet checkpoints. [Data notices](../NOTICE.md) identify the authors, licenses and transformations. NBS material is republished courtesy of NIST.
