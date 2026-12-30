# Tensile results with unknown test temperatures

`observations.supplement()` contains four results from two experiments. Neither paper specifies the tensile test temperature. All four have `T_K=None` and match `temperature="unknown"` only when filtering by temperature. An `"RT"` or numerical query returns no matches. These records support exact retrieval only. They establish no temperature curve or design allowable.

| Condition | Property | Reported result | Interpretation |
| --- | --- | --- | --- |
| `sup-6061-unnotched` | `sigma_uts` | 295.31 ± 3 MPa | Mean ± one standard deviation, five bare coupons |
| `sup-6061-unnotched` | `apparent_tensile_modulus` | 70.72 ± 2 GPa | Mean ± one standard deviation, same group |
| `sup-c110-centre` | `sigma_uts` | 249 ± 10 MPa | Transverse series at 18–20 mm from the substrate. The abstract's direction wording is ambiguous. |
| `sup-c110-top` | `sigma_uts` | 145 ± 10 MPa | **Held** because the abstract and results assign different directions |

```python
from opensolids import observations

catalog = observations.supplement()
bare = catalog.get(material="Al6061-T6511", property="sigma_uts", temperature="unknown")
assert bare.value_SI == 295_310_000 and bare.n == 5
copper = catalog.get(material="C110", route="EB-DED", held=False)
assert copper.condition.grade == "C11000 feed wire"
assert catalog.get(hold_id="sup-cu-direction").held
```

## Aluminum control

[Wright et al., *Fibers* 14, 132 (2026)](https://www.mdpi.com/2079-6439/14/11/132) identify extruded 6061-T6511 flat bar in Table 1 and give the unnotched means in §3.1. The caption of Fig. 4 defines the error bars. We counted each mean once. The representative curve, notched specimens, composite repairs and flexural tests are excluded. The 25 °C temperature in §2.2 applies to curing the repairs.

The authors adapted ASTM E8/E8M for their specimens. They used maximum tensile load over the original 125 mm² area and a 25 mm extensometer at 1 mm/min crosshead speed (§2.3). The apparent modulus measures the slope of the initial linear region, with no numerical fit interval supplied. It has its own property key. The extrusion direction relative to loading is unknown.

## Wire-fed copper

[Osipovich et al., *Materials* 15, 814 (2022)](https://www.mdpi.com/1996-1944/15/3/814) fed 1.6 mm C11000 wire into an electron-beam melt pool on AISI 304. OpenSolids classifies that process as `EB-DED`. The grade describes the wire. Local deposit chemistry remains uncertified. The two results are from type C blocks built perimeter first, then filled (§2). The authors describe steel mixing near the substrate. We excluded the 2–4 and 10–12 mm results.

We transcribed §3.4 on p. 16 and used Fig. 18 only to check the series. The text labels both strengths transverse to growth (scan direction 2, OY). The abstract describes the sequence ending at 249 MPa ambiguously and explicitly associates 145 MPa with growth. The latter remains under `sup-cu-direction`, with the §3.4 label preserved for discovery. The precise upper sampling height, replicate counts and meaning of ±10 MPa remain unknown. The printed strain-rate unit is retained verbatim in `history` without conversion.

## Reproduce the selection

The two articles are © their respective authors and licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Each row carries its source, author credit, DOI, PDF digest and change description. OpenSolids selected the tensile entries, converted values and spreads to Pa, and added the method and review annotations. No figure values were digitized.

Run `python tools/supplement_observations.py` in the checkout to rebuild the JSON in memory from the transcription controls and verify the stored bytes and SHA-256. The optional `--write` restores only the pinned bytes. To check the source files offline with PyMuPDF, place the original [Fibers PDF](https://mdpi-res.com/d_attachment/fibers/fibers-14-00132/article_deploy/fibers-14-00132.pdf) and [Materials PDF](https://mdpi-res.com/d_attachment/materials/materials-15-00814/article_deploy/materials-15-00814.pdf) in one directory under their original filenames. Pass `--raw <directory>` to verify each digest, license link and selected page text. The script makes no network requests.
