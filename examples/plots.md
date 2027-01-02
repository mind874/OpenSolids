# Property plots

[OpenSolids](../README.md) · [All examples](README.md) · [Find a metal](../materials/profiles/README.md) · [Source index](../materials/profile_sources.csv)

Select a figure for the data or the full lookup. [Open the full-size plots](../docs/assets/plots) to zoom in. Run these examples after `python -m pip install opensolids`. Each code block works on its own. The examples distinguish preliminary estimates from values at exact test conditions.

| Question | Figure |
| --- | --- |
| What changes in the cold? | [Printed CuCrZr](#printed-cucrzr) · [Sheet and plate](#cucrzr-in-the-cold) · [Printed 718](#printed-inconel-718) · [718 conductivity](#inconel-718-at-low-temperatures) · [Tensile tests](#cold-tensile-tests) |
| What can I use at a given temperature? | [Nine AM profiles](#am-profiles-at-500-k) · [Evidence coverage](#temperature-coverage) |
| What changes with temperature and exposure? | [316L in the cold](#316l-in-the-cold) · [Wrought aluminum](#wrought-aluminum-in-the-heat) · [Fusion](#a-gap-through-fusion) |
| Which cold fatigue tests ran to failure? | [Forged IN718](#in718-at-cryogenic-temperatures) |
| How does prior thermal exposure affect rolled plate? | [CuCrZr at 800 and 1000 K](#hot-cucrzr-tension) |
| How do printed copper alloys behave under load? | [GRCop yield](#grcop-yield-strength) · [Cyclic tests](#grcop-fatigue-tests) · [Build variation](#grcop-build-variation) |
| Can I trace a curve back to its sources? | [GRCop-42 across a gap](#grcop-42-conductivity) · [Inconel 718 from a single study](#inconel-718-thermal-properties) |
| How much do the individual inputs vary? | [GRCop after HIP](#grcop-diffusivity) · [316L flash readings](#316l-diffusivity) |
| How much would an unconstrained sample grow? | [GRCop-42 and GRCop-84](#free-expansion) |
| How do the reported tests compare? | [Inconel 625 routes](#inconel-625-by-process) · [AlSi10Mg orientations](#alsi10mg-yield-strength) · [Sand-cast sections](#sand-cast-alsi10mg) · [CuCrZr treatments](#cucrzr-heat-treatments) |

## AM profiles at 500 K

[![Thermal and elastic estimates for nine named additive conditions at 500 K. Dashes mark gaps.](../docs/assets/plots/am-500k.svg)](../docs/assets/tables/am-500k.csv)

Each row represents one condition. The ≈ symbol identifies estimates involving digitized charts. A blank in one row cannot be filled by a different process, specimen group or treatment.

```python
import opensolids as osl

names = ("ref:in718-lpbf-as-deposited", "obs:tm-lpbf-42-6")
for name in names:
    data = osl.get(name).at(500)
    k = data.get("k")
    print(name)
    if k is None:
        print("no estimate")
    else:
        print(k.value, k.units)
        print(k.source.material)
        print(k.source.locator)
```

[All 45 cells and sources (CSV)](../docs/assets/tables/am-500k.csv) · [Source terms](../NOTICE.md) · [Select one source](../docs/profiles.md#select-once)

## Printed CuCrZr

[![Laser powder bed fused CuCr1Zr after four treatments. Conductivity between 20 and 90 K and mean tensile strengths at 77 K.](../docs/assets/plots/cucrzr-lpbf-cold.svg)](../docs/assets/tables/cucrzr-lpbf-cold.csv)

At 77 K the direct-aged material has a reported conductivity of **258.3 W/(m·K)** and a mean yield strength of **412 MPa**. The study used separate thermal blocks and tensile bars. Compare the treatments within this study before applying those values to another build.

```python
import opensolids as osl

for condition in ("ab", "da", "sa", "saa"):
    alloy = osl.get("obs:lt-cucrzr-lpbf-" + condition)
    k = alloy.estimate("k", 77)
    strength = alloy.estimate("sigma_y", 77, units="MPa")
    print(alloy.name, k.value, strength.value, k.records()[0].locator)
```

Download the [inputs and reported tensile errors (CSV)](../docs/assets/tables/cucrzr-lpbf-cold.csv) or run `python examples/19_cryogenic_properties.py --printed`. The [source notes](../docs/low_temperature.md#printed-cucrzr) explain the temperature limits. See [Kim et al. (2024), pp. 26–28](https://doi.org/10.9714/psac.2024.26.2.024).

## CuCrZr in the cold

[![Three measured sheet traces resampled on a new grid. A separate plate study supplies 41 points below 56 K.](../docs/assets/plots/cucrzr-cryogenic.svg)](../docs/assets/tables/cucrzr-cryogenic.csv)

The horizontal axis is logarithmic. At 77 K the as-received, hardened and annealed sheet estimates differ by almost a factor of four. The purple markers come from a different composition and cold reduction. Each sheet curve has its own source ID.

```python
import opensolids as osl

for name in ("table:vonka-x", "table:vonka-h", "table:vonka-a", "obs:lt-cucrzr-cr20"):
    values = osl.get(name).sweep("k", [5, 20, 77], missing="none")
    print(name, [point.value if point else None for point in values])
```

[Sheet and plate inputs (CSV)](../docs/assets/tables/cucrzr-cryogenic.csv) · [Source selection and limits](../docs/low_temperature.md#cucrzr-conductivity) · [Export in Python](19_cryogenic_properties.py)

## Printed Inconel 718

[![Conductivity, specific heat and free strain for aged SLM Inconel 718. The highlighted values share a 77 K coordinate.](../docs/assets/plots/in718-lpbf-cold.svg)](../docs/assets/tables/in718-lpbf-cold.csv)

At 77 K the estimates are about 6.04 W/(m·K), 178 J/(kg·K) and −2,150 µm/m. The x direction is in the build plane. The specific heat comes from a separate cube. The plot ends each trace at its own support limit. The gap above 181 K in conductivity reflects the limit of the selected chart readings.

```python
import opensolids as osl

aged = osl.get("obs:in718-lpbf-aged-weiss")
for T in (4, 20, 77, 200):
    print(T, aged.at(T))
assert aged.estimate("eps_th", 77).reference_K == 290
```

OpenSolids digitization of [Weiss, Bagrets and Schulz (2024), Figs. 7b, 9a and 10a](https://doi.org/10.1088/1757-899X/1302/1/012005), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [conditions and reading limits](../docs/low_temperature.md#printed-inconel-718). [Download all 75 inputs (CSV)](../docs/assets/tables/in718-lpbf-cold.csv) or use `python examples/19_cryogenic_properties.py --slm`.

## Inconel 718 at low temperatures

[![Inconel 718 thermal conductivity with the relative difference between the age-hardened table and NIST equation.](../docs/assets/plots/in718-cryogenic.svg)](../docs/assets/tables/in718-cryogenic.csv)

The line samples the NIST equation every kelvin. The circles show the 39 published values for an age-hardened specimen. The lower panel uses the 38 overlapping table temperatures. The largest relative differences occur at the cold end. Use `--nickel` with the [export script](19_cryogenic_properties.py) to reproduce the CSV.

```python
import opensolids as osl

for T in (20, 77):
    nist = osl.get("ref:in718-nist").estimate("k", T)
    aged = osl.get("obs:lt-in718-age-hardened").estimate("k", T)
    print(T, nist.value, aged.value, aged.basis_K)
```

[Conductivity values (CSV)](../docs/assets/tables/in718-cryogenic.csv) · [How to interpret the difference](../docs/low_temperature.md#inconel-718-transport)

## Cold tensile tests

[![CuCrZr and Inconel 718 yield and ultimate strengths with separate rows for distinct conditions and temperatures.](../docs/assets/plots/tension-cryogenic.svg)](../docs/assets/tables/tension-cryogenic.csv)

Each pair belongs to one test group at the temperature shown. The CSV gives each input row with the group result alongside it. The transverse forging uses arithmetic means of the reported tests. The 20 K row shows [published means for an AMS 5663 forging](https://doi.org/10.14822/kjsass.54.632_259). The same paper repeats the 77 K stress pair from the 2004 study, so we count it once. The approximate sign marks values read from a chart. Use `--tension` with the [export script](19_cryogenic_properties.py).

```python
import opensolids as osl

for name, T in (
    ("obs:lt-in718-forged-transverse", 76),
    ("obs:lt-in718-hot-forged", 77),
    ("obs:lt-in718-lp-ded", 78.15),
):
    result = osl.get(name).estimate("sigma_y", T, units="MPa")
    print(result.source.condition, result.value, result.input_basis)
    for test in result.records():
        print(test.row_id, test.original, test.locator)
```

[Tensile inputs (CSV)](../docs/assets/tables/tension-cryogenic.csv) · [Test methods and limitations](../docs/low_temperature.md#tensile-and-elastic-properties)

## 316L in the cold

[![Yield, tensile strength and elongation at 4.2, 77 and 298 K for two printed conditions.](../docs/assets/plots/316l-cold-tension.svg)](../docs/assets/tables/316l-cold-tension.csv)

In [Bidulský et al., Table 3](https://www.mdpi.com/1996-1944/13/15/3328), the as-built and stress-relieved groups have similar reported yield at 298 K. Elongation differs at the same temperature. Check each property. Overlapping error bars alone do not establish equivalence.

```python
import opensolids as osl

for tag in ("ab", "sr"):
    m = osl.get("study:bidulsky20-316l-" + tag)
    print(m.id, m.statistics("elongation", 298, units="%"))
```

[18 original results and uncertainty terms](../docs/assets/tables/316l-cold-tension.csv) · [Surface, treatment and orientation](../docs/studies.md#stainless-steel-316l)

## Wrought aluminum in the heat

[![Mean and range of ultimate tensile strength for 5083-H116 and 6061-T651 at eleven test temperatures.](../docs/assets/plots/wrought-aluminum-hot.svg)](../docs/assets/tables/wrought-aluminum-hot.csv)

These [Virginia Tech tests](../docs/studies.md#elevated-temperature-aluminum) describe short exposures. The starting temper alone cannot predict a cooled part’s residual strength. Small ranges can fall inside a symbol. Read the four test values for each point from the [data and row IDs](../docs/assets/tables/wrought-aluminum-hot.csv).

```python
import opensolids as osl

plate = osl.get("obs:allen12-6061-t651")
test = plate.estimate("sigma_uts", 573.15, units="MPa")
print(test.value, [r.value for r in test.records()])
```

## A gap through fusion

[![Enthalpy from pulse heating with two independent equation ranges and an empty interval from the solidus to the liquidus.](../docs/assets/plots/srm1155a-fusion.svg)](../docs/assets/tables/srm1155a-fusion.csv)

The [published enthalpy fits](../docs/studies.md#srm-1155a-and-the-melting-interval) stop at 1675 K and resume at 1708 K. There is a latent heat for the interval as a whole. It does not specify the melt fraction or heat capacity at 1690 K. [Fit limits and uncertainties](../docs/assets/tables/srm1155a-fusion.csv) use the plotted temperature window.

```python
import opensolids as osl

wire = osl.get("study:pichler20-srm1155a-pulse")
report = wire.check_coverage((1350, 2100), ["enthalpy"])
print(report["properties"]["enthalpy"]["internal_gaps_K"])
print(wire.nominal("latent_heat", units="kJ/kg")["value"])
```

## GRCop yield strength

[![Five approximate 0.2% offset yield readings per GRCop grade, at 20 to 800 °C.](../docs/assets/plots/grcop-yield.svg)](../docs/assets/tables/grcop-yield.csv)

The dots are approximate vertices from [Gradl et al., Fig. 9](https://ntrs.nasa.gov/citations/20190033311). Horizontal offsets separate the grades at the same nominal temperatures. The plotted SLM groups do not specify HIP status. No yield curve is interpolated.

```python
import opensolids as osl

for grade in ("42", "84"):
    sample = osl.get(f"study:gradl-iac19-{grade}-tensile")
    print(sample.estimate("sigma_y", 673.15, units="MPa"))
```

[Yield readings and locators](../docs/assets/tables/grcop-yield.csv) · [Study notes](../docs/studies.md#grcop-42-and-grcop-84)

## GRCop build variation

[![Yield, ultimate strength and elongation in each of twelve M2 powder reuse builds.](../docs/assets/plots/grcop-builds.svg)](../docs/assets/tables/grcop-builds.csv)

NASA tested four machined GRCop-42 coupons per build at room temperature. Across twelve published summaries, yield spans **201.33–208.91 MPa**. The sample standard deviation of **2.03 MPa** describes these twelve numbers. The individual test values and within-build scatter are unavailable. Elongation spread is in percentage points.

```python
import opensolids as osl

build = osl.get("study:barnes22-42-tension-11")
print(build.nominal("sigma_y", units="MPa")["value"])
print(build.statistics("sigma_y", None)["n"])  # 4 specimens
```

Recycled powder was replenished with virgin powder. Build number identifies a sequence, and the powder generations overlap. No independent-lot assumption, yield offset or treatment is inferred. The separate historical baseline is excluded. See [Barnes et al., pp. 3 and 8](https://ntrs.nasa.gov/citations/20220008611).

[Descriptive statistics in Python](23_build_variation.py) · [36 published values and hashes](../docs/assets/tables/grcop-builds.csv)

## GRCop fatigue tests

[![Eighteen group means from low-cycle fatigue tests of vertical LPBF GRCop-42 after HIP. Each group uses three specimens.](../docs/assets/plots/grcop-lcf.svg)](../docs/assets/tables/grcop-lcf.csv)

[Demeneghi et al., slide 17](https://ntrs.nasa.gov/citations/20240002513) report isothermal failure counts. At −195 °C the group labelled 0.7% averaged 7,442 cycles. The reported ±3,471 has no identified statistical definition. The chart uses the three strain labels as printed. The slides conflict on amplitude versus range.

```python
import opensolids as osl

group = osl.get("study:demeneghi24-42-lcf-0p7")
print(group.statistics("fatigue_cycles", 78.15))
```

[Counts and reported spread](../docs/assets/tables/grcop-lcf.csv) · [Methods and limits](../docs/studies.md#manufacturing-and-cyclic-comparisons)

## IN718 at cryogenic temperatures

[![Fatigue amplitude against cycles for forged Inconel 718 at 4, 77, 293 K and a separate 20 K study.](../docs/assets/plots/in718-cold-fatigue.svg)](../docs/assets/tables/in718-cold-fatigue.csv)

```python
import opensolids as osl

for name in ("obs:ono04-hcf-718", "obs:ono06-hcf-718"):
    for test in osl.get(name).fatigue_tests():
        print(
            test.temperature_K,
            test.stress_amplitude_Pa,
            test.cycles,
            test.approximate,
            test.right_censored,
        )
```

The arrow marks an unbroken sample at the end of its test. Each open point has an extraction allowance in the [download](../docs/assets/tables/in718-cold-fatigue.csv). The 20 K study specifies two possible frequencies. See the [sources and limitations](../docs/studies.md#cryogenic-fatigue-of-in718).

## Hot CuCrZr tension

[![True tensile stress against mechanical strain on cold-worked CuCrZr after three exposure times at 800 K and 1000 K](../docs/assets/plots/cucrzr-tension.svg)](../docs/assets/tables/cucrzr-tension.csv)

The markers show the [experimental series](../docs/studies.md#dlr-copper-tests-and-model). The two temperatures have different vertical scales. Select the figure for the plotted measurements, reading allowances and row IDs. Each curve has its own condition ID.

```python
import opensolids as osl

copper = osl.get("obs:dlr19-cucrzr-800k-20h")
(trace,) = copper.stress_strain(800)
print(trace.strain[0], trace.stress_Pa[0], trace.records()[0].locator)
```

## CuCrZr under constant load

[![Observed creep rates and separate power-law fits at 500 and 650 °C](../docs/assets/plots/cucrzr-creep.svg)](../docs/assets/tables/cucrzr-creep.csv)

At 500 °C the stress ranges do not overlap. At 650 °C both treatments have tests between 25 and 34 MPa. The lines evaluate [NASA’s four rate fits](../docs/mechanics.md#published-cucrzr-rate-fits). The [download](../docs/assets/tables/cucrzr-creep.csv) keeps fitted rates, measured rates and times to failure separate.

## GRCop diffusivity

[![Thermal diffusivity of three GRCop-42 and two GRCop-84 build groups after hot isostatic pressing. Five separate traces span the eight temperatures.](../docs/assets/plots/grcop-diffusivity.svg)](../docs/assets/tables/grcop-diffusivity.csv)

Each symbol is one build group read from [Chen et al., Fig. 3](https://doi.org/10.1016/j.mtcomm.2023.106665) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Each line follows the same block at all eight temperatures. The reading allowance is ±0.4 mm²/s.

```python
import opensolids as osl

for grade in ("obs:tm-lpbf-42-6", "obs:tm-lpbf-84-1"):
    alloy = osl.get(grade)
    d = alloy.estimate("diffusivity", 773.15, units="mm^2/s")
    print(grade, round(d.value, 1), d.units, d.input_basis)
    for r in d.records():
        print(r.history["block_label"], r.value, r.history["machine"])
```

[40 inputs from five blocks (CSV)](../docs/assets/tables/grcop-diffusivity.csv) · [Selection and calibration](../docs/thermomechanical_observations.md#copper-diffusivity) · [Export script](18_diffusivity_inputs.py)

## 316L diffusivity

[![Laser flash data for 316L printed with LENS. The means are 4.945, 4.956 and 5.087 square millimetres per second at 40.2, 60.2 and 80.2 degrees Celsius.](../docs/assets/plots/316l-diffusivity.svg)](../docs/assets/tables/316l-diffusivity.csv)

Each strip shows three entries in the order printed in [Adamczyk et al., Table 3](https://doi.org/10.1016/j.measurement.2022.111955) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The horizontal position gives diffusivity. The offsets separate nearby values. The study does not identify the disk for each entry. OpenSolids averages within each temperature and keeps sintered filament results separate.

```python
import opensolids as osl
from opensolids.units import UREG

steel = osl.get("obs:tm-lens-316l")
grid = UREG.Quantity([25, 40.2, 50.2, 60.2, 80.2, 100], "degC")
for t, point in zip(
    grid, steel.sweep("diffusivity", grid, units="mm^2/s", missing="none")
):
    print(t, "gap" if point is None else (round(point.value, 3), point.method))
```

[All nine readings (CSV)](../docs/assets/tables/316l-diffusivity.csv) · [Review the conflicting IN625 column](../docs/thermomechanical_observations.md#laser-deposition) · [Run example 18 with `--steel`](18_diffusivity_inputs.py)

## GRCop-42 conductivity

[![GRCop-42 thermal conductivity from 40 to 200 K and 298.15 to 973.15 K. No line crosses the gap.](../docs/assets/plots/grcop-42-gap.svg)](../docs/assets/tables/grcop-42-gap.csv)

The Cortis study ends at 200 K. The Bhandari build 1 series starts at 298.15 K. The empty region shows the lack of support between them. These specimens cannot supply a single continuous curve.

```python
import opensolids as osl

for name in ("ref:grcop-42-lpbf-ht-k", "ref:grcop-42-1-lpbf-bhandari"):
    metal = osl.get(name)
    T = [200, 250, 298.15, 400]
    for t, row in zip(T, metal.sweep("k", T, missing="none")):
        print(name, t, row.value if row else "gap")
```

To save a figure, install the plotting extra with `python -m pip install "opensolids[viz]"`. From the repository root run the [Matplotlib script](16_plot_sweep.py).

```sh
cd examples
python 16_plot_sweep.py grcop.png
```

[Points, limits and row IDs (CSV)](../docs/assets/tables/grcop-42-gap.csv) · [GRCop-42 profile](../materials/profiles/grcop-42.md#am). Redrawn from [Cortis et al.](https://doi.org/10.3390/met15060604) and [Bhandari et al., Table 2](https://doi.org/10.3390/jmmp7050160) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Free expansion

[![Free extension of two 100 mm GRCop samples from 20 °C. At 850 °C the calculated increases are 1.569 mm for GRCop-42 and 1.495 mm for GRCop-84.](../docs/assets/plots/grcop-expansion.svg)](../docs/assets/tables/grcop-expansion.csv)

Start with a 100 mm length at 20 °C. Multiply by the **mean** expansion coefficient over the interval and the temperature change. Each trace follows the specimen labelled 1 for its grade, using the reported mean for cycles 2 and 3.

```python
import opensolids as osl

grades = ("obs:sx-42-1", "obs:sx-84-1")
for name in grades:
    metal = osl.get(name)
    r = metal.estimate(
        "alpha_mean",
        1123.15,
        source="sx-chen",
    )
    assert r.reference_K == 293.15
    assert r.units == "1/K"
    t0 = r.reference_K
    dT = r.temperature_K - t0
    change_mm = 100 * (r.value * dT)
    print(name, round(change_mm, 3))
```

This gives **free extension**. The calculation assumes a uniform temperature and no restraint. It cannot predict stress under constraint. The [expansion records](../docs/expansion_observations.md) keep interval means separate from local slopes.

[Export from Python](17_free_expansion.py) · [All 32 endpoints (CSV)](../docs/assets/tables/grcop-expansion.csv). Calculated from [Chen et al., Appendix A](https://doi.org/10.1016/j.mtcomm.2023.106665) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Inconel 625 by process

[![Conductivity differences between printed and wrought Inconel 625 at eleven common temperatures. All three values coincide at 800 °C.](../docs/assets/plots/in625-routes.svg)](../docs/assets/tables/in625-routes.csv)

Each bar subtracts the wrought conductivity from the LPBF or powder directed energy deposition (DED) result at the same temperature. An open circle means zero difference at the reported precision. These differences describe the particular materials and treatments in the study. A process change alone may give a different result.

```python
import opensolids as osl

routes = ("wrought", "lpbf", "ded")
for route in routes:
    test = osl.evaluate(
        f"in625-{route}-bhandari",
        "k",
        1073.15,
        purpose="reference",
    )
    print(route, test.value)
# All three report 23.0 W/(m·K).
```

[Values and differences (CSV)](../docs/assets/tables/in625-routes.csv) · [IN625 AM](../materials/profiles/in625.md#am) · [Conventional IN625](../materials/profiles/in625.md#conventional). Differences calculated from [Bhandari et al., Table 2](https://doi.org/10.3390/jmmp7050160) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Sand-cast AlSi10Mg

[![As-cast and T6 results for ultimate strength and elongation on five plate sections.](../docs/assets/plots/alsi10mg-cast.svg)](../docs/assets/tables/alsi10mg-cast.csv)

[Neuser et al., Table 5](https://doi.org/10.1007/s11740-022-01106-1) tested specimens from a stepped casting. Each location has its own solidification history. In the 2 mm section, the reported elongation rises from 4.1% as cast to 8.2% after T6. In the 4 mm section the values are 2.5% and 2.3%. Neither the melt temperature nor the aging temperature is the tensile test temperature.

```python
import opensolids as osl

alu = osl.get(
    "AlSi10Mg", source="neuser22", temper="T6", parameters={"section_mm": "2.0"}
)
print(alu.nominal("elongation", units="%")["value"])
```

[Section measurements](../docs/assets/tables/alsi10mg-cast.csv) · [Heat treatments and test limits](../docs/studies.md#cast-sections-and-strip)

## AlSi10Mg yield strength

[![Mean yield strength and one standard deviation by angle from the build axis. All three means are below 40 MPa at 450 °C.](../docs/assets/plots/alsi10mg-yield.svg)](../docs/assets/tables/alsi10mg-yield.csv)

Angles are measured from the build axis Z. The LPBF specimens were stress relieved on the build plate at 350 °C for two hours. Each whisker spans one reported standard deviation either side of the mean. The study reports a **151.70 MPa** mean and **4.11 MPa** standard deviation for 45° at 125 °C.

```python
import opensolids as osl

test = osl.evaluate(
    "alsi10mg-lpbf-sr-45deg",
    "sigma_y",
    398.15,
    units="MPa",
    purpose="reference",
)
print(test.value, test.units)
print(test.uncertainty)
```

[Means, standard deviations and row IDs (CSV)](../docs/assets/tables/alsi10mg-yield.csv) · [AlSi10Mg AM](../materials/profiles/alsi10mg.md#am). Redrawn from [Lehmhus et al., Table A2](https://doi.org/10.3390/ma15207386) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## CuCrZr heat treatments

[![LPBF CuCrZr conductivity at 25 °C. Four treatments range from 122.01 to 326.53 W/(m·K).](../docs/assets/plots/cucrzr-treatments.svg)](../docs/lookups.md#check-an-exact-condition)

All four points come from the same study. Select the treatment ID before comparing them. The source leaves the meaning of ± unspecified. The [lookup example](../docs/lookups.md#check-an-exact-condition) shows how to inspect the reported uncertainty.

```python
import opensolids as osl

test = osl.evaluate(
    "cucrzr-lpbf-dat-zheng",
    "k",
    298.15,
    purpose="reference",
)
print(test.value, test.units)
print(test.row_ids)
```

[CuCrZr records](../materials/material_sources.md#cucrzr) · [Reference points (CSV)](../materials/reference_points.csv). Redrawn from [Zheng et al., Table 4](https://doi.org/10.3390/coatings16060705) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Inconel 718 thermal properties

[![As-deposited Inconel 718 thermal conductivity. The highlighted point is 13.965 W/(m·K) at 473.15 K.](../docs/assets/plots/718-conductivity.svg)](15_temperature_sweep.py)

This as-deposited profile includes conductivity, specific heat and density from one study. The dots show reported inputs. The lines use profile interpolation.

```python
import opensolids as osl

wall = osl.get("IN718 as-deposited")
T = [473.15, 673.15, 873.15]
print(wall.k(T))
print(wall.cp(T))
print(wall.rho(T))
```

[Export a temperature table](15_temperature_sweep.py) · [As-deposited 718](../materials/profiles/in718.md#ref-in718-lpbf-as-deposited). Redrawn from [Arrizubieta et al., Table A1](https://doi.org/10.3390/app15031372) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).

## Temperature coverage

[![Common support for conductivity, heat capacity and density across 80–900 K. Fifteen conditions have some support and none covers the full window.](../docs/assets/plots/transient-coverage.svg)](../materials/profiles/analyses.md)

The top five rows show individual studies or data sheets. The lower ten include model inputs. Dots indicate a single temperature. The notch at 294 K marks an equation change in the IN718 handbook. [Inspect the intervals and individual points](../materials/analysis_coverage.csv) before selecting a working range.

### Reference and observation inventory

[![120 priority combinations. 22 have reference support, 31 observations only, 5 held evidence only and 62 no match.](../docs/assets/plots/priority-evidence.svg)](../materials/priority_coverage.csv)

Counts are distinct temperatures for a property and route. Three LPBF 316L references at the same temperature contribute **one** setpoint. The two AM Inconel 625 conductivity series share **eleven** temperatures. Neither count implies a continuous curve.

```python
import opensolids as osl

cases = (
    ("316L", "LPBF"),
    ("IN625", "AM"),
)
for family, route in cases:
    report = osl.coverage(
        family,
        route=route,
        property_key="k",
    )
    k = report["properties"]["k"]
    grid = k["reference_grid"]
    print(family, grid["kind"])
    print(grid["temperatures_K"])
```

[Read the key](../docs/coverage.md#priority-materials) · [Full matrix (CSV)](../materials/priority_coverage.csv) · [Review decisions](../docs/decisions/research_review.md)

Every figure on this page comes from the [catalog generator](../tools/profile_catalog.py) and the [plot code](../tools/guide_plots.py). Run `python tools/profile_catalog.py --check` from a checkout to compare the saved figures with the installed data.
