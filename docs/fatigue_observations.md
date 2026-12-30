# Strain-controlled fatigue of LPBF 316L

The [BAM deposit by Luis Ávila and Birgit Skrotzki, version 1.0](https://zenodo.org/records/23694926) reports **14 specimen tests** under one build and heat-treatment condition. OpenSolids returns the number of cycles to a **10% change in maximum stress**, determined graphically. Every specimen reached that criterion. Two remained unbroken when testing stopped. Use the reported endpoint for comparison only. These tests establish no fatigue curve, fracture life, endurance limit or design allowable.

```python
from opensolids import observations

db = observations.pilot()
cases = db.find(source_id="dur-bam")
assert len(cases) == 14
case = db.get(specimen_id="004A09f", temperature="RT")
assert case.event_observed and not case.right_censored
assert case.value == 28185 and case.life_unit == "cycle"
assert case.history["strain_amplitude_pct"] == 0.3
assert case.history["end_cycles"] == 62535 and not case.history["broken"]
assert db.get(hold_id="bam-interruption").specimen_id == "004A11f"
```

The same stable IDs appear in the bundled catalog. Filter by `source_id="dur-bam"` and set `held=False` for the 13 results without a review hold. Use `loading` for signed limits, test-end status, measured diameter and fracture location. Use `history` for the amplitude, radius sensor and cycle checks. There is no per-specimen uncertainty estimate.

## Read the endpoint and test end separately

The [workbook](https://zenodo.org/api/records/23694926/files/LCF-PBF-LB-316L_MD-TR_v1.0.xlsx/content) uses one worksheet per specimen. J8 gives test temperature, J11 and J13–14 give engineering strain range and limits, J20 and J206 describe the graphical criterion, and J250 gives its cycle count. J22–23 and J228–231 distinguish test end and fracture. The table uses cycles throughout. Percentages are engineering strain in percentage points.

| Specimen | Nominal test | Range | Amplitude | Criterion cycles | End cycles | Break location or status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 004A09f | RT | 0.6% | 0.3% | 28,185 | 62,535 | Unbroken |
| 001A06f | RT | 1.0% | 0.5% | 7,937 | 8,130 | Upper extensometer contact |
| 003A18f | RT | 1.3% | 0.65% | 5,036 | 5,125 | Within gauge |
| 002A15f | RT | 1.6% | 0.8% | 2,592 | 3,054 | Within gauge |
| 003A01f | 400 °C | 0.6% | 0.3% | 15,307 | 17,000 | Within gauge |
| 2013P05f | 400 °C | 1.0% | 0.5% | 4,735 | 4,992 | Lower extensometer contact |
| 2013P06f | 400 °C | 1.3% | 0.65% | 3,080 | 3,469 | Above gauge |
| 002A02f | 400 °C | 1.6% | 0.8% | 1,592 | 1,626 | Within gauge |
| 004A11f | 600 °C | 0.4% | 0.2% | **41,106 held** | 44,976 | Unbroken |
| 001A07f | 600 °C | 0.6% | 0.3% | 5,283 | 5,419 | Within gauge |
| 004A12f | 600 °C | 1.0% | 0.5% | 1,247 | 3,568 | Within gauge |
| 2013P10f | 600 °C | 1.3% | 0.65% | 770 | 1,487 | Within gauge |
| 2013P04f | 600 °C | 1.3% | 0.65% | 977 | 1,254 | Within gauge |
| 001A14f | 600 °C | 1.6% | 0.8% | 551 | 2,293 | Upper extensometer contact |

The [summary file](https://zenodo.org/api/records/23694926/files/LCF-PBF-LB-316L-eta-vs.-Nf.lis/content) labels its strain column as amplitude. Across all 14 tests the numbers match the **full range**. We retain that field and calculate amplitude as half the difference of signed limits. A strain ratio of −1, 0.001 s⁻¹ triangular total-strain control, initial tension, no dwell and testing in air are common to the campaign. Strain rate uses fractional strain per second. The four specimens that broke at an extensometer or above the gauge carry a location flag. Their stress criteria remain recorded.

**Duration caveat.** J227 in hours agrees to its printed precision with the nominal time to the criterion for every specimen. For 004A09f a 0.6% range traversed twice at 0.001 s⁻¹ gives 12 s per cycle. This yields 93.95 h at 28,185 cycles, consistent with the reported 94.0 h. The nominal time at 62,535 cycles is 208.45 h. The workbook alone cannot establish the elapsed time through test end. No conversion to lifetime in hours is made.

## Manufacturing and temperature

BAM reports argon LPBF at 275 W, 700 mm/s, 120 µm hatch and 50 µm layers with 90° rotation. The towers were treated on plate for four hours at 450 °C in argon and furnace-cooled. Polished round specimens loaded parallel to build Z had a 10 mm gauge length and a 12 mm parallel section. J41–47, J57, J95–98 and J210–212 document these conditions. The [bulk analysis](https://zenodo.org/api/records/23694926/files/LCF-PBF-LB-316L-MeasuredChem.Comp.lis/content) is shared across tests. Treat all 14 results as a single study when validating models.

Only one thermocouple at the bottom transition radius provided the temperature channel. J137, J150, J153–154 and J213–219 distinguish that sensor from the [sacrificial specimen profile](https://zenodo.org/api/records/23694926/files/LCF-PBF-LB-316L-T-Profile-Adjustment.lis/content). The profile gives 351 °C at the radius and 399/402/404 °C along the gauge at minute 30. Minute 90 gives 533 °C at the radius and 597/600/604 °C along the gauge. These examples describe calibration on another bar. No gauge gradient was recorded during the individual tests.

The workbook and cycle files label four tests as room temperature. The summary assigns 25 °C. The printed radius extrema through the criterion span 11.9–17.2 °C across those four tests, outside the 300–1000 °C calibration range listed in J150. Keep the label `RT` and avoid assigning any numerical gauge temperature.

## Cycle review

We checked all 164,928 rows across the 14 MaxMin files, including 118,398 cycles through the reported criteria. A diagnostic flags a signed strain extremum more than 5% of target amplitude from its limit, or stress extrema that fail to straddle zero. This is a review threshold. It does not determine the endpoint. Among cycles through the criterion only [004A11f](https://zenodo.org/api/records/23694926/files/004A11f-LCF-MaxMin.lis/content) triggered either check. Six other tests trigger one or both checks **after** the criterion. Their post-criterion cycle numbers are stored separately.

**004A11f stays held.** Cycles 1–10, 7001, 7002 and 14002 flag on strain. Cycles 7001 and 14002 also flag on stress. Seven complete cycles from two [instrument file](https://zenodo.org/api/records/23694926/files/004A11f-LCF-TestData.lis/content) windows contain 41,178 samples. All 42 extrema match the MaxMin file. Cycles 7001 and 7002 span 522.992 and 524.997 s with minimum radius readings of 46.4 and 13.7 °C. J30–33 mark interruptions inapplicable on all worksheets. The cause remains unresolved. The original record retains all seven waveform summaries and its original fields.

For the other 13 specimens, `history["cycles"]` is empty because no time-resolved waveform samples were reviewed. MaxMin rows contain no timestamps. No test is verified as uninterrupted and isothermal.

## Source checks and reuse

The [pilot builder](../tools/observations_pilot.py) runs offline. With the optional research checkout and pinned evidence database, `python -B tools/observations_pilot.py` checks the selection and generated bytes. With openpyxl and the archived inputs, add `--raw .research-work`. This verifies the two BAM deposits, the 220 existing IN718 modulus cells, the 14 LCF sheets, chemistry, profile, summary, cycle extrema and selected waveform windows.

The raw check uses the file paths in `research/archive.csv` and `research/ss_service/inputs.csv`, plus `elasticity/zenodo.json` under the archive root. [Zenodo metadata for the fatigue files](https://zenodo.org/api/records/23694926) and [resonance files](https://zenodo.org/api/records/14617176) provide file sizes and MD5 checksums. Complete BAM files are compared with those checksums and the archived SHA-256 values. For the three 004A11f byte ranges, SHA-256 covers only the named fragments. We make no full-waveform checksum claim.

Luis Ávila and Birgit Skrotzki, BAM, [Zenodo 23694926](https://doi.org/10.5281/zenodo.23694926), version 1.0, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). OpenSolids selected and reorganized test results, converted units, checked amplitudes, durations and sensor extrema, and added the review flags and hold.
