[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# GRCop-84

27 distinct conditions. Copy an ID into `osl.get(id)` or filter with `osl.conditions('GRCop-84')`. Nominal values have no temperature. Directions are listed when reported.

[AM · 12](#am) · [Conventional · 13](#conventional) · [Other · 2](#other)

![Selected GRCop-84 conditions](../../docs/assets/plots/grcop-expansion.svg)

[Plot inputs](../../docs/assets/tables/grcop-expansion.csv) · [Plot gallery](../../examples/plots.md)

[Yield vs. temperature](../../examples/plots.md#grcop-yield-strength)

## AM

[LPBF (11)](#am-section-lpbf) · [LP-DED (1)](#am-section-lp-ded)

<a name="am-section-lpbf"></a>

### LPBF

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-tm-lpbf-84-1"></a>`obs:tm-lpbf-84-1`<br>[tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) | LPBF · HIP · disks from feature build plate | `diffusivity` 298.15–973.15 K · linear |
| <a name="obs-tm-lpbf-84-2"></a>`obs:tm-lpbf-84-2`<br>[tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) | LPBF · HIP · disks from feature build plate | `diffusivity` 298.15–973.15 K · linear |
| <a name="study-gradl-aiaa19-84-m2"></a>`study:gradl-aiaa19-84-m2`<br>[gradl-aiaa19](https://ntrs.nasa.gov/api/citations/20190030433/downloads/20190030433.pdf) | LPBF · SLM + HIP, cycle unspecified · round tensile bar | `sigma_uts` 294.2611111111111 K<br>`sigma_y` 294.2611111111111 K<br>`elongation` 294.2611111111111 K |
| <a name="ref-grcop-84-1-lpbf-bhandari"></a>`ref:grcop-84-1-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="ref-grcop-84-2-lpbf-bhandari"></a>`ref:grcop-84-2-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="obs-sx-84-1"></a>`obs:sx-84-1`<br>[sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF · thermally cycled, prior treatment unknown · feature build plate coupon | `alpha_mean` 373.15–1123.15 K · linear<br>`eps_th` 373.15–1123.15 K · secant<br>Observations · alpha<br>16 held |
| <a name="obs-sx-84-2"></a>`obs:sx-84-2`<br>[sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF · thermally cycled, prior treatment unknown · feature build plate coupon | `alpha_mean` 373.15–1123.15 K · linear<br>`eps_th` 373.15–1123.15 K · secant<br>Observations · alpha<br>16 held |
| <a name="study-gradl-iac19-84-tensile"></a>`study:gradl-iac19-84-tensile`<br>[gradl-iac19](https://ntrs.nasa.gov/api/citations/20190033311/downloads/20190033311.pdf) | LPBF · SLM, heat treatment and HIP status unresolved · tensile specimens | `sigma_uts` 293.15, 473.15, 673.15, 873.15, 1073.15 K<br>`sigma_y` 293.15, 473.15, 673.15, 873.15, 1073.15 K (0.2% offset)<br>`elongation` 293.15, 473.15, 673.15, 873.15, 1073.15 K<br>`reduction_of_area` 293.15, 473.15, 673.15, 873.15, 1073.15 K |
| <a name="study-gradl-iac19-84-thermal"></a>`study:gradl-iac19-84-thermal`<br>[gradl-iac19](https://ntrs.nasa.gov/api/citations/20190033311/downloads/20190033311.pdf) | LPBF · SLM, heat treatment and HIP status unresolved · thermal specimens | `k` 8 points · 298.15 to 978.15 K · no interpolation |
| <a name="obs-gc-mahtabi-s10"></a>`obs:gc-mahtabi-s10`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s9"></a>`obs:gc-mahtabi-s9`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lp-ded"></a>

### LP-DED

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-onuike19-lens-84"></a>`study:onuike19-lens-84`<br>[onuike19](https://pmc.ncbi.nlm.nih.gov/articles/PMC6675028/) | LP-DED · LENS control, treatment unspecified · 8 mm long cylinders. 3 mm diameter in shear and 4 mm in compression. | `shear_strength` nominal<br>`compressive_yield` nominal<br>`E_compression` nominal |

[↑ AM](#am) · [All materials](README.md)

## Conventional

[rolled (5)](#conventional-section-rolled) · [conventional (4)](#conventional-section-conventional) · [extruded (3)](#conventional-section-extruded) · [wrought (1)](#conventional-section-wrought)

<a name="conventional-section-rolled"></a>

### rolled

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-ellis05-84-plate"></a>`study:ellis05-84-plate`<br>[ellis05](https://ntrs.nasa.gov/api/citations/20050123582/downloads/20050123582.pdf) | rolled · As-rolled plate, control for weld tests · plate | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`reduction_of_area` nominal<br>`sigma_y` 811.15 K (0.2% offset)<br>`sigma_uts` 811.15 K |
| <a name="study-ellis12-84-foil-l"></a>`study:ellis12-84-foil-l`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | rolled · Sendzimir mill, 90% cold reduction · longitudinal · 58 µm foil | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`E` nominal<br>`sigma_y` 773.15 K (0.2% offset)<br>`sigma_uts` 773.15 K<br>`elongation` 773.15 K |
| <a name="study-ellis12-84-foil-lt"></a>`study:ellis12-84-foil-lt`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | rolled · Sendzimir mill, 90% cold reduction · long transverse · 58 µm foil | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`E` nominal<br>`sigma_y` 773.15 K (0.2% offset)<br>`sigma_uts` 773.15 K<br>`elongation` 773.15 K |
| <a name="study-ellis12-84-sheet-annealed"></a>`study:ellis12-84-sheet-annealed`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | **Fit** · rolled · as annealed, precise annealing schedule unresolved · sheet | [Tensile rate fit · RT](../../docs/mechanics.md#grcop-84-strain-rate-fits)<br>[Tensile rate fit · 400 °C](../../docs/mechanics.md#grcop-84-strain-rate-fits) |
| <a name="study-ellis12-84-sheet-cr47"></a>`study:ellis12-84-sheet-cr47`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | **Fit** · rolled · 47% cold rolled · sheet | [Tensile rate fit · RT](../../docs/mechanics.md#grcop-84-strain-rate-fits)<br>[Tensile rate fit · 400 °C](../../docs/mechanics.md#grcop-84-strain-rate-fits) |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-conventional"></a>

### conventional

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-ellis12-84-hip"></a>`study:ellis12-84-hip`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | **Fit** · conventional · Baseline −150 mesh, HIP compact · compact · Crucible Research (powder) | `sigma_y` 300.0–1073.0 K · polynomial (0.2% offset)<br>`sigma_uts` 300.0–1073.0 K · polynomial<br>`elongation` 300.0–1073.0 K · polynomial<br>`reduction_of_area` 300.0–1073.0 K · polynomial |
| <a name="obs-degroh07-84hip-ar"></a>`obs:degroh07-84hip-ar`<br>[degroh07](https://ntrs.nasa.gov/citations/20070017311) | conventional · HIP powder metallurgy, as received · HIP compact | `elongation` 298.15, 473.15, 673.15, 873.15, 1073.15 K |
| <a name="obs-degroh07-84hip-935"></a>`obs:degroh07-84hip-935`<br>[degroh07](https://ntrs.nasa.gov/citations/20070017311) | conventional · HIP powder metallurgy + simulated braze 935 °C · HIP compact | `elongation` 298.15, 473.15, 673.15, 873.15, 1073.15 K |
| <a name="study-ellis12-84-hip-935"></a>`study:ellis12-84-hip-935`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | **Fit** · conventional · Baseline −150 mesh, HIP compact · 935 °C simulated braze · compact · Crucible Research (powder) | `sigma_y` 300.0–1073.0 K · polynomial (0.2% offset)<br>`elongation` 300.0–1073.0 K · polynomial<br>`reduction_of_area` 300.0–1073.0 K · polynomial |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-extruded"></a>

### extruded

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-ellis12-84-extruded"></a>`study:ellis12-84-extruded`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) · [ellis00](https://ntrs.nasa.gov/api/citations/20000064095/downloads/20000064095.pdf) | **Fit** · extruded · Baseline −150 mesh, extruded bar · tensile axis parallel to extrusion, thermal orientation unspecified · 28 mm round bar · Crucible Research (powder) | `sigma_y` 20.15–1073.0 K · polynomial (0.2% offset)<br>`sigma_uts` 20.15–785.0 K · polynomial<br>`sigma_uts` 937.0–1073.0 K · polynomial<br>`elongation` 20.15–1073.0 K · polynomial<br>`reduction_of_area` 20.15–1073.0 K · polynomial<br>`k` 83.0–1173.0 K · ln_polynomial<br>`cp` 180.0–1173.0 K · polynomial<br>`diffusivity` 300.0–1173.0 K · polynomial<br>`electrical_resistivity` 83.0–473.0 K · polynomial<br>`eps_th` 70.0–1273.0 K · rebased_power |
| <a name="study-ellis12-84-extruded-935"></a>`study:ellis12-84-extruded-935`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | **Fit** · extruded · Baseline −150 mesh, extruded bar · 935 °C simulated braze · tensile axis parallel to extrusion, thermal orientation unspecified · 28 mm round bar · Crucible Research (powder) | `sigma_y` 20.15–1073.0 K · polynomial (0.2% offset)<br>`sigma_uts` 20.15–770.0 K · polynomial<br>`sigma_uts` 967.0–1073.0 K · polynomial<br>`elongation` 20.15–1073.0 K · polynomial<br>`reduction_of_area` 20.15–1073.0 K · polynomial |
| <a name="study-gradl-aiaa19-84-extruded"></a>`study:gradl-aiaa19-84-extruded`<br>[gradl-aiaa19](https://ntrs.nasa.gov/api/citations/20190030433/downloads/20190030433.pdf) | extruded · Extruded, treatment unreported · extrusion | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-wrought"></a>

### wrought

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-ellis12-84-tube"></a>`study:ellis12-84-tube`<br>[ellis12](https://ntrs.nasa.gov/api/citations/20120008551/downloads/20120008551.pdf) | wrought · Production tubing, final heat treatment unspecified · axial · 9.5 mm OD, 1.0 mm wall, nominal · LeFiell Manufacturing | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`E` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

## Other

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="table-chen-84"></a>`table:chen-84`<br>[chen-84](https://doi.org/10.1016/j.mtcomm.2023.106665) | **Calculated** · calculated · Alloy composition mixture rule | `cp` 298.15–973.15 K · linear |
| <a name="table-snp-84"></a>`table:snp-84`<br>[snp-84 (cp)](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=236) · [snp-84 (k)](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=230) · [snp-84 (rho)](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=228) · [snp-84 (electrical_resistivity)](https://ntrs.nasa.gov/api/citations/20240004217/downloads/SNP-HDBK-0008_SNP-Material-Handbook.pdf#page=238) | **Fit** · unspecified · Handbook fit at 100% theoretical density, product and treatment unresolved | `cp` 293–1173 K · handbook<br>`k` 80–1173 K · handbook<br>`rho` 70–1273 K · handbook<br>`electrical_resistivity` 20–500 K · handbook · split at 150.0 K |

[Full process parameters, uncertainty and dataset hashes](../profiles.json) · [Source notices](../../NOTICE.md)
