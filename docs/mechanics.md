# Mechanical tests and model assumptions

[Selection and coverage](profiles.md) · [Solver methods](solver.md) · [Mechanical example](../examples/22_mechanical_tests.py) · [Studies and gaps](studies.md)

Use test records for the actual specimen, loading mode and history. The library also accepts explicit model parameters. No curve is fitted automatically and **no life, rupture or strength result is a design allowable**.

The [published fits index](../materials/published_models.csv) lists temperature, load or rate limits and source hashes. Each line is a separate calibration. Get the full coefficients with `m.published_models()` or find `published_models` under the condition ID in [the offline catalog](../materials/profiles.json). The cycle temperatures of an in-phase test describe one waveform. They do not give an isothermal validity interval.

## Stress and strain

```python
import opensolids as osl

m = osl.get("obs:ni-625-b2-x-0")
curve, = m.stress_strain("RT", specimen_id="0-X.01-1")
print(curve.strain, curve.stress_Pa, curve.plastic_strain())
print(curve.nominal_rate_per_s, curve.records()[0].locator)
assert not m.stress_strain(298.15)

compression, = osl.get("obs:ni-625-b3-bd").stress_strain(523, specimen_id="V1")
assert compression.strain[0] == -0.01
assert compression.stress_Pa[0] == -675e6

plate = osl.get("obs:dlr19-cucrzr-800k-20h")
trace, = plate.stress_strain(800)
print(trace.specimen_id, len(trace.strain), trace.notes)
```

The [NIST AM Bench workbooks](ambench.md) support 92 IN625 tensile specimens at three discrete true strains and six compression cylinders at 298, 523 or 773 K. The three tensile points do not define yield or a complete flow curve. Compression stress and strain are negative in these objects. `records()` preserves the source magnitudes. No slope transfers from another direction. Supply `modulus_Pa=` to `plastic_strain` when a matched slope is unavailable and keep that assumption.

[Compare the six DLR series](../examples/plots.md#hot-cucrzr-tension) · [Export the points](assets/tables/cucrzr-tension.csv)

For [DLR copper tests](studies.md#dlr-copper-tests-and-model), select the temperature **and** the prior exposure. The six series contain 413 digitized marks. `specimen_id` identifies a plotted series. No individual coupon ID or strain rate is inferred. Keep the coordinates paired in plot order. The original figure does not establish a loading timeline or an elastic fit. `stress_reading_allowance_Pa` and `strain_reading_allowance` describe plot resolution only.

For engineering strain e and tensile engineering stress s in the uniform region, `osl.mechanics.engineering_to_true(e, s, uniform_limit=...)` uses ln(1+e) and s(1+e). The caller supplies the measured limit. The conversion assumes uniform, approximately volume-preserving deformation. It is invalid after necking. True plastic strain subtracts σ/E from true total strain. Negative residuals remain visible. See [Abaqus, defining plastic behavior](https://abaqus.uclouvain.be/English/SIMACAEMATRefMap/simamat-c-plastic.htm).

### GRCop-84 strain-rate fits

The [NASA sheet tests, Eq. 38 and Table 11](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf#page=74) give a logarithmic dependence on nominal tensile strain rate. Use one sheet state and specify the test temperature. A strength returned here is the result of a fit. It does not give a stress–strain curve.

```python
sheet = osl.get("study:ellis12-84-sheet-cr47")
hot = sheet.tensile_rate_fit(673.15)
print(hot.rate_range_per_s)
print(hot.sigma_y_02([2.8e-5, 1e-4], units="MPa"))
print(hot.sigma_uts(1e-4))  # Pa
print(hot.elongation(1e-4, units="%"))  # 12.07
ambient = sheet.tensile_rate_fit(None)  # printed RT label only
print(ambient.sigma_y_02(1e-4, units="MPa"))  # 493.01
```

Use `study:ellis12-84-sheet-annealed` for the annealed sheet. Both treatments support 2.8 × 10⁻⁵ through 8.3 × 10⁻³ s⁻¹ at reported room temperature, and through 8.3 × 10⁻⁴ s⁻¹ at 400 °C. The upper limit follows the corresponding panel in Fig. 44. No fit applies at a guessed room temperature or between the tests. A temperature-only query returns `strain_rate_required` in the coverage report. Use `published_models` in the report or snapshot to read the coefficients, source units, limitations and hashes.

## Directional dynamic stiffness

The [Hayward 316L specimens](studies.md#scan-speed-and-resonant-ultrasound) have five independent coefficients for a transversely isotropic fit. Axis 3 follows the build axis. The matrix uses Voigt order **11, 22, 33, 23, 31, 12** with engineering shear strains.

```python
import opensolids as osl

m = osl.get("study:hayward-316l-800-transverse")
D = m.dynamic_stiffness(units="GPa")
print(D.matrix)
print(D.young([[0, 0, 1], [1, 0, 1], [1, 0, 0]]))
print(m.nominal("C33_dynamic")["evidence"])
```

Directions are in specimen coordinates. For the unit vector (x, y, z) the stress vector b is (x², y², z², yz, zx, xy). The directional dynamic modulus is 1 / (bᵀ D⁻¹ b). The calculation enforces [positive definiteness](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEMATRefMap/simamat-c-linearelastic.htm) and excludes singular and numerically unresolved matrices. It supplies no propagated uncertainty without a covariance model.

For a local dynamic fit, supply `C11_dynamic`, `C13_dynamic`, `C33_dynamic`, `C44_dynamic` and `C66_dynamic` tables on one condition. `m.dynamic_stiffness(T)` requires all five at that temperature. A missing temperature selects only nominal reports. These constants never contribute to static `E`, `nu` or stress analysis coverage.

## Fatigue, rupture and secondary rates

```python
fatigue = osl.get("obs:dur-al-l1").fatigue_tests("RT")
for test in fatigue:
    print(test.count, test.count_unit, test.cycles, test.right_censored)
    print(test.stress_amplitude_Pa, test.mean_stress_Pa, test.record().locator)

creep = osl.get("obs:dur-718-lpbf-x").creep_tests(863.15)
for test in creep:
    print(test.initial_stress_Pa, test.rupture_s)
```

[![Low-cycle fatigue results by strain setting.](assets/plots/grcop-lcf.svg)](assets/tables/grcop-lcf.csv)

The [GRCop summary tables](studies.md#manufacturing-and-cyclic-comparisons) use `fatigue_cycles` for an observed group count under the stated test setting. `fatigue` means an evaluable constitutive law. Group statistics never become individual specimen records.

The test view preserves 280 mechanically controlled fatigue rows including 37 lower bounds. AlSi10Mg counts reversals. Dividing by two gives cycles. IN718 rotating bending uses cycles. The 316L strain-controlled tests supply strain amplitude. A runout is right-censored at its test limit. Preserve specimen geometry, surface, stress ratio, frequency, environment, control mode and failure definition. See [bending](bending_observations.md) and the [observation guide](observations.md).

[Forged IN718 high-cycle tests](studies.md#cryogenic-fatigue-of-in718) use tension–tension loading. Check `test.approximate` and `test.right_censored` independently. A plot reading can also be a lower bound. Its reading allowances refer to the graph, with one on the logarithm of life and the other on stress amplitude in pascals.

[Two coated panel tests](studies.md#surface-tests) also appear in `fatigue_tests()`. They have no stress ratio, isothermal setpoint or transferable fatigue life. Use `test.record().loading` to see the thermal cycle, geometry context and coolant conditions.

[CuCrZr cyclic holds](studies.md#cucrzr-cyclic-holds) preserve dwell in seconds at **each** extreme. `None` means a dwell is unavailable. Zero means the report gives zero. A test with compression and tension holds cannot directly calibrate a tensile-only hold calculation.

```python
tests = osl.get("obs:singh05-cucrzr-pa").fatigue_tests(573)
for r in tests:
    print(r.stress_amplitude_Pa, r.hold_per_extreme_s, r.cycles, r.right_censored)
```

The 68 unheld rupture endpoints include the 590 °C, 500 MPa IN718 result at 164.67 hours. Consult the [test histories and exclusions](creep_observations.md) and [316L results](service_observations.md). A rupture endpoint alone cannot supply a secondary creep rate. A test series alone never enables an analysis in `check_coverage`.

The [elevated aluminum tests](studies.md#elevated-temperature-aluminum) add 78 cases with paired reductions of secondary slope. Each test has `rupture_s is None`. `case_id` identifies a table row, not a manufacturer specimen number.

```python
plate = osl.get("obs:allen12-6061-t651")
case = plate.creep_tests(573.15)[0]
assert case.initial_stress_Pa == 80e6
for row in case.records():
    print(row.property, row.value_SI, row.unit_SI)
```

### IN718 rupture and thermal fatigue

[Bast and Boyce, NASA CR-198426](https://ntrs.nasa.gov/citations/19960008692) compile two different experiments. Their Table A.6 identifies distinct stock and thermal histories. The flat pancake has a two-hour anneal and air cooling. The round forging has a one-hour anneal and water quench. Both have two aging holds.

```python
from opensolids.units import UREG

bars = osl.get("obs:bast95-718-rupture")
for case in bars.creep_tests(UREG.Quantity(1100, "degF")):
    print(case.stress_Pa, case.rupture_s)

forging = osl.get("obs:bast95-718-tmf")
fit = forging.tmf_fit()
print(fit.plastic_strain_amplitude([45, 140, 750, 9750]))
print(fit.life(plastic_strain_amplitude=0.0011))
```

**Rupture.** Table A.5 pairs 28 rupture times with stresses at 1000, 1100, 1200 and 1300 °F (Barker, Ross and Radavich, ref. 2). The original loading control and initial section convention are unclear, so `initial_stress_Pa` stays empty. [NASA CR-195284, Table A.3](https://ntrs.nasa.gov/citations/19940024337) repeats those data. Count them once.

**Fixed waveform.** Table 7 gives four tests credited to Kuwabara, Nitta and Kitamura (ref. 17). Strain and temperature follow synchronous triangles between 600 and 1200 °F at 0.0056 Hz. Read `test.temperature_range_K` and `test.plastic_strain_amplitude`. No single temperature applies. The source calculated stress from a nominal modulus. Equation 12 states 25 million psi, while the ratio of stress to elastic strain in all four printed rows implies 25.3 million psi. We retain `test.calculated_stress_amplitude_Pa`, keep `stress_amplitude_Pa` empty and infer no modulus.

**Fit boundaries.** Table 8 supplies three separate regressions. The stress and plastic strain fits use twice the cycles to failure. `life` inverts just one at a time over the fitted amplitudes for 45–9,750 cycles. A measured amplitude can fall outside those fitted limits. `cyclic_stress` uses a separate power law for plastic strain amplitudes of 0.0003–0.005. This fit cannot establish an isothermal fatigue curve, a mean stress correction or another waveform. The [source checks](../tools/verify_studies.py) independently regress all three pairs of coefficients.

Use `m.published_models()` to discover calibrations without applying them. A material snapshot includes their source rows and bounds. Use `mechanics.restore_model(m, model.snapshot())` to check the source, version and condition before reuse.

### Published CuCrZr rate fits

[![CuCrZr constant-load creep rates by treatment](assets/plots/cucrzr-creep.svg)](assets/tables/cucrzr-creep.csv)

```python
rod = osl.get("obs:degroh07-cucrzr-ar")
fit = rod.creep_rate_fit(773.15)
print(fit.stress_range_Pa, fit.rate(170e6))  # 1/s at an initial 170 MPa
print(fit.snapshot()["publication"])
for r in fit.records():
    print(r.loading["stress_MPa"], r.value_SI)
```

[NASA/TM–2007-214663](https://ntrs.nasa.gov/citations/20070017311), Tables 10–11. Use initial stress in Pa under constant load in vacuum. The published relation uses A × (stress in MPa)ⁿ. The endpoints below are the observed stress extrema. There is no interpolation in temperature.

| CuCrZr condition | 773.15 K | 923.15 K |
| --- | --- | --- |
| `obs:degroh07-cucrzr-ar` | 140–210 MPa, 7 tests | 25–34 MPa, 3 tests |
| `obs:degroh07-cucrzr-935` | 67–84 MPa, 4 tests | 25–34 MPa, 4 tests |

To check temperature support, pass `properties=["creep_rate"], models=[fit]` to `check_coverage`. A rate fit alone never enables a creep history or rupture prediction. The measurements scatter around the regression. Case-level lives and rates remain available from `rod.creep_tests(T)`.

## Explicit user laws

These functions take one material, a cited source, explicit assumptions, supported temperatures and parameter limits. Coefficients are user inputs. The following fixture checks arithmetic with invented numbers for a **software test only**. It is outside the material catalog.

```python
from opensolids import mechanics

demo = osl.custom("Fixture", osl.table("rho", [300], [10]),
                  process="test", condition="synthetic", source="software example")
law = mechanics.basquin(demo, temperature_K=[300], cycle_range=(100, 1e6),
                        strength_Pa=[5e8], b=[-0.1],
                        source="synthetic software test",
                        assumptions="uniaxial, fully reversed")
amplitude = law.amplitude(300, 100)
assert law.life(300, amplitude) == 100
again = mechanics.restore_model(demo, law.snapshot())
assert again == law
report = demo.check_coverage((300, 300), ["fatigue"], models=[law])
assert report["supported"] and not report["design_allowable"]
```

The domain is point-only by default. With `interpolation="linear"` coefficients vary linearly with temperature and, for hardening, with log strain rate between supplied knots. Model coverage checks the **temperature domain only**. Each evaluation separately enforces the other limits. Use SI values in Pa, s and K, dimensionless strain and cycles N. Record the model and material snapshots together.

| Entry in `osl.mechanics` | Scope |
| --- | --- |
| `hardening` | Small-strain isothermal uniaxial increments. Linear isotropic hardening grows the yield radius with accumulated plastic strain. Linear kinematic hardening shifts its center with signed plastic strain. Use either or both, or zero for ideal plasticity. The plastic increment magnitude is the excess trial stress divided by E + Hᵢ + Hₖ. `history` starts from a virgin state, holds nominal rate magnitude fixed and checks total and accumulated strain limits. |
| `basquin` | Fully reversed stress amplitude σ′f (2N)ᵇ. Bounds apply in cycles. |
| `strain_life` | Morrow mean-stress correction to the elastic term plus Coffin–Manson plastic strain. Total strain amplitude is (σ′f − σmean) (2N)ᵇ / E + ε′f (2N)ᶜ. The inverse remains inside the specified cycle range. |
| `norton` | Secondary creep only under fixed tensile stress and temperature. Rate is the supplied reference rate times (σ / σref)ⁿ. `strain` multiplies this rate by hold duration. |
| `rupture` | User-calibrated positive times in seconds on a rectangular grid with one row per temperature and one column per increasing tensile stress. Each row decreases strictly. Use `life(T, stress_Pa)`. Both axes default to exact points. Optional `stress_interpolation="log-log"` precedes optional `interpolation="linear"` of time in temperature. |
| `creep_fatigue` | Links one fatigue law and one rupture calibration for the same condition and revision. Requires an explicit interaction point, hold range, source and assumptions. |

[Plastic return mapping context](https://mooseframework.inl.gov/moose/source/materials/CombinedNonlinearHardeningPlasticity.html) · [Stress-life and strain-life](https://doc.comsol.com/6.3/doc/com.comsol.help.fatigue/fatigue_ug_sme.4.21.html) · [Morrow correction](https://help.altair.com/2024/hwdesktop/hlife/topics/solvers/os/analysis_fatigue_strain_life_approach_r.htm) · [Norton law](https://doc.comsol.com/6.3/doc/com.comsol.help.sme/StructuralMechanicsModuleUsersGuide.pdf#page=698) · [Executable checks](../tests/unit/test_condition_mechanics.py).

### Cycle and time fractions

For a calibrated `interaction = mechanics.creep_fatigue(m, fatigue=f, rupture=r, interaction_point=(p, q), hold_range_s=(low, high), source=source, assumptions=assumptions)`, call `interaction.evaluate(T, cycles=n, amplitude=a, hold_stress_Pa=s, hold_s_per_cycle=t)`. Pass scalars or aligned one-dimensional blocks at one temperature. With Basquin, the amplitude in Pa must be the tensile hold stress. With strain-life, supply total strain amplitude, the calibrated mean stress if applicable, and a separately justified constant tensile hold stress. Every block must stay within both calibrations.

The result retains each block and reports Df = Σ n/Nf and Dc = Σ n·t/tr. The envelope connects (0, 1), (p, q) and (1, 0) in fatigue and creep coordinates. `envelope_ratio` is the radial demand divided by the radius to that envelope. A ratio of one lands on the **user's** curve. The calculation includes no failure criterion or safety factors. See the [Argonne time-fraction formulation](https://www.osti.gov/servlets/purl/3002173#page=8) and [hold-time limitations](https://www.osti.gov/servlets/purl/1533897#page=5). No alloy-specific envelope is supplied.

These are uniaxial, fixed-temperature calculations. No multiaxial tangent, evolving microstructure, stress relaxation, load-order effect, compression damage or thermal fatigue life is inferred. Time fractions under constant stress cannot model a relaxing strain hold without separate validation.

## Derived values and scatter

```python
stats = osl.get("obs:aa-adams-ram-zx").statistics("E", 20, units="GPa")
print(stats["n"], stats["mean"], stats["sample_sd"])
```

Use `.derive("diffusivity", T)` to compute k/(ρ cp) when all three inputs are present. Use `.derive("G", T, isotropic=True)` or `"K"` for [isotropic elasticity](https://docs.itascacg.com/itasca910/common/models/elastic/doc/modelelastic.html) from static E and ν. Dynamic results remain separate. Derived readings keep all inputs. No analysis silently assumes isotropy for these conversions.

For nominal specimen results pass `T=None` explicitly. With `osl.get("study:ellis12-84-tube").statistics("sigma_y_02", T=None, units="MPa")`, `value` is the rounded result from Table 10. `mean`, `minimum`, `maximum` and `sample_sd` use the three individual tests.

`statistics` distinguishes identified replicate scatter from a published ± term. `confidence=0.95, assume_iid_normal=True` requests a two-sided [Student t interval for a mean](https://itl.nist.gov/div898/handbook/eda/section3/eda352.htm). It requires distinct specimen IDs at the requested point. Check independence and the sampling assumptions yourself. A single lot does not establish between-lot variability or an allowable. No uncertainty distribution is inferred from a plot, an unspecified ± term or a minimum guarantee.

For a worked comparison across twelve sequential GRCop-42 builds, see [the plot and CSV](../examples/plots.md#grcop-build-variation). The standard deviation uses one summary per build. Replenishing the powder between builds makes an independent-lot interpretation questionable.

## Material interfaces

`osl.interface(first, second, tables, ...)` binds two ordered condition revisions to one process and interface state. Provide contact conductance per area in W/(m²·K) or area-specific resistance in m²·K/W. Record pressure in Pa, the ordered roughness pair in metres, the roughness measure and joint history where applicable. Preserve atmosphere, filler, surface preparation and joining cycle. Test a new pressure, finish or process as a separate interface. `.contact(T)` reads the primary contact property in its own units. `.derive("contact_resistance", T)` takes the reciprocal of conductance. Passing a different recorded state to `contact` fails.

Use exact SI pressure for a bundled pair. A different measured load requires another condition. A matching pressure cannot establish an unreported roughness.

```python
cu = osl.get("Cu / Cu", pressure_Pa=40000)
print(cu.contact(157))  # 2618 W/(m²·K)
print(cu.derive("contact_resistance", 157).value)
steel = osl.get("SS316L / CuCrZr", pressure_Pa=5010000)
print(steel.contact(376.02))  # 5185 W/(m²·K)
```

The CLI supports the same filter with `--pressure-pa 40000`. The [contact test notes](studies.md#pressed-contacts) explain the pressure and temperature coordinates.

For a bonded coupon, supply `joint_k` in W/(m·K), or `joint_uts`, `joint_shear`, `joint_compressive_yield` and `joint_E_compression` in Pa. These whole-coupon properties cannot be used as bulk values or converted to area-specific contact data. The bonded pair retains the same ordered condition and surface metadata. See the [CERN sample limitations](studies.md#hip-bonded-coupons).

```python
joint = osl.get("study:pianese21-bond-316l")
print(joint.estimate("joint_k", 298.15))
print(joint.nominal("joint_uts")["evidence"])
```

See [NASA on contact conductance](https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/) and the [interface tests](../tests/unit/test_condition_interface.py). No universal conductance is assigned to a named alloy pair. A bolted joint, braze, weld, bonded assembly and additively deposited transition require independent evidence.
