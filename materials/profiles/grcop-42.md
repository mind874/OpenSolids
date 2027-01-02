[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# GRCop-42

95 distinct conditions. Copy an ID into `osl.get(id)` or filter with `osl.conditions('GRCop-42')`. Nominal values have no temperature. Directions are listed when reported.

[AM · 93](#am) · [Conventional · 1](#conventional) · [Other · 1](#other)

![Selected GRCop-42 conditions](../../docs/assets/plots/grcop-42-gap.svg)

[Plot inputs](../../docs/assets/tables/grcop-42-gap.csv) · [Plot gallery](../../examples/plots.md)

[Yield vs. temperature](../../examples/plots.md#grcop-yield-strength) · [Fatigue tests](../../examples/plots.md#grcop-fatigue-tests) · [Build variation](../../examples/plots.md#grcop-build-variation)

## AM

[LPBF · HIP (39)](#am-section-lpbf-hip) · [LPBF · HIP unconfirmed (7)](#am-section-lpbf-hip-unconfirmed) · [LPBF · thermally cycled (4)](#am-section-lpbf-thermally-cycled) · [LPBF · unspecified (32)](#am-section-lpbf-unspecified) · [LPBF · other conditions (7)](#am-section-lpbf-other-conditions) · [DED (2)](#am-section-ded) · [LP-DED (2)](#am-section-lp-ded)

<a name="am-section-lpbf-hip"></a>

### LPBF · HIP

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-tm-lpbf-42-6"></a>`obs:tm-lpbf-42-6`<br>[tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) | LPBF · HIP · disks from feature build plate | `diffusivity` 298.15–973.15 K · linear |
| <a name="obs-tm-lpbf-42-7"></a>`obs:tm-lpbf-42-7`<br>[tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) | LPBF · HIP · disks from feature build plate | `diffusivity` 298.15–973.15 K · linear |
| <a name="obs-tm-lpbf-42-8"></a>`obs:tm-lpbf-42-8`<br>[tm-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-gr3_lrg.jpg) | LPBF · HIP · disks from feature build plate | `diffusivity` 298.15–973.15 K · linear |
| <a name="study-demeneghi24-42-lcf-0p7"></a>`study:demeneghi24-42-lcf-0p7`<br>[demeneghi24](https://ntrs.nasa.gov/api/citations/20240002513/downloads/LCF%20GRCop-42_TMS2024-Gabriel%20Demeneghi_final.pdf) | LPBF · Vertical LPBF followed by HIP, cycle unspecified · vertical · surface polishing described on slide 6, exact specimen group unresolved · axial LCF coupon | `fatigue_cycles` 6 points · 78.15 to 1073.15 K · no interpolation |
| <a name="study-demeneghi24-42-lcf-1p0"></a>`study:demeneghi24-42-lcf-1p0`<br>[demeneghi24](https://ntrs.nasa.gov/api/citations/20240002513/downloads/LCF%20GRCop-42_TMS2024-Gabriel%20Demeneghi_final.pdf) | LPBF · Vertical LPBF followed by HIP, cycle unspecified · vertical · surface polishing described on slide 6, exact specimen group unresolved · axial LCF coupon | `fatigue_cycles` 6 points · 78.15 to 1073.15 K · no interpolation |
| <a name="study-demeneghi24-42-lcf-2p0"></a>`study:demeneghi24-42-lcf-2p0`<br>[demeneghi24](https://ntrs.nasa.gov/api/citations/20240002513/downloads/LCF%20GRCop-42_TMS2024-Gabriel%20Demeneghi_final.pdf) | LPBF · Vertical LPBF followed by HIP, cycle unspecified · vertical · surface polishing described on slide 6, exact specimen group unresolved · axial LCF coupon | `fatigue_cycles` 6 points · 78.15 to 1073.15 K · no interpolation |
| <a name="study-gradl-aiaa19-42-m2"></a>`study:gradl-aiaa19-42-m2`<br>[gradl-aiaa19](https://ntrs.nasa.gov/api/citations/20190030433/downloads/20190030433.pdf) | LPBF · SLM + HIP, cycle unspecified · round tensile bar | `sigma_uts` 294.2611111111111 K<br>`sigma_y` 294.2611111111111 K<br>`elongation` 294.2611111111111 K |
| <a name="study-gradl-aiaa19-42-m400"></a>`study:gradl-aiaa19-42-m400`<br>[gradl-aiaa19](https://ntrs.nasa.gov/api/citations/20190030433/downloads/20190030433.pdf) | LPBF · SLM + HIP, cycle unspecified · round tensile bar | `sigma_uts` 294.2611111111111 K<br>`sigma_y` 294.2611111111111 K<br>`elongation` 294.2611111111111 K |
| <a name="study-velo3d-42-carpenter-thermal"></a>`study:velo3d-42-carpenter-thermal`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · After HIP, Carpenter CT-GRCop42-AAAA, thermal samples · test specimen · Velo3D | `k` 298.15, 533.15, 810.95 K |
| <a name="study-velo3d-42-kbm-thermal"></a>`study:velo3d-42-kbm-thermal`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · After HIP, KBM GRCU42015063ROC, thermal samples · test specimen · Velo3D | `k` 298.15, 533.15, 813.15 K |
| <a name="study-velo3d-42-n30-thermal"></a>`study:velo3d-42-n30-thermal`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · After HIP, Praxair TruForm CU42-N30, thermal samples · test specimen · Velo3D | `k` 298.15, 533.15, 810.95 K |
| <a name="study-cooper18-42-e-1"></a>`study:cooper18-42-e-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-e-2"></a>`study:cooper18-42-e-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-n-1"></a>`study:cooper18-42-n-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-n-2"></a>`study:cooper18-42-n-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-ne1-1"></a>`study:cooper18-42-ne1-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-ne1-2"></a>`study:cooper18-42-ne1-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-ne2-1"></a>`study:cooper18-42-ne2-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-ne2-2"></a>`study:cooper18-42-ne2-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-nw1-2"></a>`study:cooper18-42-nw1-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-nw2-1"></a>`study:cooper18-42-nw2-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-nw2-2"></a>`study:cooper18-42-nw2-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-o"></a>`study:cooper18-42-o`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-s-1"></a>`study:cooper18-42-s-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-s-2"></a>`study:cooper18-42-s-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-se1-1"></a>`study:cooper18-42-se1-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-se1-2"></a>`study:cooper18-42-se1-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-se2-1"></a>`study:cooper18-42-se2-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>Observations · elongation<br>1 held |
| <a name="study-cooper18-42-se2-2"></a>`study:cooper18-42-se2-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-sw1-1"></a>`study:cooper18-42-sw1-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-sw1-2"></a>`study:cooper18-42-sw1-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-sw2-1"></a>`study:cooper18-42-sw2-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-sw2-2"></a>`study:cooper18-42-sw2-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-w-1"></a>`study:cooper18-42-w-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-cooper18-42-w-2"></a>`study:cooper18-42-w-2`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · MSFC HIP cycle used for GRCop-84, details unspecified · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-velo3d-42-carpenter-tensile"></a>`study:velo3d-42-carpenter-tensile`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · After HIP, Carpenter CT-GRCop42-AAAA, tensile samples · vertical · surface machined · round bar · Velo3D | `sigma_uts` nominal<br>`sigma_y` nominal (0.2% offset)<br>`elongation` nominal |
| <a name="study-velo3d-42-kbm-tensile"></a>`study:velo3d-42-kbm-tensile`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · After HIP, KBM GRCU42015063ROC, tensile samples · vertical · surface machined · round bar · Velo3D | `sigma_uts` nominal<br>`sigma_y` nominal (0.2% offset)<br>`elongation` nominal |
| <a name="study-velo3d-42-n30-tensile"></a>`study:velo3d-42-n30-tensile`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · After HIP, Praxair TruForm CU42-N30, tensile samples · vertical · surface machined · round bar · Velo3D | `sigma_uts` nominal<br>`sigma_y` nominal (0.2% offset)<br>`elongation` nominal |
| <a name="study-velo3d-42-p55-tensile"></a>`study:velo3d-42-p55-tensile`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · After HIP, Praxair TruForm CU42-P55, tensile samples · vertical · surface machined · round bar · Velo3D | `sigma_uts` nominal<br>`sigma_y` nominal (0.2% offset)<br>`elongation` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-hip-unconfirmed"></a>

### LPBF · HIP unconfirmed

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="ref-grcop-42-1-lpbf-bhandari"></a>`ref:grcop-42-1-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="ref-grcop-42-2-lpbf-bhandari"></a>`ref:grcop-42-2-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="ref-grcop-42-3-lpbf-bhandari"></a>`ref:grcop-42-3-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="ref-grcop-42-4-lpbf-bhandari"></a>`ref:grcop-42-4-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="ref-grcop-42-5-lpbf-bhandari"></a>`ref:grcop-42-5-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="ref-grcop-42-6-lpbf-bhandari"></a>`ref:grcop-42-6-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |
| <a name="ref-grcop-42-7-lpbf-bhandari"></a>`ref:grcop-42-7-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · HIP per general family procedure, individual treatment unconfirmed · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–973.15 K · linear |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-thermally-cycled"></a>

### LPBF · thermally cycled

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-sx-42-1"></a>`obs:sx-42-1`<br>[sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF · thermally cycled, prior treatment unknown · feature build plate coupon | `alpha_mean` 373.15–1123.15 K · linear<br>`eps_th` 373.15–1123.15 K · secant<br>Observations · alpha<br>16 held |
| <a name="obs-sx-42-4"></a>`obs:sx-42-4`<br>[sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF · thermally cycled, prior treatment unknown · feature build plate coupon | `alpha_mean` 373.15–1123.15 K · linear<br>`eps_th` 373.15–1123.15 K · secant<br>Observations · alpha<br>16 held |
| <a name="obs-sx-42-5"></a>`obs:sx-42-5`<br>[sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF · thermally cycled, prior treatment unknown · feature build plate coupon | `alpha_mean` 373.15–1123.15 K · linear<br>`eps_th` 373.15–1123.15 K · secant<br>Observations · alpha<br>16 held |
| <a name="obs-sx-42-7"></a>`obs:sx-42-7`<br>[sx-chen](https://ars.els-cdn.com/content/image/1-s2.0-S2352492823013569-mmc1.docx) | LPBF · thermally cycled, prior treatment unknown · feature build plate coupon | `alpha_mean` 373.15–1123.15 K · linear<br>`eps_th` 373.15–1123.15 K · secant<br>Observations · alpha<br>16 held |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-unspecified"></a>

### LPBF · unspecified

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-gradl-iac19-42-tensile"></a>`study:gradl-iac19-42-tensile`<br>[gradl-iac19](https://ntrs.nasa.gov/api/citations/20190033311/downloads/20190033311.pdf) | LPBF · SLM, heat treatment and HIP status unresolved · tensile specimens | `sigma_uts` 293.15, 473.15, 673.15, 873.15, 1073.15 K<br>`sigma_y` 293.15, 473.15, 673.15, 873.15, 1073.15 K (0.2% offset)<br>`elongation` 293.15, 473.15, 673.15, 873.15, 1073.15 K<br>`reduction_of_area` 293.15, 473.15, 673.15, 873.15, 1073.15 K |
| <a name="study-gradl-iac19-42-thermal"></a>`study:gradl-iac19-42-thermal`<br>[gradl-iac19](https://ntrs.nasa.gov/api/citations/20190033311/downloads/20190033311.pdf) | LPBF · SLM, heat treatment and HIP status unresolved · thermal specimens | `k` 8 points · 298.15 to 978.15 K · no interpolation |
| <a name="obs-gc-mahtabi-s1"></a>`obs:gc-mahtabi-s1`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s2"></a>`obs:gc-mahtabi-s2`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s3"></a>`obs:gc-mahtabi-s3`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s4"></a>`obs:gc-mahtabi-s4`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s5"></a>`obs:gc-mahtabi-s5`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s6"></a>`obs:gc-mahtabi-s6`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s7"></a>`obs:gc-mahtabi-s7`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s8"></a>`obs:gc-mahtabi-s8`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LPBF · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 5.10 × 1.30 × 2.26 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="study-barnes22-42-lcf-1"></a>`study:barnes22-42-lcf-1`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-2"></a>`study:barnes22-42-lcf-2`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-3"></a>`study:barnes22-42-lcf-3`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-4"></a>`study:barnes22-42-lcf-4`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-5"></a>`study:barnes22-42-lcf-5`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-6"></a>`study:barnes22-42-lcf-6`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-7"></a>`study:barnes22-42-lcf-7`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-8"></a>`study:barnes22-42-lcf-8`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-lcf-9"></a>`study:barnes22-42-lcf-9`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · LCF specimen | `fatigue_cycles` nominal |
| <a name="study-barnes22-42-tension-1"></a>`study:barnes22-42-tension-1`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-10"></a>`study:barnes22-42-tension-10`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-11"></a>`study:barnes22-42-tension-11`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-12"></a>`study:barnes22-42-tension-12`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-2"></a>`study:barnes22-42-tension-2`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-3"></a>`study:barnes22-42-tension-3`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-4"></a>`study:barnes22-42-tension-4`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-5"></a>`study:barnes22-42-tension-5`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-6"></a>`study:barnes22-42-tension-6`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-7"></a>`study:barnes22-42-tension-7`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-8"></a>`study:barnes22-42-tension-8`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="study-barnes22-42-tension-9"></a>`study:barnes22-42-tension-9`<br>[barnes22](https://ntrs.nasa.gov/api/citations/20220008611/downloads/MPFR-22-008%20GRCop-42%20Recycling%20Study.pdf) | LPBF · SLM, treatment unreported · surface machined · machined tensile coupon | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |
| <a name="table-velo3d-42"></a>`table:velo3d-42`<br>[velo3d-42](https://velo3d.com/wp-content/uploads/2024/04/Velo3D-GRCop-42-Material-Datasheet.pdf) | **Typical** · LPBF · Sapphire system, 50 µm layers · Velo3D | `rho` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-other-conditions"></a>

### LPBF · other conditions

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="ref-grcop-42-lpbf-ht-elastic"></a>`ref:grcop-42-lpbf-ht-elastic`<br>[curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) | LPBF · 700 °C, 30 min in air, furnace cooled · vertical · surface as-built · Type A flat, 10 × 5 mm · M4P (feedstock) | `E` 123.15–298.15 K · linear<br>`nu` 123.15–298.15 K · linear |
| <a name="ref-grcop-42-lpbf-ht-k"></a>`ref:grcop-42-lpbf-ht-k`<br>[curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) | LPBF · 700 °C, 30 min in air, furnace cooled · vertical · surface polished sides · Type C strip, 5 × 3 mm · M4P (feedstock) | `k` 40.0–200.0 K · linear |
| <a name="ref-grcop-42-lpbf-ht-tensile"></a>`ref:grcop-42-lpbf-ht-tensile`<br>[curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) | LPBF · 700 °C, 30 min in air, furnace cooled · vertical · surface as-built, Ra 15–20 µm · Type B round, diameter 6 mm · M4P (feedstock) | `sigma_uts` 173.15, 223.15, 298.15 K<br>`sigma_y` 173.15, 223.15, 298.15 K |
| <a name="ref-grcop-42-lpbf-ab-elastic"></a>`ref:grcop-42-lpbf-ab-elastic`<br>[curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) | LPBF · as-built · vertical · surface as-built · Type A flat, 10 × 5 mm · M4P (feedstock) | `E` 123.15–298.15 K · linear<br>`nu` 123.15–298.15 K · linear |
| <a name="ref-grcop-42-lpbf-ab-k"></a>`ref:grcop-42-lpbf-ab-k`<br>[curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) | LPBF · as-built · vertical · surface polished sides · Type C strip, 5 × 3 mm · M4P (feedstock) | `k` 40.0–200.0 K · linear |
| <a name="ref-grcop-42-lpbf-ab-tensile"></a>`ref:grcop-42-lpbf-ab-tensile`<br>[curated-public-src:gc-cortis](https://doi.org/10.3390/met15060604) | LPBF · as-built · vertical · surface as-built, Ra 15–20 µm · Type B round, diameter 6 mm · M4P (feedstock) | `sigma_uts` 173.15, 223.15, 298.15 K<br>`sigma_y` 173.15, 223.15, 298.15 K |
| <a name="study-cooper18-42-nw1-1"></a>`study:cooper18-42-nw1-1`<br>[cooper18](https://ntrs.nasa.gov/api/citations/20190001243/downloads/20190001243.pdf) | LPBF · Accidentally omitted from HIP, remaining thermal history unresolved · vertical · surface machined · 13 × 100 mm cylinder, 6.35 mm tensile gauge diameter after machining | `sigma_uts` nominal<br>`elongation` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-ded"></a>

### DED

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-landes20-42-x"></a>`study:landes20-42-x`<br>[landes20](https://ntrs.nasa.gov/api/citations/20205008272/downloads/Investigation%20of%20AM%20GR-Cop%2042%20Alloy-REVISED2.pdf) | DED · Batch 2, blown powder, HIP cycle unspecified · longitudinal, layers parallel to x per §3.1 · surface lightly sanded · flat tensile coupon, 37 × 6 mm reduced section per Fig. 5 | `sigma_uts` nominal<br>`E` nominal |
| <a name="study-landes20-42-z"></a>`study:landes20-42-z`<br>[landes20](https://ntrs.nasa.gov/api/citations/20205008272/downloads/Investigation%20of%20AM%20GR-Cop%2042%20Alloy-REVISED2.pdf) | DED · Batch 2, blown powder, HIP cycle unspecified · lateral, layers parallel to z per §3.1 · surface lightly sanded · flat tensile coupon, 37 × 6 mm reduced section per Fig. 5 | `sigma_uts` nominal<br>`E` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lp-ded"></a>

### LP-DED

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-gc-mahtabi-s11"></a>`obs:gc-mahtabi-s11`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LP-DED · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 7.62 × 2.54 × 1.60 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |
| <a name="obs-gc-mahtabi-s12"></a>`obs:gc-mahtabi-s12`<br>[gc-mahtabi](https://pmc-oa-opendata.s3.amazonaws.com/PMC12647194.1/PMC12647194.1.pdf) | LP-DED · unknown · upward, parallel to build (Fig. 2) · machined flat dogbone, reduced section 7.62 × 2.54 × 1.60 mm | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal<br>Observations · strain_hardening_exponent |

[↑ AM](#am) · [All materials](README.md)

## Conventional

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-gradl-aiaa19-42-extruded"></a>`study:gradl-aiaa19-42-extruded`<br>[gradl-aiaa19](https://ntrs.nasa.gov/api/citations/20190030433/downloads/20190030433.pdf) | extruded · Extruded, treatment unreported · extrusion | `sigma_uts` nominal<br>`sigma_y` nominal<br>`elongation` nominal |

## Other

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="table-chen-42"></a>`table:chen-42`<br>[chen-42](https://doi.org/10.1016/j.mtcomm.2023.106665) | **Calculated** · calculated · Alloy composition mixture rule | `cp` 298.15–973.15 K · linear |

[Full process parameters, uncertainty and dataset hashes](../profiles.json) · [Source notices](../../NOTICE.md)
