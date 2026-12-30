# Alloy 625 tensile observations from NIST AM Bench

`observations.ambench()` returns **744 observations from 93 individual miniature bars**. Seven results per bar come from the true stress–strain workbook. An eighth is the engineering ultimate tensile strength calculated from the raw force trace. All results refer to the same build. Eight results from one specimen carry a review hold.

```python
from opensolids import observations

tests = observations.ambench()
bar = tests.get(specimen_id="0-X.01-1", property="sigma_uts", temperature="RT")
assert (bar.value, bar.unit, bar.held) == (817.220, "MPa", False)
assert bar.history["peak_force_N"] == 3188.384
assert bar.history["width_mm"] == 2.55 and bar.history["thickness_mm"] == 1.53
assert tests.get(bar.row_id).condition_id == "ni-625-b2-x-0"
assert len(tests.find(held=False, property="sigma_uts")) == 92
assert not tests.find(temperature=293.15)
```

Use `opensolids observations --ambench --specimen-id 0-X.01-1 --property sigma_uts` from a shell. `--held --discover` finds the affected group. The labels are case-sensitive.

## What the experiment covers

[NIST AM Bench 2022 CHAL-AMB2022-04-MaTTO, v1.1.1](https://doi.org/10.18434/mds2-2588) provides the response workbook, raw instrument files and guide. See [Moser et al., §§2.2–2.3](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=956657#page=6) for specimen preparation and test definitions, and [Tables 3–4](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=956657#page=16) for the usable groups. Source-specific fields are retained in `condition.details` and `history`.

- The as-built LPBF material was taken from build AMB2022-625-CBM-B2, NIST alloy 625 powder lot M341901. The EOS M270 process used nitrogen, 195 W infill, 800 mm/s, 100 µm hatch and 20 µm layers. There was no stress relief. The tensile gauge has no contour.
- Angles refer to loading relative to build Z. X and XY identify distinct laser scan strategies. The extensometer gauge length was 3 mm and the nominal rate 0.001 s⁻¹. `RT` preserves the reported room-temperature label. No kelvin setpoint is inferred.
- The workbook contains 93 complete sets of individual values. The X-only 30° and 45° results are invalid because specimens failed outside the gauge. No points are synthesized for those groups. Nine unmatched TH-series raw folders are excluded. The workbook size takes precedence over a nominal specimen count.
- A shared build, powder lot and processing history limit independence. Keep the study together for model validation. No population lower bound or engine design allowable follows from these measurements.

| Scan | Angle from Z | Bars in workbook | Bars without hold | Condition |
| --- | ---: | ---: | ---: | --- |
| X | 0° | 12 | 12 | `ni-625-b2-x-0` |
| X | 60° | 12 | 12 | `ni-625-b2-x-60` |
| X | 90° | 12 | 12 | `ni-625-b2-x-90` |
| XY | 0° | 12 | 12 | `ni-625-b2-xy-0` |
| XY | 30° | 9 | 9 | `ni-625-b2-xy-30` |
| XY | 45° | 12 | 12 | `ni-625-b2-xy-45` |
| XY | 60° | 12 | 12 | `ni-625-b2-xy-60` |
| XY | 90° | 12 | 11 | `ni-625-b2-xy-90` |

## Stress and strain conventions

| Property | Source units | Definition |
| --- | --- | --- |
| `E` | GPa | Slope of the true elastic region |
| `sigma_y_true` | MPa | True stress at the engineering 0.2% offset yield point |
| `sigma_uts_true` | MPa | True stress at maximum engineering stress |
| `strain_at_uts_true` | mm/mm | True strain at that same point |
| `stress_true_005`, `stress_true_010`, `stress_true_020` | MPa | True stress at 0.05, 0.10 and 0.20 true strain |
| `sigma_uts` | MPa | OpenSolids calculation from peak force in N divided by the original area in mm² |

The SI fields use Pa and dimensionless strain. `sigma_y` is absent. Statistics on columns are retained as verification controls only. The standard deviation across bars does not supply a per-bar uncertainty.

## Independent consistency check

The [builder](../tools/ambench_observations.py) reads 651 workbook cells, checks 56 group means and 56 sample standard deviations, then processes 1,043,322 raw force samples. It matches each bar using the workbook ID and enclosing raw directory. Nine instrument labels begin with the letter O where these IDs use zero. The file in `90-X.08-2` labels the test `90-X.08-2a`. The original instrument string and a match flag are preserved. No global alias is introduced.

OpenSolids compares peak force divided by original area with `sigma_uts_true × exp(−strain_at_uts_true)`. For 92 bars the two agree within 0.001 MPa. This checks arithmetic and linkage within the same experiment. It cannot establish physical accuracy or statistical independence.

**Specimen `90-XY.17-4` fails.** The measured peak force and original area give 984.673 MPa after rounding. The inverse conversion gives 991.236988 MPa. The difference before rounding is approximately 6.56389 MPa. The cause is unresolved. All eight results retain `tensile-closure`. No source result has been silently repaired.

## Reproduction and credit

With the optional research index, an authorized local copy of NIST's metadata, guide and answers ZIP at `.research-work/nickel/2588.{json,pdf,zip}`, and `openpyxl`, run `python tools/ambench_observations.py`. The builder checks the metadata, authors, edition, file digests and each included observation before comparing the serialized bytes. The wheel needs none of those files or reader dependencies. [Runtime tests](../tests/unit/test_ambench.py) repeat the per-bar arithmetic from the embedded dimensions and forces.

Jake Benzing, Newell Moser, Orion Kafka, Jordan Weaver, Nicholas Derimow and Nik Hrabe, NIST. Republished courtesy of the National Institute of Standards and Technology. See [NIST's data terms](https://www.nist.gov/open/license), [dataset](https://doi.org/10.18434/mds2-2588) and [methods paper](https://doi.org/10.1007/s40192-023-00333-3). OpenSolids selected results, joined records, computed engineering UTS, converted units and added review holds on 2026-12-29. No NIST endorsement or warranty is implied.
