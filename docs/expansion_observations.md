# Thermal expansion of cycled LPBF GRCop

[Chen et al.](https://doi.org/10.1016/j.mtcomm.2023.106665) measured thermal expansion on laser powder bed fusion coupons. The [supplement](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) supplies two different coefficients for each sample and temperature. OpenSolids includes **96 mean coefficients** and **96 provisional local slopes**. All local slopes carry a review hold.

| Property | Definition and support | Status |
| --- | --- | --- |
| `alpha_mean` | Appendix A. Mean linear expansion coefficient from 20 °C to endpoint T, calculated as (ΔL / L₀) / (T − 20 °C). L₀ is the initial specimen length. | Observation only. `reference_K=293.15` |
| `alpha` | Appendix B. Provisionally the derivative of ΔL / L₀ with respect to T, estimated by a centered least-squares line through five points. The original point spacing is unknown. | Held under `chen-heading`. No interval reference |

Both properties use ppm/K, numerically equivalent to the printed ppm/°C. The SI fields use 1/K. Section 2.6 gives 20 °C and 293 K for the strain reference. The Celsius tables and plots E and F support using the stated 20 °C, exactly 293.15 K. The 50 °C spacing between reported values gives no information about the spacing of the five regression points.

## Retrieve one sample

```python
from opensolids.observations import expansion
from opensolids.units import UREG

tests = expansion()
query = dict(specimen_id="GRCop-42-1", temperature=UREG.Quantity(500, "degC"))
mean = tests.get(**query, property="alpha_mean", reference_temperature=293.15)
local = tests.get(**query, property="alpha")

assert mean.value == 17.12 and mean.unit == "ppm/K"
assert mean.value_SI == 17.12e-6 and not mean.held
assert local.value == 18.84 and "chen-heading" in local.holds
assert local.reference_K is None
assert mean.history["averaged_cycles"] == (2, 3)
assert not tests.find(temperature=UREG.Quantity(525, "degC"))
```

The same specimen supplies both quantities. Use `held=False` to exclude the provisional slopes. The catalog performs no integration, strain reconstruction, curve fitting or interpolation. These observations establish no design allowable.

## Test history and limits

[Sections 2.1, 2.4, 2.6 and 3.5](https://www.sciencedirect.com/science/article/pii/S2352492823013569) describe multiple vendors and gas-atomized powder, including virgin and reused feedstock. Samples cut from feature plates were nominally 20–22 mm long with parallel ends. A DIL402C push-rod dilatometer heated them in argon. A nearby thermocouple measured temperature, an LVDT measured displacement and an alumina calibration corrected for instrument expansion.

The authors excluded the first cycle because precipitation, sample movement or creep could influence it. Each cell reports the average over **heating cycles 2 and 3** of the same specimen. No independent replicate count, point uncertainty or confidence interval is assigned. Build-relative direction, heating rate and prior heat treatment remain unknown. The article identifies HIP for conductivity specimens. That statement cannot establish the thermal history of these expansion coupons.

Each accepted sample has 16 endpoints from 100 through 850 °C. Sample IDs refer only to this study. Keep related rows together in validation. The archive's conservative `kt-bhandari` grouping does not establish a shared specimen or lot.

| Grade | Retained labels | Cells | Held |
| --- | --- | ---: | ---: |
| GRCop-42 | 1, 4, 5, 7 | 128 | 64 |
| GRCop-84 | 1, 2 | 64 | 32 |

- **Heading conflict.** Appendix B's caption and plots G and H identify instantaneous coefficients, yet the embedded table says average CTE. The conflict remains unresolved. The GRCop-42 sample order changes from 1, 2, 3, 4, 5, 6, 7 in A to 4, 2, 3, 7, 1, 5, 6 in B.
- **Sample exclusions.** GRCop-42 samples 2 and 6 repeat all tabular values from 50 °C onward in both tables and share a plot in C. Appendix E repeats a plot for samples 2 and 3. We excluded 2, 3 and 6 pending clarification. Sample 8 lacks a column in both tables.
- **Endpoint exclusions.** The two 25 °C rows repeat after column realignment. We omitted 25 °C and the neighboring 50 °C row. The authors discuss push-rod creep above 900 °C. We also omitted the 900 °C boundary. These choices do not demonstrate absence of creep in retained observations.

The separate [thermomechanical pack](thermomechanical_observations.md#free-thermal-strain) reconstructs 96 dimensionless strains from these same 96 unheld coefficients. Each strain records its parent ID. Count the pair once when grouping tests.

## Audit and credit

`history["table"]` identifies the source appendix, specimen column counting from 1 after the temperature column, and the text origin within the embedded EMF. `history["verification_plot"]` identifies the comparison panel and pixel calibration. `support` records separate SHA-256 digests for the DOCX, EMF and PNG.

Run `python -B tools/expansion_observations.py` from the checkout with the [matching historical index](observations.md#optional-local-research-database). It checks the original IDs, condition labels, source precision, units, references, holds and pinned pack bytes. For the full offline check, place the [publisher DOCX](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) at `.research-work/ss_expansion/chen.docx` and run `python -B tools/expansion_observations.py --raw .research-work` with NumPy and PyMuPDF available. Only `--write` restores the verified JSON.

The original file check resolves image relationships, decodes positioned UTF-16 text in both EMFs and compares each selected number with its corresponding blue marker on 12 plots. The largest absolute difference was 0.0694 ppm/K against a 0.10 ppm/K screening threshold. This checks transcription and sample alignment within the same experiment. It supplies no measurement uncertainty.

Yehong Chen, Congyuan Zeng, Huan Ding, Selami Emanet, Paul R. Gradl, David L. Ellis and Shengmin Guo, [*Thermophysical properties of additively manufactured (AM) GRCop-42 and GRCop-84*](https://doi.org/10.1016/j.mtcomm.2023.106665), Materials Today Communications 36 (2023), 106665. The [publisher](https://www.sciencedirect.com/science/article/pii/S2352492823013569) lists this Word attachment as supplementary material to the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) article. Elsevier's [standard CC BY agreement, Supplemental Materials, page 2](https://legacyfileshare.elsevier.com/em/standard-cc-by-jpla.pdf#page=2) applies the article license to accompanying supplements published with the open-access article. No conflicting notice was identified. OpenSolids selected cells, realigned columns, normalized units and added history, source coordinates, verification links and review holds. No endorsement is implied. No source images or document are redistributed.
