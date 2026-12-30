# Printed AlSi10Mg and A6061-RAM2 at cryogenic temperatures

Two studies contribute **64 observations**, 32 per material. For each material, ten tensile specimens supply 20 results at 20 K. Two axial contractions refer to cooling from 293 K to 77 K. The ten conductivity fits per material are on hold.

Use `route="unknown"` because neither study identifies the metal printing process or post-build treatment. The modified alloy has family `Al6061-modified`. Its recorded grade is `A6061-RAM2` in Adams and `Al6061-RAM2` in Shenton. The results cannot establish values for unmodified 6061, a particular printing route, T6 or HIP + T62.

```python
from opensolids import observations, coverage

report = coverage("RAM2")
assert report["family"] == "Al6061-modified"
assert report["properties"]["k"]["status"] == "held_only"
assert report["properties"]["E"]["observations"]["matching"] == 10
db = observations.cryogenic()
for family in ("AlSi10Mg", "Al6061-modified"):
    assert len(db.find(material=family, route="unknown", held=False)) == 22
pair = db.find(specimen_id="Adams-XY-1", temperature=20)
assert {r.property: r.value_SI for r in pair} == {"sigma_uts": 459e6, "E": 73.4e9}
assert db.get(specimen_id="Adams-RAM2-XY-1", property="E").value_SI == 76.1e9
strain = db.get(condition_id="aa-shenton-ram-z", temperature=77, reference_temperature=293)
assert strain.property == "eps_th" and strain.value == -0.00462
assert len(db.find(property="k", hold_id="shenton-geometry")) == 20
```

In `observations.bundled()` filter by `pack_id="cryogenic"`. The historical track name `am6061` also covers related experiments on other materials. The two papers share a laboratory and one author. No common powder lot, build or specimen identity has been established across studies. Neither study supplies a material model or design allowable.

## Adams, Rinauro and Leachman at 20 K

[Table 1](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf#page=3) gives five tests in each direction per material. [Table 4](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf#page=6) pairs each ultimate tensile strength (MPa) with an elastic modulus (GPa) under the same sample column. Both are converted to Pa. OpenSolids assigns `Adams-RAM2-XY-1` for the first XY specimen in the upper block and `Adams-XY-1` for the first XY specimen in the lower block. The same convention covers ZX and columns 2–5. The paper supplies no global serial numbers. Count each pair once. All 20 specimens belong to the `aa-adams` study block.

| Condition | Source direction | UTS range (MPa) | E range (GPa) |
| --- | --- | ---: | ---: |
| `aa-adams-ram-xy` | XY, in the print layer | 532–627 | 73.8–77.7 |
| `aa-adams-ram-zx` | ZX, perpendicular to a layer | 398–615 | 71.9–87.5 |
| `aa-adams-si-xy` | XY, in the print layer | 414–531 | 61.3–90.3 |
| `aa-adams-si-zx` | ZX, perpendicular to a layer | 449–678 | 59.4–77.8 |

The [test method on printed pp. 3–4](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf#page=4) uses a modified ASTM D638 Type V geometry, the CRAFT apparatus, a speed of 0.016 mm/s and overnight equilibration in liquid hydrogen. A companion specimen compensated the longitudinal strain gauge during cooldown. The authors describe three shunt calibrations, including one before testing at 20 K. Modulus uses a least-squares slope. The fit interval is unspecified. The gauge exceeded its ±1.5% range and the table supplies no elongation. The cited standard and geometry do not establish qualification under a metallic tensile test standard.

On separate reference stock at 20 K the authors report deviations of 7.6% for strength and 3.0% for modulus. These comparisons give no specimen-level uncertainty. The five printed AlSi10Mg ZX moduli average 65.16 GPa, slightly above the printed mean of 65.1 GPa. We keep only the individual values. The builder checks each group's mean, sample standard deviation and standard error within rounding limits. The other materials, room-temperature comparisons and polymer print settings are outside this selection.

## Shenton, Reising and Leachman

[Table 2](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf#page=7) gives signed axial ΔL/L at 77 K relative to **293 K**. A quartz rod dilatometer and liquid nitrogen were used. These are dimensionless strains. No expansion coefficient is inferred.

| Table 2 label | Condition ID | Axial strain |
| --- | --- | ---: |
| AlSi10Mg-z | `aa-shenton-si-z` | −0.00424 |
| AlSi10Mg-xy | `aa-shenton-si-xy` | −0.00407 |
| Al6061RAM2-z | `aa-shenton-ram-z` | −0.00462 |
| Al6061RAM2-xy | `aa-shenton-ram-xy` | −0.00475 |

Retain these direction labels without equating them to the Adams orientations. Specimen numbers and independent replication counts are unavailable. All four series belong to the `aa-shenton` study block.

[Table 3](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf#page=8) reports a separate regression slope of qL/A versus ΔT for each direction and mean temperature at 20, 40, 60, 80 and 100 K. Three heat loads produce each fit. They are not independent specimens. The researchers use the 293-to-77 K contraction for geometry correction across the series. No conductivity was interpolated to 77 K. Each result retains `basis="fit"` and a review hold.

- **Geometry affects all 20 slopes.** Applying [Eqs. 2a–c and §2.2](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf#page=4) to an annulus gives a ratio of axial to radial resistance of `2L² / ((Ro² − Ri²) ln(Ro/Ri))`. With the reported 127 mm length and 30 and 6.35 mm radii this gives 24.17. The paper states approximately 96. Interpreting both transverse dimensions as diameters would give 96.66, but the actual specimen area and effective sensor spacing need verification. The `shenton-geometry` hold preserves every fitted value pending clarification. No rescaling was applied.
- **Ordering affects four fits.** The paper describes higher conductivity in z. Table 3 reverses this order for AlSi10Mg at 100 K (110.5 z, 118.1 xy) and RAM2 at 80 K (18.2 z, 18.7 xy), all in W/(m·K). The `shenton-order` and `shenton-ram-order` holds flag both directions for their respective materials.
- **RAM2 z at 20 K has conflicting values.** [Section 4.1](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf#page=7) reports 7.9 W/(m·K). The observation retains Table 3's 8.0 W/(m·K) under `shenton-ram-20k` with 7.9 in the history. It counts once.
- **Calibration limits interpretation.** Section 3.2 and Table 1 report two Cernox sensors with about ±0.01 K accuracy but use different model identifiers. The abstract reports system uncertainty of 5–10% and a validation difference of about 20% relative to NIST reference values. The worked propagation example concerns another material. No individual uncertainty was assigned to either series.

## Attribution and offline verification

Both IOP Publishing articles specify [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) on the first article page, PDF page 2. The publisher's version-of-record deposits also identify that license.

- R Adams, G Rinauro and J Leachman. [Ultimate Tensile Strengths and Elastic Moduli at 20 K of Additively Manufactured PA840-GSL, A6061-RAM2, and AlSi10Mg](https://doi.org/10.1088/1757-899X/1302/1/012006). IOP Conference Series: Materials Science and Engineering 1302 (2024) 012006. [Crossref record](https://api.crossref.org/works/10.1088/1757-899X/1302/1/012006).
- M Shenton, L Reising and J Leachman. [Thermal conductivity measurements for additively manufactured AlSi10Mg and Al6061-RAM2 Aluminum composites at cryogenic temperatures](https://doi.org/10.1088/1757-899X/1301/1/012171). IOP Conference Series: Materials Science and Engineering 1301 (2024) 012171. [Crossref record](https://api.crossref.org/works/10.1088/1757-899X/1301/1/012171).

OpenSolids selected AlSi10Mg cells on 2026-12-29 and RAM2 cells on 2026-12-30, normalized units, paired sample columns, documented methods and added review flags. Original figures, PDFs and other materials are excluded. All 64 observations preserve the historical database row IDs. Count overlapping archive rows once. The packaged review adds the geometry and RAM2 holds to the original AlSi10Mg ordering hold.

```sh
python -B tools/cryogenic_observations.py
python -B tools/cryogenic_observations.py --raw .research-work
```

The first command checks the packaged bytes against the pinned local evidence index and transcription controls. The second also needs PyMuPDF and the archived publisher PDFs at `.research-work/am6061/adams.pdf` and `.research-work/am6061/shenton.pdf`. It verifies both file hashes, credits, license statements, method anchors, table coordinates, directions, units and numerical cells. The publisher cover contains a variable download stamp, so a fresh copy may require renewed review. Only `--write` regenerates `cryogenic.json`, after comparing the rebuilt digest with the reviewed pin.
