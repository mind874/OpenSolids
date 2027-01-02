# Study notes and remaining gaps

[Field guide](../materials/profiles/README.md) · [Every condition and property](../materials/condition_coverage.csv) · [Data sources](../materials/profile_sources.csv) · [Review plan](decisions/condition_plan.md) · [Attribution](../NOTICE.md)

**Select a condition before looking at coverage.** A reported value at 20 K on a forging and another at 900 K on a printed coupon cannot establish an interval on either one. The [property index](../materials/profiles/properties.md) counts full, partial and unavailable support over 80–900 K. Full means continuous numerical coverage for that property under the recorded assumptions. A model can meet that test without validating a particular part.

The 0.9 condition catalog uses four namespaces. `ref:` preserves the numerical reference IDs. `obs:` holds specific test groups, including groups that can only be inspected. `table:` identifies individual published tables, fits and simulation inputs. `study:` records additional source reviews below. Check each condition's `compatibility` statement. Matching a grade, nominal treatment or publication alone is insufficient. Unknown treatment, unknown test temperature, as-built surface and as-built metallurgy have separate meanings.

## CuCrZr

- [Kim et al. and low-temperature controls](low_temperature.md#printed-cucrzr) support four LPBF treatments. The direct-aged conductivity series ends at 293 K. Other treatments, sheet and plate data are separate. [Zheng et al.](lookups.md#check-an-exact-condition) used a different cycle. [Biffi et al., Fig. 7b](https://d-nb.info/1330136861/34) give 28 approximate readings. Preserve the plotted H/V designations because the physical mapping is ambiguous.
- [Oschwald et al., DLR, Fig. 3](https://elib.dlr.de/53352/1/EUCASS_Osch_paper.pdf) provide 21 open markers for the first probe, approximately 5.4–290 K. The pure copper approximation in Fig. 1 does not supply alloy-specific calorimetry.
- [Thiede, DLR report 2019-23, pp. 47–54](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf#page=47) gives regressions on cold-worked KME plate. `study:thiede19-cucrzr-plate` keeps the 300–1000 K domain. Conductivity combines density, heat capacity and diffusivity. The low R² of 0.14 for heat capacity matters. Expansion is a mean from 293.15 K. The corresponding strain is derived. The fits combine directions and laboratory histories. Values in an extended numerical input table do not authorize extrapolation.
- [Pintsuk et al.](https://doi.org/10.1007/s10765-010-0857-y) tested aged forged bar. [Manuscript Figs. 3–5 and 8–9](https://pure.mpg.de/rest/items/item_2140974/component/file_2140973/content) distinguish ARCS low-temperature expansion from the higher-temperature interlaboratory work. `study:pintsuk10-arcs` retains technical mean expansion from 93.15 to 273.15 K with a 293.15 K length reference. `study:pintsuk10-ic` keeps hot transport and expansion. Readings and whiskers are approximate. The laboratory spread is specific to this campaign.

Outstanding needs include same-build cryogenic cp, static elasticity, HIP schedules and temperature-dependent strength. Printed and conventional data cannot close each other's gaps. [Zhang et al., pp. 149–150 and Fig. 1](https://scientific-publications.ukaea.uk/wp-content/uploads/Development-of-the-material-property-handbook-and-database-of-CuCrZr.pdf#page=2) summarize multiple solution-annealed and aged materials with and without intervening cold work. Some test methods are undocumented. Their group fits cannot establish a static modulus or a design minimum for a specific build.

[Billings, Bristol (2024), Tables 3.1, 3.2 and 3.4](https://research-information.bris.ac.uk/ws/portalfiles/portal/437587943/PGR_submission_Billings_Amelia_1520569_Final.pdf#page=98) gives a nominal tensile modulus and yield stress with sample standard deviations for two smooth specimens per treatment. `study:billings24-cucrzr-sa`, `-saa1` and `-saa2` keep three schedules for 16 mm extruded rod. The last repeats the solution anneal and quench between the one-hour and two-hour aging steps ([Fig. 3.4](https://research-information.bris.ac.uk/ws/portalfiles/portal/437587943/PGR_submission_Billings_Amelia_1520569_Final.pdf#page=85) and Appendix A). HV0.5 is a separate pretest hardness. The reported peak stresses appear consistent with the true-stress plot, so an engineering UTS is withheld. Neither a 0.2% offset nor a numerical room temperature is established.

[Tähtinen et al., VTT VALB282, Table 1](https://www.osti.gov/etdeweb/servlets/purl/348540#page=8) report an unirradiated control plate (`study:tahtinen98-cucrzr-f`). The TL specimens were hot rolled, solution treated at 960 °C for 1 h, water quenched and aged at 460 °C for 2 h. The three points at 22, 200 and 350 °C retain total and uniform elongation separately. The adjacent radiation and HIP-joint experiments are excluded.

### LPBF copper direction and porosity

[Pepato et al., IPAC 2023, Table 1 and pp. 2230–2231](https://proceedings.jacow.org/ipac2023/pdf/TUPM018.pdf) tested horizontal and vertical LPBF cylinders and tensile bars. The [CuCrZr specimens](../materials/profiles/cucrzr.md#study-pepato23-cucrzr-ir-h) had a nominal solution treatment at about 980 °C for 30 minutes, water cooling and aging at 430 °C for three hours. **Actual vertical aging may have differed.** The corresponding conductivity values are 300 and 323 W/(m·K) with unspecified test temperature. The authors’ printed thermal standard number is unclear.

```python
import opensolids as osl

for axis in ("horizontal", "vertical"):
    m = osl.get("CuCrZr", source="pepato23", orientation=axis)
    print(axis, m.nominal("k")["value"])
```

The [pure copper groups](../materials/profiles/cu-ungraded.md) used infrared and green lasers. Their grade is unspecified. Optical porosity belongs to separate coupons with no direction. The alternative Archimedes estimate uses bulk pure copper as its reference even for CuCrZr. The two methods remain separate. No static tensile modulus is inferred from an unspecified determination method.

[Aconity3D, CuCr1Zr/K150 data sheet, pp. 1–2](https://aconity3d.com/documents/materials/Data%20Sheet_CuCr1Zr_0320.pdf) separates as-built and heat-treated supplier values at 400 W and 30 µm layers, including 0.2% proof strength and HV0.1. No heat-treatment cycle, temperature or direction is supplied. Page 1 powder properties and undivided roughness ranges do not describe a specific print.

### DLR copper tests and model

[Thiede, Fig. 4.7, printed p. 58](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf#page=77) shows true stress against mechanical strain on cold-worked Elbrodur N plate. `obs:dlr19-cucrzr-800k-20h` identifies a series exposed for 20 h at 800 K. Change `800k` to `1000k` or choose `0h`, `10h` or `20h` separately. The [companion methods paper, §3.2](https://www.jstage.jst.go.jp/article/tastj/16/5/16_345/_pdf#page=5) describes the optical measurements and true conversion. All numerical markers come from the thesis.

- `tools/dlr_tension.py` retains 413 experimental symbols. Centers at or below 0.00025 strain are too close to or behind the reference zero. No point was added at zero. The [source check](../tools/verify_studies.py) recovers coordinates independently using the printed tick labels and the shapes of the experimental markers. Allow about 0.00025 in strain and 5 MPa at 800 K or 2 MPa at 1000 K for reading resolution. Reporting precision lets the check distinguish overlapping markers.
- The legend separates experiments from finite element predictions. No simulated lines or inferred hardening, yield or fatigue endpoints are included. The drawn order is not a loading history. The numerical [stress–strain interface](mechanics.md#stress-and-strain) keeps the original order and links to the observation IDs.
- `study:thiede19-cucrzr-tmf` separately reproduces the rounded **simulation inputs** in [Tables 4.1–4.2](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf#page=73) between 300 and 1000 K. The thermal and structural inputs refer to one plate campaign. The thermal table retains its 600 and 800 K knots. The structural model omits them per §4.2.3. The modulus is a cyclic calibration, ν = 0.3 is assumed and `sigma_y_model` is an internal parameter. These values cannot establish experimental static elasticity or 0.2% offset yield. No 160 or 1300 K extrapolation is used.

### Heating history and local measurements

- [Zeng et al., Figs. 1 and 3](https://par.nsf.gov/servlets/purl/10319325) and the [NASA manuscript](https://ntrs.nasa.gov/citations/20210010991) report Cu–1.5Cr–0.5Zr wt% under the name C-18150. Find these separate records with `osl.conditions("C-18150 Zeng")`. The first ramp begins on an as-fabricated or deliberately aged sample. A repeat follows exposure to 1000 °C. The 160 selected marks are **path-specific points**. Two independent image calibrations check their axes and colors. Occluded symbols are omitted. The plots give comparative heat capacity, directly tested diffusivity and their product with the orientation-specific density as conductivity. Only first-run groups list the three unlocated densities. Fig. 3's control does not fill gaps in Fig. 1.
- [Singh et al., Table 2, pp. 8–9](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7711231/ris_r_1436.pdf#page=9) list unirradiated controls at 50 and 300 °C. The three processing groups keep each test number and report arithmetic means. Tests 1382 and 1384 list 60 °C outside the methods schedule. They are omitted, as are fracture results that fail the reported validity requirements.
- [Zhang et al., Tables 1 and 2](https://doi.org/10.1088/1741-4326/ae9535) give 39 local HV0.2 results and four top-region miniature tensile groups on HIP-bonded CuCrZr tubes. Fig. 1a supplies the second HIP duration. Use `source="zhang26"` and filter using `parameters={"cycles": "1000", "axial": "Top", "radial": "Outer"}`. Heat flux applies to the armor. Inlet water temperature does not locate the tests.

### HIP-bonded coupons

[Pianese et al.](https://doi.org/10.1103/PhysRevAccelBeams.24.043001) distinguish the forged precipitation-hardened CuCr1Zr reference (Figs. 11 and 16) from the rear of the HIP assembly after each recovery step (Table III). The grade reference has no confirmed HIP history for each bar. Its conductivity uses linear estimates between seven chart points. The steel-only curve is excluded because the stated range in the text disagrees with Fig. 11.

The two `study:pianese21-bond-*` profiles have their own keys. `joint_k` is the effective conductivity of a coupon containing the bond. Geometry and separate material drops are insufficient to infer area-specific contact resistance. `nominal("joint_uts")` gives a non-proportional coupon result. The dissimilar specimen fractured in copper. Table V of the published paper gives 359 and 347 MPa with sample standard deviations of 2 MPa. The text and earlier manuscript give 360 and 348 MPa. OpenSolids preserves the final table and flags that discrepancy. These are not bond failure stresses.

[Onuike and Bandyopadhyay, Tables 1–2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6675028/) tested LENS deposits of GRCop-84 over IN718. `study:onuike19-lens-as` and `-cycled` keep whole-joint shear, compressive yield and apparent compressive modulus separately. Ten holds at 500 °C for 10 h each are preconditioning. The tests are at unspecified room temperature with three specimens per group. The joint shear zone can include base materials. The compression slopes do not supply static tensile E. Individual LENS controls have their own treatment-unknown identities. The three standardization rods are marked `calibration` and remain outside the temperature-indexed data.

### Welded and brazed coupons

- [Ellis, NASA/TM-2005-213566, Tables I–II](https://ntrs.nasa.gov/citations/20050123582) reports friction stir welded GRCop-84. The round and full-thickness groups have separate ambient means. `study:ellis05-84-spun` represents the weld region after additional metal spinning. Its single hot tensile point at 538 °C and its nominal room-temperature values cannot define a curve. `study:ellis05-84-plate` is the rolled baseline. Use `joint_yield_02`, `joint_uts`, `joint_elongation` and `joint_reduction_of_area` for joint measurements.
- [Wang et al., Fig. 11 and conclusion 4](https://doi.org/10.3390/met13081349) measured two T2 copper / SS316L brazed coupons. `study:wang23-t2-316l` preserves the nominal mean shear strength, individual reported results, plated surface and braze cycle. The copper-side failure limits interpretation. The 12 K helium mentioned in the introduction is unrelated to the shear test temperature.
- [Scherman et al., Tables 2, 3, 5 and A2](https://doi.org/10.3390/ma15196906) distinguish a vacuum-brazed steel / IN600 pair and two HIP-bonded steel / IN718 pairs. Filter with `source="scherman22"`. The sample standard deviations, shear rates and ramps belong to the reported groups. Test temperatures are unspecified. No numerical loads from the finite element model enter the property database.

### Pressed contacts

- [Liang et al., Table 1 and Fig. 4](https://doi.org/10.1088/1757-899X/474/1/012030) give 15 measurements for SS316L against CuCrZr under vacuum. Use the actual pressures of 1.01–9.99 MPa and the tabulated interface temperatures of 102.87, 201.98 and 300.9 °C. Each pressure has one supported temperature. The 13 legible total-error estimates were read separately from Fig. 4 at the corresponding nominal loads. No confidence level is inferred. The blue markers near 5 and 7.5 MPa overlap.
- [Traver et al., Tables 1 and 2](https://proceedings.jacow.org/medsi2023/papers/weppp034.pdf#page=3) report five copper–copper measurements at ALBA. The 0.2 bar case has a single point at 157 K. The 0.4 bar case has four points at 110, 147, 157 and 170 K. The test interface had no grease. Neither the copper grade nor the surface roughness was given.

The material pair name and `pressure_Pa` filter select the test conditions. Ordered pair names are significant. `CuCrZr / SS316L` is the bonded CERN coupon, while `SS316L / CuCrZr` is the pressed interface. No temperature or pressure interpolation is supplied. See the [contact examples](mechanics.md#material-interfaces).

### Surface tests

[Song et al. (2026), Fig. 8 and Table 1](https://doi.org/10.1088/1748-0221/21/07/T07004) used a 3–5 µm camera and a ZnSe window on manually polished CuCrZr, Ra ≈ 0.7 µm. `emissivity_ir` is an effective setting for that optical system. The assumed transmission of 0.68 was measured only up to 310 °C. It cannot supply total hemispherical emissivity for a radiation balance.

- `obs:song26-cucrzr-beam1`, `-beam2` and `-plate` separate initial beam heating, reheating after cooling and hot-plate heating. Access the 32, 16 and 8 marks with `m.observations("emissivity_ir")`. Horizontal uncertainty is in `row.history["temperature_half_bar_K"]` where visible. The source provides approximate ranges. The coordinates follow the plotted centres, rounded to 1 °C. No interpolation or assignment to a particular specimen.
- Both initial-heating marks at 285 °C and both reheating marks at 156 °C remain separate. As the chart cannot resolve unique readings at those coordinates, the numerical lookup omits both pairs. The remaining 52 single marks are available with `estimate`. The authors’ aggregate calibration covers multiple histories and stays outside the condition lookup.
- [Kringe et al. (2023), Table 1, Figs. 10–11 and §4](https://www.eucass.eu/component/docindexer/?id=7158&task=download) measured coated, actively cooled panel endpoints. Fetch `obs:kringe23-cucrzr` and `obs:kringe23-cu-hcp` with `fatigue_tests()`. Their surface target of 800 K is in the loading details. Neither specimen had a uniform test temperature. Cu-HCP has its own identity. The results cannot establish a fatigue law or a ranking for other geometries.

## Inconel 718

[Special Metals SMC-045, pp. 1–2](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-718.pdf) distinguishes three products and several cycles. Table 3 gives no elastic test method for the AMS 5596B sheet. The 70 °F moduli and Poisson ratio do not close the isotropic relation. Keep `E_unspecified`, `G_unspecified` and `nu_unspecified` as reported points. Table 4 uses dynamic bending and torsion of hot-rolled flat. In Table 5, conductivity is calculated from resistivity for two different 1800 °F anneal histories. The Btu conversion uses 1055.056 J. Expansion uses a 70 °F length reference after a 1750 °F anneal. The mixed −320 °F result stays unassigned.

[Tables 19–21, 27 and 28](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-718.pdf#page=10) include short-transverse forgings down to −423 °F (about 20.37 K), hot-rolled rounds, transverse reduced sheet, and separate heats, reduction ratios and test directions. Table 27 marks material loaded at 40 ksi for 1000 h at 650 °F with superscript b. Only those cells have that exposure. Table 20 and Table 28 do not identify the proof offset. Use `UREG.Quantity(-423, "degF")` for the printed point. No interpolation or rounding to 20 K.

The [Weiss cryogenic series](low_temperature.md#printed-inconel-718) separates x and z results and uses a 290 K length reference. Aged NBS specimens, NIST fits, [NASA handbook correlations](decisions/handbook.md), transverse forgings, DED and as-deposited LPBF have separate domains. [Li et al., Tables 3–4](https://www.mdpi.com/1996-1944/17/15/3735) supply tensile summaries for three LPBF treatments at 25 and 650 °C. Preserve the first aging dwell ambiguity. No strength interpolation, temperature ramp or time-at-temperature degradation law follows from these endpoints. [Creep endpoints](creep_observations.md) and [rotating bending](bending_observations.md) retain the loading and runout conventions. A matched cryogenic-to-hot AM profile remains a gap.

[Kasperovich et al., §2 and supplementary Table S1](https://elib.dlr.de/212193/1/Kas25_M%26D_Tailoring%20the%20strength%20of%20IN718%2BSupplementaryMaterials.pdf#page=28) give three tensile tests per LPBF orientation and treatment. Use `conditions("IN718", source="kasperovich25")`. The 18 identities separate as-built, double aging, solution and homogenization, HIP and both subsequent aging sequences. Table S1 defines 0°, 45° and 90° relative to the platform. The main text supports that convention. The Table 3 ratio caption reverses the first and last angle labels. Table S1 does not specify the yield offset. Its room-temperature results stay nominal. The custom specimen shape matters for elongation.

[Gabirondo-López et al., Fig. 9 and Tables 2–3](https://doi.org/10.1007/s10765-025-03577-7) report total hemispherical `emissivity`. `study:gabirondo25-718-lmd1` and `-lmd2` are distinct deposited surfaces. `-ar` and `-mac` are as-received and machined cast surfaces. The authors integrated directional spectra and corrected for missing wavelengths. Oxidation can change the measurements even in this vacuum test. Only the plotted 100 °C steps are supported, starting at 100 °C on deposited samples and 200 °C on cast samples. The arms of the uncertainty bars are estimates. The machined 400 °C bar is unresolved. Do not treat the reported scan speed as a process prescription.

### High-temperature rupture and thermal cycling of IN718

The [NASA CR-198426 test guide](mechanics.md#in718-rupture-and-thermal-fatigue) covers 28 rupture endpoints and four in-phase test lives on separate stock with different anneals. The published regressions apply to a single heating and strain cycle. The earlier report repeats the rupture data. No rate or isothermal fatigue law follows from these tables.

### Cryogenic fatigue of IN718

[![High-cycle fatigue of two IN718 forgings with censored and approximate points identified.](assets/plots/in718-cold-fatigue.svg)](assets/tables/in718-cold-fatigue.csv)

Both studies used axial sinusoidal loading with stress ratio R = 0.01. They report amplitude. The test API derives mean stress as amplitude × (1 + R)/(1 − R). It preserves the count unit, censoring and reading allowances.

- [Ono et al. (2004), §2 and Figs. 3–7](https://www.jstage.jst.go.jp/article/matertrans/45/2/45_2_342/_pdf#page=2) give 17 markers for a hot forging with two aging holds. `obs:ono04-hcf-718` has 4 K at 4 Hz, 77 and 293 K at 10 Hz. The hourglass minimum diameter was 4.5 or 6 mm. Individual diameters are unknown. Two captioned specimens use the exact counts and amplitudes once each. The rightmost 293 K specimen was unbroken. The remaining marker coordinates include ±0.02 decades in life and ±10 MPa for reading the graph. Each can be checked against the normalized plot in Fig. 7 using the published tensile strength at that temperature.
- [Ono et al. (2006), §§2–4.2 and Fig. 4](https://www.jstage.jst.go.jp/article/kjsass/54/632/54_259/_pdf#page=3) give eight inverted triangles at 20 K. `obs:ono06-hcf-718` identifies a separate AMS 5663 forging record. The scan allows about ±0.035 decades and ±10 MPa. The source specifies 4 or 5 Hz without a per-test assignment. Temperatures also plotted in 2004 are excluded. In particular, the two reports disagree on the ambient test frequency.

These allowances describe reading the symbols, with no claim about experimental precision. No connecting lines, statistical life distribution or endurance limit are supplied. See [the example](../examples/plots.md#in718-at-cryogenic-temperatures) and [test API](mechanics.md#fatigue-rupture-and-secondary-rates). The [NIMS space materials directory](https://sds.nims.go.jp/) lists additional data for castings, forgings and plate. Access is subject to registration and usage terms. No MatNavi data were imported.

### Wire-arc IN718

[R.-H. Song et al., Fig. 1 and Tables 1–2](https://www.mdpi.com/2075-4701/15/9/949) report tensile tests at 500 °C and three strain rates. `study:song25-waam-718-wall-td-1e-3` selects the 41-layer wall loaded along stripe travel at 0.001 s⁻¹. `wall-gd` uses the growth axis of the same build. `plate-id` uses the in-depth direction of the separate 7-layer plate. Keep this geometry change in mind when comparing directions. The wrought solution-treated column has no assigned WAAM axis. The authors describe three WAAM repetitions and an error range. A printed ±0 is subject to rounding. The shifted traces in Fig. 3 are excluded.

[J. Song et al., Figs. 5–6 and methods](https://www.nature.com/articles/s41598-023-46674-z) used a different wall, machine and test geometry. `study:song23-arc-718-da-700` is horizontal direct-aged material. `ha-700` adds homogenization at 1150 °C for 24 h and a water quench before the 16 h age. `haw-700` is the authors’ wrought comparison. Each hot tensile result is a **single test temperature** matching its own aging schedule. Unlocated room-temperature results remain under `nominal`. Fig. 5 and 6 whiskers have no assigned statistical distribution. The text gives 1029 MPa on p. 5 and 1026 MPa on p. 9 for the same direct-aged room-temperature yield. The numerical catalog excludes that yield. The energy-density unit in the methods is also unresolved.

## GRCop-42 and GRCop-84

[Gradl et al., IAC 2019, pp. 7–8](https://ntrs.nasa.gov/citations/20190033311) plot SLM tensile properties in Figs. 8–11. **Figure 9 is 0.2% offset yield strength.** The five approximate vertices per alloy are at 20, 200, 400, 600 and 800 °C. The readings below are rounded estimates. The ±3 °C and ±2 MPa allowances describe reading the figure. Specimen variation and the underlying test coordinates are unavailable.

```python
import opensolids as osl

for grade in ("42", "84"):
    m = osl.get(f"study:gradl-iac19-{grade}-tensile")
    ts = [293.15, 473.15, 673.15, 873.15, 1073.15]
    for reading in m.sweep("sigma_y", ts, units="MPa"):
        print(m.id, reading.temperature_K, reading.value, reading.source.locator)
    assert m.sweep("sigma_y", [500], missing="none") == (None,)
```

[![Approximate 0.2% offset strength, with five separate points for each alloy.](assets/plots/grcop-yield.svg)](assets/tables/grcop-yield.csv)

The Figure 12 conductivity curves have separate thermal IDs. The final GRCop-84 drop needs independent raw confirmation. These plots do not identify a machine or HIP cycle. [Gradl et al., AIAA 2019, Table 3](https://ntrs.nasa.gov/citations/20190030433) separate Concept M2 and EOS M400 builds after HIP and conventional extrusions. The printed test temperature is 70 °F. The extrusion comparison has no numerical test temperature. Do not double count possible overlap. The [Chen expansion and diffusivity series](thermomechanical_observations.md) separate blocks and prior cycles. A build label alone cannot link the two tests. Cryogenic elasticity, thermal fatigue and cyclic laws remain priorities.

[Velo3D, DS-GRCop42.EN.2024-03-25](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) gives post-HIP conductivity for Praxair N30, Carpenter and KBM. Each powder has three setpoints. Use `study:velo3d-42-n30-thermal` for N30. The last point is 537.8 °C for N30 and Carpenter, 540 °C for KBM. Four separate vertical tensile groups include P55. The two Praxair rows give means minus three standard deviations as additional supplier statements. The sheets establish neither an allowable nor a shared lot across properties. Density is a separate grade-level nominal.

[Chen et al., p. 6, Eq. 6 and Table 3](https://doi.org/10.1016/j.mtcomm.2023.106665) provide mixture-rule specific heat for each formulation. `table:chen-42` and `table:chen-84` are calculations without a build or treatment assignment.

### Conventional GRCop-84

[Ellis, Loewenthal and Yun, NASA/TM-2012-217108](https://ntrs.nasa.gov/citations/20120008551) give separate regressions in Eqs. 2–9 for the small extrusions and HIP compacts. Both have a second condition after the Table 1 simulated braze. The exposure does not constitute a joint test. Five independent powder lots were used. Extrusion yield, elongation and reduction of area cover 20.15–1073 K. The HIP curves begin at 300 K. No large-extrusion, foil or plate values enter those fits.

- Use `study:ellis12-84-extruded` or `study:ellis12-84-hip`. Append `-935` for the thermal cycle. For instance, `m.estimate("sigma_y_02", 80, units="MPa").lower_95` returns the first bar's lower one-sided regression limit. Negative lower bounds remain visible as statistical artifacts. These limits do not qualify the material for design.
- The independent strength fits cross. UTS is unavailable inside (785, 937) K for the original extrusion and (770, 967) K after the thermal cycle. For HIP plus exposure, printed Eq. 7b becomes negative and conflicts with Fig. 19. The entire UTS equation is withheld. Figs. 14–15 contain duplicated or missing panels. Use the property names in the equations and the ordinate units. The HIP ductility models retain the printed coefficient precision, which can differ from the figure by about a percentage point.
- [Ellis and Keller, NASA/CR-2000-210055](https://ntrs.nasa.gov/citations/20000064095) give matching **small as-extruded bar** population fits. Both reports identify lots 3A–3E, three bars per lot, 28 mm finished diameter, high Fe and no post-extrusion heat treatment. The 2012 can dimensions disagree between inches and centimetres. Do not use that can size as a selection parameter. The thermal and tensile fits describe different specimens in this series.
- Thermal support uses the published fits inside the test spans. Conductivity starts at 83 K, heat capacity at 180 K and diffusivity at 300 K. These end at 1173 K. The lower bounds for the last two sit inside the plotted data. Resistivity uses the multi-lot result at 83–473 K. Strain derives from Eq. 22 at 70–1273 K, rebased by dividing the predicted lengths by the prediction at 293 K. The reported raw expansion limit cannot be carried over without covariance. No generic density substitution is applied. The later NASA handbook conductivity and heat-capacity formulas have shared ancestry.

[NASA/TM-2012-217108, Tables 7 and 9](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf#page=62) report 58 µm foil after 90% cold reduction. `study:ellis12-84-foil-l` and `-lt` preserve the longitudinal and long transverse means and standard deviations. Room-temperature modulus used a subset of four extensometer tests across both directions. Directional counts for E remain unknown. At 500 °C the text describes eight retained tests, while Table 9 gives four and five. Sample counts are withheld for that temperature. Heating in vacuum may have partly annealed the foil. Table 8 uses a different subset, which is excluded.

[Table 10](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf#page=66) gives three individual tube tests at RT and 0.002 s⁻¹. `study:ellis12-84-tube` retains the unloading and grip details. Its thermal history is unresolved. The [sheet strain-rate fits](mechanics.md#grcop-84-strain-rate-fits) use separate IDs. Table 11 prints stress units on coefficient rows shared with elongation. The elongation axes of Fig. 44 establish percent, with slopes per decade of rate. Source verification checks both ends of all twelve lines.

### Manufacturing and cyclic comparisons

- [Cooper et al., NASA/TM-2018-220129, Table 3 and Fig. 2](https://ntrs.nasa.gov/citations/20190001243) mapped 25 vertical LPBF bars. The NW1-1 coupon missed HIP. NE1-2 has conflicting speed labels. The SE2-1 elongation of zero conflicts with the authors’ description and stays withheld. The Fig. 2 PDF text order swaps two headings per row, so the check matches labels to values by location. Coupon position and laser settings vary together. No porosity from other cubes is assigned.
- [Landes et al., Tables 3–4](https://ntrs.nasa.gov/citations/20205008272) tested HIP batch 2 from blown-powder DED. Use only the columns based on average initial area. Two failed extensometer readings leave three longitudinal moduli and five lateral moduli. The reported standard deviations are reproducible to rounding from the individual values. Keep this RT result separate from measured Kelvin coordinates.
- [Barnes et al., pp. 8–9](https://ntrs.nasa.gov/citations/20220008611) describe twelve M2 builds with powder replenishment. Each tensile summary covers four specimens. The first nine builds also have low-cycle fatigue summaries. The count endpoint is the earlier of a 50% stress drop and failure. This is different from the test stop. No fatigue temperature is assigned.
- [Demeneghi et al., slides 6, 9, 10 and 17](https://ntrs.nasa.gov/citations/20240002513) report cycles to failure for vertical LPBF material after HIP, at six temperatures from −195 to 800 °C. Slide 17 tabulates 18 group means with three specimens per cell. The ± statistic is unspecified. We use the table's temperature of 20 °C where slide 9 says 21 °C. The strain definition conflicts between **amplitude** and **range**. The three reported labels stay literal. Surface group and frequency remain unresolved. The verifier compares each table entry with the corresponding mean marker on the split axis of slide 10. Do not convert a label to strain amplitude or fit a life law from these summaries.

```python
group = osl.get("study:demeneghi24-42-lcf-0p7")
print(group.statistics("fatigue_cycles", 78.15))
assert not group.check_coverage((78.15, 78.15), ["fatigue"])["supported"]
```

## Stainless steel 316L

[Bidulský et al., Tables 1–3](https://www.mdpi.com/1996-1944/13/15/3328) tested LPBF material as built and after stress relief at 400 °C for 60 min. Only 4.2, 77 and 298 K are supported. Uniform and total elongation are distinct. The authors specify at least three tests per condition but do not define the ± statistic or yield offset.

[NIST TN 2229, §5.3 and Tables 4–5](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2229.pdf#page=16) covers four vendors’ weld centers. The authors use stress at 0.5% total strain. Use `stress_at_005`. Each `study:weeks22-316l-w1` through `-w4` preserves two specimens at 4 K and three at 77 K. `statistics` distinguishes the published average (`value`) from the mean recomputed from rounded observations (`mean`). Weld-center tension supplies neither base-metal nor thermal contact data.

[NIST TN 2230 Update 1, Tables 7 and 8](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2230-upd1.pdf#page=20) identifies the same plates, with the crack advancing from weld root toward cap in the NQ orientation. The [original edition was withdrawn](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2230.pdf). `study:benzing23-316l-w2-nq` and `-w3-nq` contain only the eight qualifying 77 K initiation results out of 43 tests. `J_Ic` has units of J/m². No 4 K test qualified. The selected specimens support descriptive scatter only. The library does not promote provisional values to qualified results or infer a stress-intensity toughness in Pa·√m.

[Lim et al., Table 2](https://www.mdpi.com/2075-4701/15/9/971) give ultimate strength and elongation for three build angles and three thermal histories. The yield heading reads Kqf. Conversion to stress is unresolved, so this column stays out. Use `nominal` for values without numerical temperatures. A 600 °C stress relief for two hours is distinct from the two-stage heat treatment. [Laser deposition](thermomechanical_observations.md#laser-deposition), [service tests](service_observations.md) and the 77 K as-built LPBF test have their own identities. HIP and through-range cryogenic static data remain incomplete. Type 316 never fills a 316L gap.

[Outokumpu Supra, Table 7](https://www.outokumpu.com/en/products/product-ranges/-/media/files/products/supra/outokumpu-supra-range-datasheet.pdf#page=8) lists 316/4401 and 316L/4404 in separate rows. The values happen to agree. Each row gives conductivity, resistivity, heat capacity and modulus at 20 °C, density with no temperature, and one mean expansion coefficient over 20–100 °C. Select `table:outokumpu-ss316` or `table:outokumpu-ss316l`. The modulus method is unspecified.

Two further **316-only** compilations preserve the original Fahrenheit grid. [INCO 2980, Tables 4–5](https://nickelinstitute.org/media/8da00e0d350e3e1/2980_nickelpubincoausteniticchromiumnickel.pdf#page=17) uses million psi for the tensile and shear moduli. Its alternate metric heading is inconsistent. `table:inco-2980-316` and `study:inco-2980-316-shear` remain separate from each other and from [INCO 2978, Table XXXI](https://nickelinstitute.org/media/8d91ba68dc288de/ni_inco_2978_austeniticchromium_nickelstainlesssteelsatambienttemperaturesmechanicalandphysicalproperties.pdf#page=39). The tables do not establish a common melt or a shared test protocol for the three elastic constants. Use `E_unspecified`, `G_unspecified` and `nu_unspecified`.

### BAM resonance bars

The [IN718 workbook](https://doi.org/10.5281/zenodo.14617176) and [316L workbook](https://doi.org/10.5281/zenodo.14616480), both v1.1, identify each bar. The `process parameters` and `specimen overview` sheets give the manufacturing settings, orientation, geometry and treatment. Group porosity bounds apply to the build process. They cannot serve as measured porosity of an individual bar.

- `rho` is the bar’s initial geometric density at 24 °C (F4). For example, `obs:el-bam-in-a-v-1` and `obs:el-bam-in-a-v-2` have 8.241 and 8.233 g/cm³ respectively. Keep the bar ID for dynamic E and G.
- `rho_corrected` keeps the numbered hot rows of column F as isolated points. The [methods paper, pp. 4–7](https://doi.org/10.1038/s41597-023-02387-6) reports expansion corrections from outside sources. These values describe inputs to the resonance calculation. They cannot supply independent density or expansion measurements. The method limits for dynamic moduli do not apply to density.
- In `St_C_3`, C5:F13 repeat the room-temperature dimensions and density despite nonzero expansion in column G. The 18 corresponding hot E and G results remain inspectable under `include_held=True`. The hot densities are excluded. Both duplicate vertical wall histories remain on hold.

The [independent check](../tools/verify_studies.py) reads the workbook XML, verifies the specimen mapping and compares the retained F, L and N cells with SI results. For the density check, rounded bar dimensions reproduce the printed values within 2.5 kg/m³. Expanding the initial dimensions with column G reproduces the retained corrected densities within 1.2 kg/m³. These are checks on transcription and rounding only.

### Scan speed and resonant ultrasound

[Hayward et al., Tables 1–3 and Eq. 1](https://doi.org/10.1016/j.mtcomm.2025.114583) compare 800, 1,000 and 1,200 mm/s at 100 W. Table 2 gives one transversely isotropic RUS example per disc. Use `study:hayward-316l-800-transverse` for the [matrix](mechanics.md#directional-dynamic-stiffness). The table gives no S1/S2 identity for that spectrum. The pulse-echo comparison uses the whole disc. Table 3 fits volumetric isotropy on two neighbouring specimens, with the strongest texture at 800 mm/s. The two fits can use the same specimen. Count each specimen once.

Table 3 gives dynamic M and G, with derived E, K and ν. The published averages retain individual S1 and S2 readings under `nominal(key)["evidence"]`. At 1,000 mm/s, 0.312 and 0.281 give an average ν of 0.2965, outside rounding of the printed 0.295. That average is withheld. Review `identity.parameters` on `study:hayward-316l-1000-isotropic` for all three entries. For 1,200 mm/s the original ID remains `table:hayward-316l`. Post-treatment and test temperature are unspecified. See the [normalized inputs](../tests/fixtures/hayward-316l.csv) and [independent checks](../tests/unit/test_condition_tables.py).

### SRM 1155a and the melting interval

The [NIST certificate, pp. 1–3](https://tsapps.nist.gov/srmext/certificates/1155a.pdf) and the methods section of [Pichler et al.](https://doi.org/10.1007/s10853-019-04261-6) identify AISI 316. The paper title uses 316L. The reference material is searchable under **SRM 1155a** alone. Its certificate is for elemental analysis. The thermal results belong to the study.

- `study:pichler20-srm1155a-dsc` has 40 measured heat capacities at 473–1253 K [in Table 7](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=928362#page=12). Table 3 fits specific enthalpy over 500–1250 K. The printed coefficients give differences of up to 1.464 kJ/kg from the separate Table 6 entries on that grid. `value("enthalpy", T)` gives the fit relative to 298 K. `enthalpy(T, reference_K=...)` integrates the selected heat-capacity curve between two supported temperatures.
- `study:pichler20-srm1155a-pulse` uses [Tables 2–4 and the authors’ results](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=928362#page=8) from rapid heating. Density is available at 500–1675 K. Specific enthalpy, its reported slope and corrected electrical resistivity cover 1350–1675 and 1708–2900 K. **Liquid density is withheld**. The Table 3 correlation exceeds the [Table 6](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=928362#page=11) values by about 18 kg/m³ at each liquid comparison point. Expanded method uncertainties from Table 4 use a coverage factor of two. They describe the experiment, without an added allowance for model error.
- `nominal("latent_heat")` retains the reported 290 kJ/kg enthalpy difference across fusion. `identity.transitions` gives the reported 1675 ±15 K solidus and apparent 1708 ±30 K liquidus. Evaporation changes the composition. No interpolation through melting or prediction of repeated cycles is supported. Room density on the separate cylinder is available under `study:pichler20-srm1155a-cylinder`.

## Oak Ridge nickel survey

[Pawel and Williams, ORNL/TM-9616 (1985), Tables 4–5](https://www.osti.gov/servlets/purl/5337885#page=24) distinguish compiled data from calculations. Each entry below is one property. The survey does not establish compatibility with any particular heat, production route or build. Use `.estimate()` for the source and check `simulation_input` in the coverage report.

| Select with `osl.get` | Support | Interpretation |
| --- | --- | --- |
| `study:pawel85-625-cp-model` | 13 points, 4–500 K | Estimated throughout. The first percentage in Table 4 describes model spread, with possible errors up to about 30% discussed on p. 12. The second is a comparison with Kopp–Neumann, separate from the spread. |
| `study:pawel85-625-k-model` | 7 points, 4–100 K | Author estimates include phonon contributions inferred from other alloys. Uncertainty may reach ±40% at 4 K. |
| `study:pawel85-625-k` | 6 points, 150–500 K | BMI results via the supplier. No interpolation across the gap to the cold model. |
| `study:pawel85-718-aged-k` | 4–500 K | Linear interpolation on the published representative curve for aged material. The approximate ±5% band on p. 21 is descriptive. Thermal history matters particularly at 6–20 K. |
| `study:pawel85-718-cp-model` | 10 points, 4–250 K | Estimated. No direct transfer of 625 values. The authors adjust the calculation for mean atomic mass and warn of possible electronic effects. |
| `study:pawel85-718-aged-cp` | 400 and 500 K | Values based on Brooks et al. The 300 K table entry is below the reported 313 K experimental lower bound. |
| `study:pawel85-718-aged-rho` | 293 K | Density in the heading of Table 5. |

The 718 grade curve is a model for material in the nominal aged state described on p. 18. No precise cycle is documented. In Fig. 9 the length reference reads 293 K, while Table 5 crosses zero at 300 K. Its 500 K strain is also inconsistent with the figure. We omit this reduction and its implied density curve. The 625 expansion and resistivity columns combine different sources with unresolved compatibility. Neither is used.

## Inconel 625

[Bon et al., Tables 4 and 6](https://doi.org/10.1007/s11665-026-14887-8) compare four as-built LP-DED blocks. `study:bon26-625-p520` identifies the 500 W, 2,000 mm/min block. Its programmed layer increment is 0.55 mm. The reported mean layer thickness is 488 µm. Image analysis includes lack of fusion in the defect fraction, so there is no separate density inferred for a tensile bar. The three horizontal specimens per setting and ten Vickers indentations per block have different sample counts. Both Table 6 and comparison Table 7 give 680 MPa yield for P520, with incompatible ±16 and ±13 MPa. The SD is withheld. Table 6 gives 31.6% elongation, compared with 31% in Table 7. These results lack numerical test temperatures. The offset is unspecified.

[Poudel et al., Materials Science and Engineering A 889 (2024), 145826](https://doi.org/10.1016/j.msea.2023.145826) report vertical LP-DED bars. The [author’s copy, Table 2, p. 5](https://www.researchgate.net/publication/374905138_Tensile_deformation_behavior_of_laser_powder_direct_energy_deposited_Inconel_625_Cryogenic_to_elevated_temperatures) gives mean and SD for six specimens at each of seven temperatures, −195, 20, 200, 425, 650, 870 and 980 °C. `study:poudel24-625-vertical` keeps 0.2% offset yield, UTS, reduction in area and elongation. The bars were stress relieved, homogenized and solution treated. The experimental section specifies no HIP. The yield mean increases between 650 and 870 °C, so preserve the two means, their standard deviations and the gap. No fitted law is available. These numerical facts are adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Use `78.15` directly in kelvin or pass `UREG.Quantity(-195, "degC")` from `opensolids.units`. Rounding a binary temperature manually can place it on the wrong side of an isolated measurement.

[Special Metals, Tables 2–4 and 6](https://www.specialmetals.com/documents/technical-bulletins/inconel/inconel-alloy-625.pdf#page=2) gives a calculated grade-level heat capacity. The anneal at 2100 °F for 1 h is tied to the transport columns in Table 3. Conductivity runs from 116.15 through 1144.15 K with one further point at 1255.15 K. The blank at 927 °C remains a gap. Mean expansion has a separate footnote and a 70 °F reference. Table 4 uses a dynamic test on hot-rolled rod, with annealed and solution-treated material kept separate. Table 6 distinguishes unexposed bar from three separate 2000 h exposures. Room-temperature results stay nominal. Use the original printed Celsius temperatures for exposed tests.

[Georgia Tech Gen3 CSP](https://gen3csp.gatech.edu/inconel-alloy-625/) provides [20 spreadsheet rows](https://gen3csp.gatech.edu/wp-content/uploads/2020/10/Inconel625.xlsx) in Sheet1 A2:G21 at 533.15–1273.15 K. The author reports 95% measurement uncertainty. Each conductivity value can be reproduced using the diffusivity, specific heat and assumed constant 8440 kg/m³. The assumption is excluded from density lookups. [Brankovic, pp. 64–65](https://repository.gatech.edu/server/api/core/bitstreams/319a994f-7842-4d9a-b9a6-aceda820ce3a/content#page=84) describes calorimetry and features near 600–700 °C. Keep only the published setpoints and the unresolved manufacturing route.

[Sadek et al., Fig. 5](https://www.sciepublish.com/article/pii/978) gives XY and XZ elevated-temperature HT3 tests after HIP. Exclude the ambiguous 500/540 °C position. See the [separate IN625 AM Bench tests](mechanics.md#stress-and-strain). No cryogenic extension of either series is established.

## AlSi10Mg

The [EOS January 2022 sheet](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) groups tensile tests by process on pp. 7, 13, 18, 22, 26, 31 and 35. Filter `source="eos-alsi10mg"` by the parameter set, axis and treatment. The M 290 with 30 µm layers has separate as-manufactured, T6 and stress-relieved conductivity entries on p. 8. For example, use `osl.get("study:eos-alsi10mg-m290-30-t6-h").nominal("k")`. No numerical test temperature is stated. The p. 7 stress-relief note gives strengths after 90 minutes at 270 °C without an axis. This recommended cycle is unconfirmed for the p. 8 conductivity tests. The thermal expansion intervals specify neither axis nor treatment and have their own ID.

[Van Cauwenbergh et al., Tables 1–2 and Fig. 1](https://www.nature.com/articles/s41598-021-85047-2) distinguish as-built, direct-aged (170 °C, 6 h), stress-relieved (270 °C, 2 h) and baseplate-preheated (200 °C) LPBF samples. Conductivity is **derived** from electrical data. The reported values in that order are 124, 153, 168 and 183 W/(m·K). They have a room label only. The [supplement, Table A1](https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-021-85047-2/MediaObjects/41598_2021_85047_MOESM1_ESM.docx) gives resonant measurements. The direct-aged dynamic E differs between text and supplement (70.2 and 70.3 GPa), so it is withheld. Oriented tensile groups and the cast T6 comparison remain independent. Build preheat is a manufacturing parameter. It does not establish a post-build temper.

[Lehmhus elevated-temperature bars](../examples/plots.md#alsi10mg-yield-strength) used 350 °C for two hours. Room-temperature modulus, an as-fabricated thermal curve and assumed model inputs cannot fill the 398.15 K gaps on one specimen. Gaps remain across HIP schedules, dwell times and cryogenic temperatures.

[Naeem et al., Tables 1 and 2](https://www.nature.com/articles/s43246-025-00793-4) report horizontal LPBF bars after HIP at 520 °C and 100 MPa for 2 h. `study:naeem25-hip-insitu` keeps just the 15 and 293 K points of the slower neutron-diffraction experiment. The 0.2% offset is explicitly stated for phase stresses. Only bulk results are included, with offset unresolved. The four separately indexed screening groups have room labels only. The [supplement, Tables S1–S2 and Fig. S1](https://static-content.springer.com/esm/art%3A10.1038%2Fs43246-025-00793-4/MediaObjects/43246_2025_793_MOESM2_ESM.pdf) gives composition and orientation. The [review response, p. 9](https://static-content.springer.com/esm/art%3A10.1038%2Fs43246-025-00793-4/MediaObjects/43246_2025_793_MOESM1_ESM.pdf) explains the change from AlSi10Mg to Al10SiMg in the name. This alternate spelling finds only these entries.

[Růžičková et al., Tables 2–6](https://www.mdpi.com/2075-4701/12/9/1497) distinguish dwell time at 240 °C and cooling route after 300 °C. Use `nominal`. The as-built ultimate strength conflicts between Table 4 and Tables 5–6 and is withheld. Vickers hardness retains the HV10 designation and original number in the evidence. Use `units="kgf/mm^2"` for its conventional numeric scale. The SI pressure equivalent uses 9.80665 MPa per unit. Hardness cannot substitute for tensile strength.

### Cast sections and strip

[Neuser et al. (2022), Tables 2–5](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf#page=7) report sand-cast EN AC-43000. A stepped plate supplied five section thicknesses from 2 to 4 mm. Select `temper="F"` or `temper="T6"` within a section. T6 used 525 °C for four hours, water quenching and 170 °C for six hours. The reported ± values have unspecified statistical meaning. The source gives no actual test temperature.

```python
import opensolids as osl

for temper in ("F", "T6"):
    section = osl.get("AlSi10Mg", process="cast", source="neuser22",
                      temper=temper, parameters={"section_mm": "2.0"})
    print(section.id, section.nominal("sigma_uts", units="MPa")["value"])
```

[Neuser et al. (2023), Tables 1, 2, 4, 5 and Fig. 6](https://www.mdpi.com/2504-4494/7/4/132) tested **1.9 mm twin-roll cast strip**. Both treatments used 525 °C for four hours. Aging lasted 4.5 hours at 120 °C for ht1 and 170 °C for ht2. The cooling method is unspecified. The numerical strip column has priority. Yield, ht1 ultimate strength and ht1 elongation use the two Fig. 6 axes. Their reading allowances describe graph resolution. The strip study's sand-cast controls repeat earlier results and are excluded.

### LPBF aging and thermal exposure

The same nominal heat treatment can precede different tests. Use one ID for the whole calculation. T5 uses 160 °C for four hours. T6R adds a ten-minute solution step at 510 °C and water quenching before six hours at 160 °C. T6B uses one hour at 540 °C, water quenching and four hours at 160 °C.

| Test | Example condition | Available results |
| --- | --- | --- |
| Bulk tensile bars at reported RT | `study:diegidio23-tension-alsi-t6r` | Yield, ultimate and elongation for AB, T5, T6B and T6R. [Table 2](https://www.mdpi.com/1996-1944/16/5/2006#t002) repeats the [rod study](https://doi.org/10.1007/s11663-021-02365-6). The miniature specimens in Table 3 have a different protocol. |
| 30 min ramp and 30 min hold at 200 °C | `study:diegidio22-hot-alsi-t6r` | Tensile results plus the fitted Hollomon exponent. [METAL 2022, Figs. 1–2](https://doi.org/10.37904/metal.2022.4433) gives no complete constitutive calibration. The room-temperature comparisons and repeated Fig. 8 bars in the fatigue paper are counted only once. |
| 41 h at 210 °C before testing at 200 °C | `study:diegidio23-oa-alsi-t6r` | [§3.2.1 and Fig. 7](https://doi.org/10.1002/adem.202201238) report relative strength losses against each temper at RT. The [four normalized percentages](../tests/fixtures/diegidio23-oa.csv) include the effect of both test temperature and prior exposure. No absolute stress is inferred. |
| Integrated electroless Ni-P and DLC deposition | `study:diegidio23-dlc-alsi-t6r-c-tension` | [Table 2 and Fig. 16](https://www.mdpi.com/1996-1944/16/9/3313) describe T5-C and T6R-C. DLC deposition at about 180 °C for 4–5 h replaces the usual aging step. Tension, bending and substrate hardness are separate groups. |

```python
short = osl.get("study:diegidio22-hot-alsi-t6r")
exposed = osl.get("study:diegidio23-oa-alsi-t6r")
print(short.estimate("sigma_y", 473.15, units="MPa").value)     # 129
print(exposed.estimate("sigma_y_loss", 473.15, units="%").value)  # 65
assert "sigma_y" not in exposed.at(473.15)
```

[The polished rotating-bending study, Tables 1–2, §2.5 and Figs. 8–9](https://www.mdpi.com/2075-4701/13/2/263) uses R = −1, 33 Hz and 15 specimens per staircase. `fatigue_strength_2e6_50` is the estimated stress amplitude at a 50% probability of failure by two million cycles. It provides neither a life curve nor a design limit. Table 2 gives 25 °C explicitly for this study. For T6R the room-temperature SD differs between pp. 9 and 17. At 200 °C both fatigue-strength values conflict between the abstract and body. Fig. 9 also disagrees for T6R. These disputed fields are excluded. The `-runout` entries preserve residual Brinell hardness after the hot tests, without assigning 200 °C to the indentation.

## 6061 and modified A6061-RAM2

[Hydro, pp. 1–2](https://www.hydro.com/globalassets/01-products--services/extruded-profiles/americas/ena-resources/alloy-data-sheets/hydro_2019_data_sheet_6061.pdf) gives typical extrusion values and separate acceptance limits. [Kaiser sheet, coil and plate](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1015/Kaiser_Aluminum_6061_Sheet_Coil_and_Plate.pdf) lists rolled tempers. Keep O, T4, T451, T4511, T6, T651 and T6511 where specified. A shared table cell is one supplier statement, never an independent repeat. The rolled product family melting interval is a supplier typical. It cannot supply latent heat or a phase fraction model. [Sapa, PDF pp. 10 and 12](https://data.wsdot.wa.gov/accountability/ssb5806/Repository/7_Project%20Delivery/C-8078%20-%20Temp%20Test%20Pile/2-0%20Materials/RAM-0009-3.pdf) and [Alcoa, Fig. 61](https://shepherd.caltech.edu/EDL/publications/reprints/galcit_fm2003-003.pdf) refer to particular test reports.

Cryogenic 6061-T6 equations have their own limits. A6061-RAM2 is a modified formulation. It cannot fill a baseline AM 6061 request. Temperature-dependent overaging, emissivity for specified surfaces and reversible versus irreversible changes require additional evidence.

[Yilmaz et al., §§2.1–2.3 and Table 2](https://doi.org/10.1016/j.msea.2025.149574) compare five LPBF 6061 conditions at 150 W. Use `source="yilmaz-6061"` for as-built, direct-aged, annealed, T6 and HIP material. `table:yilmaz-6061` retains the T6 record. Each Archimedes result covers five coupons with five measurements each. The XRM porosity uses 8 µm resolution. The reported relative density uses a nominal 2.70 g/cm³ reference, described as cast in the caption and wrought in the discussion. Keep porosity and relative density independent. The [numeric cells](../tests/fixtures/yilmaz-6061.csv) preserve each ± term. Neither the XRM sample count nor a confidence level is inferred.

[Elementum 3D, A6061-RAM2, Rev A, pp. 1–2](https://www.elementum3d.com/wp-content/uploads/2024/10/MKT-EXT-00466-A6061-RAM2-Web-Data-Sheet.pdf) identifies M290 samples with T6 treatment. Use `table:e3d-ram2-t6` for nominal supplier properties. The chart’s fatigue temperature does not establish the other test temperatures. The modulus is ultrasonic. The sheet prints ±12 MPa for yield and ±2.0 ksi, about ±13.8 MPa. The metric statement retains the discrepancy. Eight `roughness_Ra` groups keep upskin and downskin angles distinct. For example, `study:e3d-ram2-t6-up-40` describes an as-built surface on a T6 sample, with the order of profilometry and heat treatment unspecified.

### Elevated-temperature aluminum

[Allen, Virginia Tech, 2012, pp. 18–20 and 71–75](https://vtechworks.lib.vt.edu/server/api/core/bitstreams/b96b3a87-5286-449f-a4ab-2c2e9e57fefa/content#page=80) tested 6061-T651 plate and a second wrought alloy, 5083-H116. Use `obs:allen12-6061-t651` or `obs:allen12-5083-h116`. These IDs describe the starting temper. Elevated tests used induction heating at 50 °C/min under zero load with a ten-minute hold. This is a heating protocol. Properties after cooling or sustained exposure require separate evidence.

- Tables A-1 and A-2 give four tests at each of 11 setpoints from 25 to 500 °C, at 0.001/s. The panel mean, range, sample scatter and all four rows are available. Table 3-1 lists three mechanical and one laser extensometer test at each temperature. No mapping from row to instrument or published specimen ID is assumed. The curves remain point-only.
- Thesis pp. 27 and 32 say 0.02% offset. The [later review by Summers et al.](https://doi.org/10.1186/s40038-015-0007-5) says 0.2%. Use `sigma_y` for the reported yield. `sigma_y_02` remains unavailable.
- Tables B-1 and B-3 contain 39 constant-load tests per alloy. Two secondary creep slope calculations share each case ID. For the first 6061 test at 300 °C and 80 MPa they differ by over a factor of two. Both stay visible. The source permits early termination without a per-case outcome. These rates establish neither rupture times nor runouts. The multi-step activation experiments and the thesis creep fits remain excluded.

## NASA copper rod tests

[De Groh, Ellis and Loewenthal, NASA/TM–2007-214663](https://ntrs.nasa.gov/citations/20070017311), pp. 4–8, Tables 1–7, 10–11, Figs. 14–18. These data supersede no registry IDs. A previously withdrawn attribution to additive manufacturing remains withdrawn. The four wrought alloys were hard-drawn rods. Each simulated braze exposure has a separate identity. Table 2 gives a 935 °C hold for 22.5 ± 2.5 minutes followed by controlled and free cooling. These are bulk coupons with a thermal history. No joint property is asserted.

- Tables 3–7 supply 216 values. Tensile tests use an extensometer, and compression uses crosshead displacement. The reported strain rate is 0.005 per minute. Table 7 gives 23 and 350 °C in place of the general list in §II.A. The numerical grid follows the individual table. Tensile and compressive yield use 0.2% offset. The GlidCop Al-15 tensile yield cells duplicate ultimate strength across both columns and stay excluded.
- GRCop-84 has explicit HIP elongation columns in Table 5. Only these columns enter `obs:degroh07-84hip-ar` and `obs:degroh07-84hip-935`. Figures 14, 15 and 17 report pooled HIP and extruded strengths or contraction. Other columns without unique process identification and the historical adjusted creep fits stay excluded.
- Table 10, p. 23, gives 18 CuCrZr constant-load vacuum tests. Life and secondary rate share one case ID. [Table 11 rate fits](mechanics.md#published-cucrzr-rate-fits) are valid in the implementation only over the observed stress range at each tested temperature. All four regressions are checked against the reported coefficients. Step-loaded data use a different protocol and remain separate. Table 12 averages repeated heating cycles. It does not establish a single stable treatment for thermal strain.
- The verification tool uses rotated page coordinates and column boundaries to check every property cell, including the offset in column order between elongation and area reduction. No other alloy, temperature or treatment supplies a missing entry.

## CuCrZr cyclic holds

[Singh et al., Risø-R-1528 (2005)](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7710886/ris_r_1528.pdf#page=23), pp. 5–6 and Tables A1–A2, pp. 22–27. The zero-dose Outokumpu specimens share a 1233 K solution anneal and 733 K prime age. Additional anneals at 873 K for one and four hours have separate identities. These cases stay separate from the earlier tensile study and all irradiated results.

- A1 gives 35 strain-controlled rows at 295 K. Only the directly printed total amplitude enters the numerical view. The HT2 case with 7,616 cycles lists components of 0.250% and 1.150% against a total of 0.40%. Those two readings are flagged and never added, repaired or used to fit a law.
- A2 gives 82 load-controlled rows at 295 and 573 K. The 214.5 MPa prime-aged test at 573 K has a lower bound of 6,000 cycles. The 382.5 MPa, 10 s result occurs twice. Both page locations are flagged. There are no specimen IDs or verified replicate counts.
- The stated ratio refers to fully reversed loading. Holds apply to both extremes. The reported 0.5 Hz is the loading frequency. It does not include the holds. The endpoint is separation, except for the lower bound. The [mechanical test API](mechanics.md#fatigue-rupture-and-secondary-rates) returns individual rows. An isothermal stress or strain alone is insufficient to select a lifetime.

## Model inputs and grade sheets

Use `sigma_y_model` to inspect the initial yield parameters of the CuCrZr, IN718, 316L, 6061 and AlSi10Mg simulations. See [Ferraiuolo, Tables 3–4](https://doi.org/10.3390/met13030470), [Failla, Appendices A–B](https://doi.org/10.3390/met14111210), [Nain, Table 1](https://doi.org/10.3390/ma15124093), [Hu, Table 2](https://doi.org/10.3390/ma17051039), [Rong, Table 2](https://doi.org/10.3390/cryst11020205) and [Wu, Tables 2–3](https://doi.org/10.3390/cryst12091309). These series use populated temperatures inside the retained elastic domain. A model threshold cannot satisfy a strength check. The [Malmelöv IN625 model, §2.2.1 and Table 1](https://doi.org/10.3390/met10010058) gives conductivity, constant density and heat capacity on different domains. It identifies a tangent expansion coefficient but omits the reference length. Keep the model’s Scheil solidus separate from the latent heat interval. Neither this model nor Failla’s IN718 inputs provide an enthalpy curve through melting.

- [Dao, §2.4 and Table 3](https://doi.org/10.1016/S1359-6454(01)00295-6) measured 6061-T6511 in compression along the extrusion axis. The 284 MPa estimate is at zero offset. The assigned Poisson ratio has a separate model ID.
- [Rosito, Tables 1 and 3 and Fig. 4](https://doi.org/10.3390/met13061128) report six horizontal A6061-RAM2 coupons. The stated laser power, layer and hatch do not reproduce the energy density at the reported speed. The earlier density cubes have their own ID. No porosity is inferred.
- [C10100](https://alloys.copper.org/alloy/C10100) and [C11000](https://alloys.copper.org/alloy/C11000) have distinct density and melting entries. The annealed [ASSDA grade table](https://www.assda.asn.au/images/2015/Technical_Pages/Typical_Physical_Properties_Annealed_Condition.pdf) gives 316 and 316L conductivity at 100 °C. Its modulus has no test method, and the heat capacity interval cannot be assigned to a particular temperature.

## Chemistry and batch scope

`identity.reported_designation` preserves a source name such as CuCr1Zr. The [Kim tables, p. 25](https://koreascience.or.kr/article/JAKO202423274140713.pdf#page=2) give CW106C specification ranges for copper and the authors’ powder values for steel. A range never becomes a tested lot mean. [Lehmhus, Table 1](https://www.mdpi.com/1996-1944/15/20/7386) gives supplier values and measurements on printed samples. The [verification table](../tests/fixtures/lehmhus22-chemistry.csv) separates those columns and retains each OES result with the reported mean. Adapted from Lehmhus et al., Materials 15, 7386 (2022), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

For [IN625, Table 1](https://www.mdpi.com/1996-1944/15/19/6606), the two printed alloy rows differ from their feedstocks. [AM Bench §2.2, Table 1](https://www.nist.gov/system/files/documents/2022/06/17/AMB2022-04%20Measurement%20and%20Challenge%20Descriptions_1.02.pdf#page=3) identifies powder lot M341901 for B2 only. The B3 compression cylinders have no assigned B2 chemistry. For [GRCop, Table I](https://pmc.ncbi.nlm.nih.gov/articles/PMC12647194/) the link between sample and build number is inferred from order and route. It carries that qualification into each composition.

## Recheck original sources

For Poudel, the digest covers the [normalized numeric cells](../tests/fixtures/poudel24-table2.csv) extracted from Table 2. The PDF text and the author's HTML rendering agreed, including the wrapped SD on the 870 °C row. The PDF file itself is unpinned. The verifier always checks the 28 mean/SD pairs against the normalized CSV. To compare a local original directly, run `python tools/verify_studies.py --poudel-pdf /path/to/article.pdf`. This source is separate from the file count below.

The [source CSV](../materials/profile_sources.csv) records a locator, rights note, hash and hash scope per dataset. The eleven NASA handbook columns retain the previously verified [Rev. 3.1 edition hash and independent table checker](decisions/handbook.md#reproduce-the-checks). For the annealed NBS specimen, Hayward, Yilmaz, Chen, Elementum, Velo3D, Outokumpu and both INCO compilations the hashes cover normalized source cells checked by [separate table tests](../tests/unit/test_condition_tables.py). The controls preserve the original units. Their hashes identify the transcription only. For other `study:` sources with original document hashes use the exact original PDF, supplemental DOCX, XLSX or the [NIH text-mining XML](https://pmc-oa-opendata.s3.amazonaws.com/PMC6675028.1/PMC6675028.1.xml). Use [Scherman XML](https://pmc-oa-opendata.s3.amazonaws.com/PMC9572894.1/PMC9572894.1.xml) for the rotor joints and NIST TN 2230 Update 1 for fracture. The NASA archive mirrors give the verified PDF bytes for [thermal](https://archive.org/details/NASA_NTRS_Archive_20000064095) and [tensile](https://archive.org/details/NASA_NTRS_Archive_20120008551) fits. Include both versions of the Zeng study, the published Pianese paper, [NASA/TM–2007-214663](https://ntrs.nasa.gov/api/citations/20070017311/downloads/20070017311.pdf), both Singh reports (Risø-R-1436 and Risø-R-1528) and the Zhang study, the surface and IN718 studies above, the Allen thesis, the NIST 1155a certificate, the two supplemental PDFs for Naeem, the [Niu accepted manuscript](https://public.magnet.fsu.edu/AToth/NSF%20publication%20access/2022/02%20Newly%20Entered%20Pubs%20February%202022/2022%20cited/2022_Cryogenic%20Temperature%20Properties.pdf) both Special Metals bulletins and the two Ono papers linked above. A hash covering a metadata record elsewhere is not proof of the original bytes. No external documents are bundled.

1. Save one copy of each original as `<source_sha256>.pdf`, `.docx`, `.xml` or `.xlsx` in a separate folder. Use the original report from each linked source, including both files for Van Cauwenbergh and the direct workbook link above. Different editions require review.
   For the BAM check include both v1.1 workbooks and the [methods paper](https://pmc-oa-opendata.s3.amazonaws.com/PMC10359337.1/PMC10359337.1.pdf) with SHA-256 `8e219116c579ff7f1ad5065c7332c86fca28f4fdb0b168a26fc0e63dc9f560d5`.
   For the AM Bench chemistry check also save the [challenge protocol](https://www.nist.gov/system/files/documents/2022/06/17/AMB2022-04%20Measurement%20and%20Challenge%20Descriptions_1.02.pdf) as `be39003b8180f4c8a4416b1f82ac16a23afa901eb04207820ba027d2065e69e9.pdf`.
   The [earlier NASA rupture table](https://ntrs.nasa.gov/citations/19940024337) is a duplicate check. Its PDF has SHA-256 `11fe6c483a58c80fb01e6ec0ce729ef88d7b1344b6f302533141e8973d6ddb17`.
2. For the older grade tables add the digest-named files in [the source index](../src/opensolids/_conditions/_copies.py), including the CDA HTML pages and MOOSE source file. Install PyMuPDF and openpyxl in a verification environment, plus scipy and Pillow for the copper sheet plots. Run the checks from the repository root with OpenSolids installed.

```sh
python tools/verify_studies.py --originals "$ORIGINALS"
python tools/verify_legacy.py --originals "$ORIGINALS"
python tools/condition_gate.py
python tools/audit_profiles.py
```

The [earlier tables verifier](../tools/verify_legacy.py) checks archived originals, including numerical model inputs and conversions. The scanned [NIST SRM 736 certificate](https://tsapps.nist.gov/srmext/certificates/archives/736.pdf) is checked with the seven polynomials on p. 3 and their integrals from 293 K. The verification tolerances of 0.005 µm/(m·K) and 0.6 µm/m allow for printing precision. The [WSU copy](https://hulc.nianet.org/wp-content/uploads/2025-HuLC-Washington-State-University-Technical-Paper.pdf#page=21) uses an independently read set of numbers, including both imperial temperature and conductivity. Those two checks use manual readings of the scans. Neither is optical character recognition.

The [original-source verifier](../tools/verify_studies.py) checks the file digests, inspects source cells and recalibrates chart coordinates against rendered images, embedded shapes or raster marker centres. It also checks relationships such as free expansion and workbook conductivity. The [condition gate](../tools/condition_gate.py) independently exercises support, adjacent values, identity, snapshots and scalar/array agreement. Source checks detect extraction errors. They do not independently repeat the experiments, determine redistribution rights or establish engineering allowables.
