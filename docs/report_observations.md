# Individual observations from ARL and NASA reports

`opensolids.observations.reports()` opens an offline catalog of **78 results**, including **10 held for review**. Filters match exact, case-sensitive fields. The catalog exposes individual observations and their provenance. It never interpolates, supplies design allowables or activates material models.

| Material filter | Grade and state | Source and method | Results | Held |
| --- | --- | --- | ---: | ---: |
| `Al6061-T6511` | `6061`, `T6511` | ARL compression at 0.1 true strain | 12 | 0 |
| `Al6061-T6511` | `6061`, `T6511` | ARL Vickers indentation | 8 | 0 |
| `C110` | `C11000`, `annealed` | ARL Vickers indentation | 3 | 3 |
| `Al6061-T6` | `6061`, `T6` | NASA unnotched plate tensile | 8 | 4 |
| `Al6061-T6` | `6061`, `T6` | NASA unnotched ring tensile | 47 | 3 |

## Selecting a specific result

```python
from opensolids import observations
from opensolids.units import UREG

db = observations.reports()
rings = db.find(
    condition_id="cv-ring", property="sigma_y",
    temperature=UREG.Quantity(400, "degF"),
)
assert sorted(r.value for r in rings) == [34800, 35000, 35500, 35500]
assert all(r.unit == "psi" and r.unit_SI == "Pa" for r in rings)

copper, = db.discover(grade="C11000", temperature=294)
assert copper.held_count == 3
indent = db.get("cac37af880c47c4c1ef84821")
assert indent.value == 583 and indent.unit == "MPa"
assert indent.history["load_gf"] == 1000
assert "author-grade-link" in indent.holds
```

When multiple tests match, use `find()` to see all of them. `get()` requires exactly one. Use `temperature="RT"` for the 12 NASA observations without numeric room temperature. Absolute Pint quantities work for the source’s Fahrenheit temperatures. The CLI accepts temperatures in kelvin or the literal `RT`.

```sh
opensolids observations --reports --material Al6061-T6511 --discover
opensolids observations --reports --grade C11000 --held
opensolids observations --reports --condition-id cv-plate --temperature RT
```

## ARL measurements

Daniel Casem and Timothy Walter, DEVCOM Army Research Laboratory, [ARL-TR-10325, April 2026](https://arl.devcom.army.mil/arlreport/arl-tr-10325/). The [report cover and distribution notice](https://arl.devcom.army.mil/wp-content/uploads/sites/3/ARL-TR-10325.pdf#page=1) identify Distribution Statement A, public release and unlimited distribution. OpenSolids regrouped the readings, digitized marker positions and added SI conversions and review notes.

- [Sections 2.1 and 3.1](https://arl.devcom.army.mil/wp-content/uploads/sites/3/ARL-TR-10325.pdf#page=8) identify a single nominally 6.35 mm 6061-T6511 plate and loading through the thickness. Confirm the reported plate form and temper with a lot certificate before using it to represent extrusions.
- [Figures 2 and 3](https://arl.devcom.army.mil/wp-content/uploads/sites/3/ARL-TR-10325.pdf#page=12) give the instantaneous strain rates and compressive true stresses at 0.1 true strain. The markers cover 0.0014 to 75,300 s⁻¹. The two tests at 0.0014 s⁻¹ are distinct. **294 K is the initial temperature.** Low rates are largely isothermal and high rates adiabatic. Each ±0.5 MPa allowance covers reading and rounding the marker only. The source supplies no per-point experimental uncertainty.
- [Section 3.6 and Table 3](https://arl.devcom.army.mil/wp-content/uploads/sites/3/ARL-TR-10325.pdf#page=19) give 15-second indentation pressures at 294 K. The aluminum load is 100 gf, the copper load 1,000 gf. The pressures are in MPa. Do not treat them as conventional hardness numbers, yield stress or tensile strength.
- [Section 3.2](https://arl.devcom.army.mil/wp-content/uploads/sites/3/ARL-TR-10325.pdf#page=13) names 110 and C11000 for ETP copper and describes annealed 6.35 mm plate. Table 3 says ETP Cu. All three results retain an `author-grade-link` hold pending independent confirmation of the tested lot. This link applies only to the named report.

## Aerojet tensile measurements

Aerojet-General Corporation, Rocket Engine Operations – Nuclear, [report 2712, 1 January 1964, NASA CR-71751](https://ntrs.nasa.gov/citations/19660013527). [NASA NTRS metadata](https://ntrs.nasa.gov/api/citations/19660013527) states public distribution and `GOV_PUBLIC_USE_PERMITTED`, with no third-party material flagged. OpenSolids selected the unnotched strengths, converted psi to Pa and added holds and test context. These notices describe the cited reports. Third-party works require separate review.

[Tables 22 and 23](https://ntrs.nasa.gov/api/citations/19660013527/downloads/19660013527.pdf#page=124) identify 28 ultimate strengths and 27 reported 0.2% yields for [0.25-inch plate and heat 4034 rolled ring forging](https://ntrs.nasa.gov/api/citations/19660013527/downloads/19660013527.pdf#page=17). The 0.2% definition is preserved as printed. Numeric tests cover −423 °F for plate and −423, −320, −100, +200 and +400 °F for the ring. Orientation is unknown. Row numbers restart at each temperature, so use the complete locator. At −423 °F the first ring specimen has UTS 63,800 psi and a blank yield. The blank supplies no measurement or censoring limit. These reports contain no fatigue-event or runout status.

The [test procedure](https://ntrs.nasa.gov/api/citations/19660013527/downloads/19660013527.pdf#page=31) gives a nominal strain rate of 0.005 per minute. One −423 °F series used stress control after the extensometer failed. Five yields retain `aerojet-extensometer` holds because affected specimen IDs remain uncertain. Table 22 also marks all four plate yields as based on head travel. The report catalog labels their basis `estimated` and adds `aerojet-head-travel` holds. Two plate yields carry both reasons. Seven distinct NASA observations are held.

## Provenance and verification

The catalog preserves the IDs, printed values and CSV locations of 75 records in the optional research snapshot. Its three extra copper entries have `track="report_extension"`, `csv_row=None` and `research_manifest_sha256=None`. They share the ARL report, retain their own observation IDs and are outside the 5,720-row index. The catalog digest covers the entire pack. `as_dict()` exports a detached copy with original units, source, review reasons, transformations and digest.

To verify the bundled records in a checkout with the matching evidence index, run `python -B tools/report_observations.py`. The builder checks the pinned database and source metadata, compares every strength and hardness reading with the transcription controls, and checks the compression markers against both axes. Pass `--raw .research-work` to verify the two original PDFs and NASA rights record against the archive hashes in the optional `research/archive.csv`. The optional `--write` regenerates only the already pinned bundle. No network access or source files are needed for normal queries.
