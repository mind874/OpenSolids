[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# CuCrZr

129 distinct conditions. Copy an ID into `osl.get(id)` or filter with `osl.conditions('CuCrZr')`. Nominal values have no temperature. Directions are listed when reported.

[AM · 43](#am) · [Conventional · 74](#conventional) · [Other · 12](#other)

![Selected CuCrZr conditions](../../docs/assets/plots/cucrzr-lpbf-cold.svg)

[Plot inputs](../../docs/assets/tables/cucrzr-lpbf-cold.csv) · [Plot gallery](../../examples/plots.md)

## AM

[LPBF · as built (11)](#am-section-lpbf-as-built) · [LPBF · direct aged (18)](#am-section-lpbf-direct-aged) · [LPBF · solution aged (9)](#am-section-lpbf-solution-aged) · [LPBF · other conditions (5)](#am-section-lpbf-other-conditions)

<a name="am-section-lpbf-as-built"></a>

### LPBF · as built

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-lt-cucrzr-lpbf-ab"></a>`obs:lt-cucrzr-lpbf-ab`<br>[lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf) | LPBF · As built · Pin-loaded tensile bar, 25 mm gauge, 6 × 3 mm section &#124; 25 × 25 × 50 mm thermal block | `sigma_uts` 77 K<br>`sigma_y` 77 K<br>`k` 20–90 K · linear |
| <a name="ref-cucrzr-lpbf-ab-zheng"></a>`ref:cucrzr-lpbf-ab-zheng`<br>[curated-public-src:lc-zheng](https://doi.org/10.3390/coatings16060705) | LPBF · as-built · 10 × 10 × 3 mm | `k` 298.15 K |
| <a name="study-biffi24-cucrzr-ab-h"></a>`study:biffi24-cucrzr-ab-h`<br>[biffi24](https://d-nb.info/1330136861/34) | LPBF · as-built at start of test · H as plotted in Fig. 7b, physical direction unresolved · surface graphite coated · 12.7 mm disc, approximately 2.5 mm thick | `k` 7 points · 298.15 to 573.15 K · no interpolation |
| <a name="study-biffi24-cucrzr-ab-v"></a>`study:biffi24-cucrzr-ab-v`<br>[biffi24](https://d-nb.info/1330136861/34) | LPBF · as-built at start of test · V as plotted in Fig. 7b, physical direction unresolved · surface graphite coated · 12.7 mm disc, approximately 2.5 mm thick | `k` 7 points · 298.15 to 573.15 K · no interpolation |
| <a name="obs-lc-biffi-ab"></a>`obs:lc-biffi-ab`<br>[lc-biffi](https://d-nb.info/1330136861/34) | LPBF · as-built · XY · dogbone, 70 mm total length and 1.5 mm thick, Fig. 3 | `elongation` nominal<br>`sigma_y` nominal<br>Observations · sigma_uts<br>1 held |
| <a name="obs-lc-candela-0h"></a>`obs:lc-candela-0h`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · as-built · horizontal · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_y` nominal<br>Observations · sigma_uts<br>1 held |
| <a name="obs-lc-candela-0h-k"></a>`obs:lc-candela-0h-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · as-built · horizontal · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-candela-0v"></a>`obs:lc-candela-0v`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · as-built · vertical · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_y` nominal<br>Observations · sigma_uts<br>1 held |
| <a name="obs-lc-candela-0v-k"></a>`obs:lc-candela-0v-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · as-built · vertical · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-zheng-ab"></a>`obs:lc-zheng-ab`<br>[lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) | LPBF · as-built · horizontal XY · machined tensile bar 60 × 3 mm, gauge 20 × 5 mm | `sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="study-aconity20-cucrzr-ab"></a>`study:aconity20-cucrzr-ab`<br>[aconity20](https://aconity3d.com/documents/materials/Data%20Sheet_CuCr1Zr_0320.pdf) | **Typical** · LPBF · as built · Aconity3D | `sigma_uts` nominal<br>`sigma_y` nominal (0.2% offset)<br>`elongation` nominal<br>`E_unspecified` nominal<br>`vickers_hardness` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-direct-aged"></a>

### LPBF · direct aged

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-lc-xie-hot"></a>`obs:lc-xie-hot`<br>[lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) | LPBF · direct age 500 °C for 1 h, furnace cool under nitrogen · XOY plane · machined tensile bar, 5 mm diameter and 10 mm gauge | `elongation` 373.15, 573.15, 773.15, 873.15 K<br>`sigma_uts` 373.15, 573.15, 773.15 K<br>`sigma_y` 373.15, 573.15, 773.15, 873.15 K<br>4 held |
| <a name="obs-lc-xie-rt"></a>`obs:lc-xie-rt`<br>[lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) | LPBF · direct age 500 °C for 1 h, furnace cool under nitrogen · XOY plane · EDM tensile bar | `elongation` 298.15 K<br>`sigma_y` 298.15 K<br>Observations · sigma_uts<br>1 held |
| <a name="obs-lc-xie-thermal"></a>`obs:lc-xie-thermal`<br>[lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) | LPBF · direct age 500 °C for 1 h, furnace cool under nitrogen · XOY plane · LFA disc, 12.7 × 2.5 mm and 23 mg DSC sample | `cp` 373.15–1173.15 K · linear<br>`diffusivity` 298.15–1173.15 K · linear<br>`k` 573.15, 773.15, 973.15, 1173.15 K<br>2 held |
| <a name="obs-lt-cucrzr-lpbf-da"></a>`obs:lt-cucrzr-lpbf-da`<br>[lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf) | LPBF · Direct aged at 500 °C for 120 min · Pin-loaded tensile bar, 25 mm gauge, 6 × 3 mm section &#124; 25 × 25 × 50 mm thermal block | `sigma_uts` 77 K<br>`sigma_y` 77 K<br>`k` 8–293 K · linear |
| <a name="ref-cucrzr-lpbf-dat-zheng"></a>`ref:cucrzr-lpbf-dat-zheng`<br>[curated-public-src:lc-zheng](https://doi.org/10.3390/coatings16060705) | LPBF · direct age 490 °C for 60 min, air cooled · 10 × 10 × 3 mm | `k` 298.15 K |
| <a name="obs-lc-candela-1h"></a>`obs:lc-candela-1h`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 1 h in nitrogen, oven cooling, 150 °C/h heating and cooling · horizontal · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="obs-lc-candela-1h-k"></a>`obs:lc-candela-1h-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 1 h in nitrogen, oven cooling, 150 °C/h heating and cooling · horizontal · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-candela-1v"></a>`obs:lc-candela-1v`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 1 h in nitrogen, oven cooling, 150 °C/h heating and cooling · vertical · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="obs-lc-candela-1v-k"></a>`obs:lc-candela-1v-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 1 h in nitrogen, oven cooling, 150 °C/h heating and cooling · vertical · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-candela-3h"></a>`obs:lc-candela-3h`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 3 h in nitrogen, oven cooling, 150 °C/h heating and cooling · horizontal · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="obs-lc-candela-3h-k"></a>`obs:lc-candela-3h-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 3 h in nitrogen, oven cooling, 150 °C/h heating and cooling · horizontal · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-candela-3v"></a>`obs:lc-candela-3v`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 3 h in nitrogen, oven cooling, 150 °C/h heating and cooling · vertical · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="obs-lc-candela-3v-k"></a>`obs:lc-candela-3v-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 3 h in nitrogen, oven cooling, 150 °C/h heating and cooling · vertical · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-candela-6h"></a>`obs:lc-candela-6h`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 6 h in nitrogen, oven cooling, 150 °C/h heating and cooling · horizontal · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="obs-lc-candela-6h-k"></a>`obs:lc-candela-6h-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 6 h in nitrogen, oven cooling, 150 °C/h heating and cooling · horizontal · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-candela-6v"></a>`obs:lc-candela-6v`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 6 h in nitrogen, oven cooling, 150 °C/h heating and cooling · vertical · tensile bar, Fig. 3 | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="obs-lc-candela-6v-k"></a>`obs:lc-candela-6v-k`<br>[lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) | LPBF · direct age 550 °C for 6 h in nitrogen, oven cooling, 150 °C/h heating and cooling · vertical · cylindrical sample, 1 cm² cross section | `k` nominal |
| <a name="obs-lc-zheng-dat"></a>`obs:lc-zheng-dat`<br>[lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) | LPBF · direct age 490 °C for 60 min, air cooled · horizontal XY · machined tensile bar 60 × 3 mm, gauge 20 × 5 mm | `elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-solution-aged"></a>

### LPBF · solution aged

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-lt-cucrzr-lpbf-saa"></a>`obs:lt-cucrzr-lpbf-saa`<br>[lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf) | LPBF · Solution annealed at 950 °C for 30 min then aged at 500 °C for 120 min · Pin-loaded tensile bar, 25 mm gauge, 6 × 3 mm section &#124; 25 × 25 × 50 mm thermal block | `sigma_uts` 77 K<br>`sigma_y` 77 K<br>`k` 20–90 K · linear |
| <a name="ref-cucrzr-lpbf-sat-zheng"></a>`ref:cucrzr-lpbf-sat-zheng`<br>[curated-public-src:lc-zheng](https://doi.org/10.3390/coatings16060705) | LPBF · 980 °C for 30 min, water quenched, aged 490 °C for 60 min, air cooled · 10 × 10 × 3 mm | `k` 298.15 K |
| <a name="study-biffi24-cucrzr-ht-h"></a>`study:biffi24-cucrzr-ht-h`<br>[biffi24](https://d-nb.info/1330136861/34) | LPBF · solution 1000 °C 1 h, water quench, age 580 °C 5 h, air cool · H as plotted in Fig. 7b, physical direction unresolved · surface graphite coated · 12.7 mm disc, approximately 2.5 mm thick | `k` 298.15–573.15 K · linear |
| <a name="study-biffi24-cucrzr-ht-v"></a>`study:biffi24-cucrzr-ht-v`<br>[biffi24](https://d-nb.info/1330136861/34) | LPBF · solution 1000 °C 1 h, water quench, age 580 °C 5 h, air cool · V as plotted in Fig. 7b, physical direction unresolved · surface graphite coated · 12.7 mm disc, approximately 2.5 mm thick | `k` 298.15–573.15 K · linear |
| <a name="obs-lc-biffi-ht"></a>`obs:lc-biffi-ht`<br>[lc-biffi](https://d-nb.info/1330136861/34) | LPBF · 1000 °C for 1 h, water quenched, then 580 °C for 5 h, air cooled · XY · dogbone, 70 mm total length and 1.5 mm thick, Fig. 3 | `elongation` nominal<br>`sigma_y` nominal<br>Observations · sigma_uts<br>1 held |
| <a name="obs-lc-zheng-sat"></a>`obs:lc-zheng-sat`<br>[lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) | LPBF · 980 °C for 30 min, water quenched, aged 490 °C for 60 min, air cooled · horizontal XY · machined tensile bar 60 × 3 mm, gauge 20 × 5 mm | `elongation` nominal<br>`sigma_uts` nominal |
| <a name="study-pepato23-cucrzr-ir-h"></a>`study:pepato23-cucrzr-ir-h`<br>[pepato23](https://proceedings.jacow.org/ipac2023/pdf/TUPM018.pdf) | LPBF · solution treated and aged · horizontal · cylinder and cylindrical dog bone | `k` nominal<br>`sigma_y` nominal<br>`sigma_uts` nominal<br>`E_unspecified` nominal |
| <a name="study-pepato23-cucrzr-ir-porosity"></a>`study:pepato23-cucrzr-ir-porosity`<br>[pepato23](https://proceedings.jacow.org/ipac2023/pdf/TUPM018.pdf) | LPBF · solution treated and aged · porosity coupon | `porosity` nominal |
| <a name="study-pepato23-cucrzr-ir-v"></a>`study:pepato23-cucrzr-ir-v`<br>[pepato23](https://proceedings.jacow.org/ipac2023/pdf/TUPM018.pdf) | LPBF · solution treated and aged · vertical · cylinder and cylindrical dog bone | `k` nominal<br>`sigma_y` nominal<br>`sigma_uts` nominal<br>`E_unspecified` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-other-conditions"></a>

### LPBF · other conditions

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-lt-cucrzr-lpbf-sa"></a>`obs:lt-cucrzr-lpbf-sa`<br>[lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf) | LPBF · Solution annealed at 950 °C for 30 min · Pin-loaded tensile bar, 25 mm gauge, 6 × 3 mm section &#124; 25 × 25 × 50 mm thermal block | `sigma_uts` 77 K<br>`sigma_y` 77 K<br>`k` 20–90 K · linear |
| <a name="ref-cucrzr-lpbf-bhandari"></a>`ref:cucrzr-lpbf-bhandari`<br>[curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160) | LPBF · solution 1000 °C 9 h, cooling unspecified · surface 600-mesh SiC ground, graphite-coated · 12.55 mm diameter × 2.5 mm wire EDM disks per method | `k` 298.15–1273.15 K · linear |
| <a name="ref-cucrzr-lpbf-st-zheng"></a>`ref:cucrzr-lpbf-st-zheng`<br>[curated-public-src:lc-zheng](https://doi.org/10.3390/coatings16060705) | LPBF · 980 °C for 30 min, water quenched · 10 × 10 × 3 mm | `k` 298.15 K |
| <a name="study-aconity20-cucrzr-ht"></a>`study:aconity20-cucrzr-ht`<br>[aconity20](https://aconity3d.com/documents/materials/Data%20Sheet_CuCr1Zr_0320.pdf) | **Typical** · LPBF · heat treated · Aconity3D | `sigma_uts` nominal<br>`sigma_y` nominal (0.2% offset)<br>`elongation` nominal<br>`E_unspecified` nominal<br>`vickers_hardness` nominal |
| <a name="obs-lc-zheng-st"></a>`obs:lc-zheng-st`<br>[lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) | LPBF · 980 °C for 30 min, water quenched · horizontal XY · machined tensile bar 60 × 3 mm, gauge 20 × 5 mm | `elongation` nominal<br>`sigma_uts` nominal |

[↑ AM](#am) · [All materials](README.md)

## Conventional

[rolled · HIP (4)](#conventional-section-rolled-hip) · [rolled · HIP exposed (39)](#conventional-section-rolled-hip-exposed) · [rolled · thermal exposure (4)](#conventional-section-rolled-thermal-exposure) · [rolled · other conditions (4)](#conventional-section-rolled-other-conditions) · [wrought · cold worked (6)](#conventional-section-wrought-cold-worked) · [wrought · other conditions (6)](#conventional-section-wrought-other-conditions) · [forged (6)](#conventional-section-forged) · [extruded (3)](#conventional-section-extruded) · [Stock product (2)](#conventional-section-stock-product)

<a name="conventional-section-rolled-hip"></a>

### rolled · HIP

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-zhang26-cucrzr-hip-all-inner"></a>`study:zhang26-cucrzr-hip-all-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, before heat flux exposure, Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-hip-all-medial"></a>`study:zhang26-cucrzr-hip-all-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, before heat flux exposure, Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-hip-all-outer"></a>`study:zhang26-cucrzr-hip-all-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, before heat flux exposure, Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-hip-top-tensile"></a>`study:zhang26-cucrzr-hip-top-tensile`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, before heat flux exposure, Top tensile specimen · monoblock tube, 12 mm ID × 15 mm OD, Top tensile specimen | `sigma_y` nominal<br>`sigma_uts` nominal<br>`uniform_elongation` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-rolled-hip-exposed"></a>

### rolled · HIP exposed

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-zhang26-cucrzr-20-1000-bot-inner"></a>`study:zhang26-cucrzr-20-1000-bot-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Bot Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-bot-medial"></a>`study:zhang26-cucrzr-20-1000-bot-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Bot Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-bot-outer"></a>`study:zhang26-cucrzr-20-1000-bot-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Bot Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-mid-inner"></a>`study:zhang26-cucrzr-20-1000-mid-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Mid Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-mid-medial"></a>`study:zhang26-cucrzr-20-1000-mid-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Mid Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-mid-outer"></a>`study:zhang26-cucrzr-20-1000-mid-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Mid Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-top-inner"></a>`study:zhang26-cucrzr-20-1000-top-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Top Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-top-medial"></a>`study:zhang26-cucrzr-20-1000-top-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Top Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-top-outer"></a>`study:zhang26-cucrzr-20-1000-top-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Top Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-1000-top-tensile"></a>`study:zhang26-cucrzr-20-1000-top-tensile`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 1000 cycles, Top tensile specimen · monoblock tube, 12 mm ID × 15 mm OD, Top tensile specimen | `sigma_y` nominal<br>`sigma_uts` nominal<br>`uniform_elongation` nominal |
| <a name="study-zhang26-cucrzr-20-300-bot-inner"></a>`study:zhang26-cucrzr-20-300-bot-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Bot Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-bot-medial"></a>`study:zhang26-cucrzr-20-300-bot-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Bot Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-bot-outer"></a>`study:zhang26-cucrzr-20-300-bot-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Bot Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-mid-inner"></a>`study:zhang26-cucrzr-20-300-mid-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Mid Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-mid-medial"></a>`study:zhang26-cucrzr-20-300-mid-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Mid Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-mid-outer"></a>`study:zhang26-cucrzr-20-300-mid-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Mid Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-top-inner"></a>`study:zhang26-cucrzr-20-300-top-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Top Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-top-medial"></a>`study:zhang26-cucrzr-20-300-top-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Top Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-top-outer"></a>`study:zhang26-cucrzr-20-300-top-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Top Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-20-300-top-tensile"></a>`study:zhang26-cucrzr-20-300-top-tensile`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 20 MW/m² × 300 cycles, Top tensile specimen · monoblock tube, 12 mm ID × 15 mm OD, Top tensile specimen | `sigma_y` nominal<br>`sigma_uts` nominal<br>`uniform_elongation` nominal |
| <a name="study-zhang26-cucrzr-23-300-bot-inner"></a>`study:zhang26-cucrzr-23-300-bot-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Bot Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-bot-medial"></a>`study:zhang26-cucrzr-23-300-bot-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Bot Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-bot-outer"></a>`study:zhang26-cucrzr-23-300-bot-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Bot Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-mid-inner"></a>`study:zhang26-cucrzr-23-300-mid-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Mid Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-mid-medial"></a>`study:zhang26-cucrzr-23-300-mid-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Mid Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-mid-outer"></a>`study:zhang26-cucrzr-23-300-mid-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Mid Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-top-inner"></a>`study:zhang26-cucrzr-23-300-top-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Top Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-top-medial"></a>`study:zhang26-cucrzr-23-300-top-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Top Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-23-300-top-outer"></a>`study:zhang26-cucrzr-23-300-top-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 23 MW/m² × 300 cycles, Top Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-bot-inner"></a>`study:zhang26-cucrzr-25-300-bot-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Bot Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-bot-medial"></a>`study:zhang26-cucrzr-25-300-bot-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Bot Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-bot-outer"></a>`study:zhang26-cucrzr-25-300-bot-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Bot Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Bot Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-mid-inner"></a>`study:zhang26-cucrzr-25-300-mid-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Mid Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-mid-medial"></a>`study:zhang26-cucrzr-25-300-mid-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Mid Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-mid-outer"></a>`study:zhang26-cucrzr-25-300-mid-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Mid Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Mid Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-top-inner"></a>`study:zhang26-cucrzr-25-300-top-inner`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Top Inner · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Inner | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-top-medial"></a>`study:zhang26-cucrzr-25-300-top-medial`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Top Medial · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Medial | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-top-outer"></a>`study:zhang26-cucrzr-25-300-top-outer`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Top Outer · surface mechanically polished for indentation · monoblock tube, 12 mm ID × 15 mm OD, Top Outer | `vickers_hardness` nominal |
| <a name="study-zhang26-cucrzr-25-300-top-tensile"></a>`study:zhang26-cucrzr-25-300-top-tensile`<br>[zhang26](https://iopscience.iop.org/article/10.1088/1741-4326/ae9535) | rolled · HIP, 25 MW/m² × 300 cycles, Top tensile specimen · monoblock tube, 12 mm ID × 15 mm OD, Top tensile specimen | `sigma_y` nominal<br>`sigma_uts` nominal<br>`uniform_elongation` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-rolled-thermal-exposure"></a>

### rolled · thermal exposure

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-dlr19-cucrzr-1000k-10h"></a>`obs:dlr19-cucrzr-1000k-10h`<br>[dlr19-dic](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | rolled · Cold-worked Elbrodur N, 10 h prior exposure at 1000 K · surface three-layer PVD, alumina speckle pattern for DIC · hourglass coupon, 5.64 mm minimum diameter · KME | Observations · stress_true<br>[1 stress–strain test](../../docs/mechanics.md) |
| <a name="obs-dlr19-cucrzr-1000k-20h"></a>`obs:dlr19-cucrzr-1000k-20h`<br>[dlr19-dic](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | rolled · Cold-worked Elbrodur N, 20 h prior exposure at 1000 K · surface three-layer PVD, alumina speckle pattern for DIC · hourglass coupon, 5.64 mm minimum diameter · KME | Observations · stress_true<br>[1 stress–strain test](../../docs/mechanics.md) |
| <a name="obs-dlr19-cucrzr-800k-10h"></a>`obs:dlr19-cucrzr-800k-10h`<br>[dlr19-dic](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | rolled · Cold-worked Elbrodur N, 10 h prior exposure at 800 K · surface three-layer PVD, alumina speckle pattern for DIC · hourglass coupon, 5.64 mm minimum diameter · KME | Observations · stress_true<br>[1 stress–strain test](../../docs/mechanics.md) |
| <a name="obs-dlr19-cucrzr-800k-20h"></a>`obs:dlr19-cucrzr-800k-20h`<br>[dlr19-dic](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | rolled · Cold-worked Elbrodur N, 20 h prior exposure at 800 K · surface three-layer PVD, alumina speckle pattern for DIC · hourglass coupon, 5.64 mm minimum diameter · KME | Observations · stress_true<br>[1 stress–strain test](../../docs/mechanics.md) |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-rolled-other-conditions"></a>

### rolled · other conditions

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-thiede19-cucrzr-tmf"></a>`study:thiede19-cucrzr-tmf`<br>[thiede19](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | **Model** · rolled · Elbrodur N, cold-worked plate, published TMF model inputs · plate · KME | `k` 300.0–1000.0 K · linear<br>`cp` 300.0–1000.0 K · linear<br>`rho` 300.0–1000.0 K · linear<br>`alpha_mean` 300.0–1000.0 K · linear<br>`eps_th` 300.0–1000.0 K · secant<br>`E` 300.0–1000.0 K · linear<br>`nu` 300.0–1000.0 K · linear<br>`sigma_y_model` 300.0–1000.0 K · linear |
| <a name="study-tahtinen98-cucrzr-f"></a>`study:tahtinen98-cucrzr-f`<br>[tahtinen98](https://www.osti.gov/etdeweb/servlets/purl/348540) | rolled · F, hot-rolled plate, solution annealed and aged · TL · 40 mm plate · Outokumpu Oy | `sigma_y` 295.15, 473.15, 623.15 K (0.2% offset)<br>`sigma_uts` 295.15, 473.15, 623.15 K<br>`elongation` 295.15, 473.15, 623.15 K<br>`uniform_elongation` 295.15, 473.15, 623.15 K |
| <a name="obs-dlr19-cucrzr-1000k-0h"></a>`obs:dlr19-cucrzr-1000k-0h`<br>[dlr19-dic](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | rolled · Cold-worked Elbrodur N, 1000 K test, no prior ageing hold · surface three-layer PVD, alumina speckle pattern for DIC · hourglass coupon, 5.64 mm minimum diameter · KME | Observations · stress_true<br>[1 stress–strain test](../../docs/mechanics.md) |
| <a name="obs-dlr19-cucrzr-800k-0h"></a>`obs:dlr19-cucrzr-800k-0h`<br>[dlr19-dic](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | rolled · Cold-worked Elbrodur N, 800 K test, no prior ageing hold · surface three-layer PVD, alumina speckle pattern for DIC · hourglass coupon, 5.64 mm minimum diameter · KME | Observations · stress_true<br>[1 stress–strain test](../../docs/mechanics.md) |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-wrought-cold-worked"></a>

### wrought · cold worked

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-lt-cucrzr-cczl"></a>`obs:lt-cucrzr-cczl`<br>[lt-niu](https://public.magnet.fsu.edu/AToth/NSF%20publication%20access/2022/02%20Newly%20Entered%20Pubs%20February%202022/2022%20cited/2022_Cryogenic%20Temperature%20Properties.pdf#page=2) | wrought · Received age hardened, then cold drawn · Drawn wire, 6.7 × 11 mm cross section | `E` 77.0 K<br>`E` 295.0 K<br>`sigma_uts` 77.0 K<br>`sigma_uts` 295.0 K<br>`sigma_y` 77.0 K<br>`sigma_y` 295.0 K<br>`elongation` 77.0, 295.0 K<br>`electrical_conductivity` 77.0, 295.0 K |
| <a name="obs-lt-cucrzr-cczs"></a>`obs:lt-cucrzr-cczs`<br>[lt-niu](https://public.magnet.fsu.edu/AToth/NSF%20publication%20access/2022/02%20Newly%20Entered%20Pubs%20February%202022/2022%20cited/2022_Cryogenic%20Temperature%20Properties.pdf#page=2) | wrought · Solution treated at 1000 °C for 2 h and water quenched, drawn from an 8 mm bar, then aged at 425 °C for up to 4 h in Ar with 1% hydrogen · Drawn wire, 0.8 × 1.2 mm cross section | `E` 77.0 K<br>`E` 295.0 K<br>`sigma_uts` 77.0 K<br>`sigma_uts` 295.0 K<br>`sigma_y` 77.0 K<br>`sigma_y` 295.0 K<br>`elongation` 77.0, 295.0 K<br>`electrical_conductivity` 77.0, 295.0 K |
| <a name="obs-lt-cucrzr-cr20"></a>`obs:lt-cucrzr-cr20`<br>[lt-umezawa](https://iopscience.iop.org/article/10.1088/1757-899X/102/1/012006/pdf) | wrought · Aged then cold rolled, 20% final reduction · plate | `elongation` 4.0, 77.0, 293.0 K<br>`k` 4.47–55.2 K · linear<br>`reduction_of_area` 4.0, 77.0, 293.0 K<br>`sigma_uts` 4.0, 77.0, 293.0 K<br>`sigma_y` 4.0, 77.0, 293.0 K (0.2% offset) |
| <a name="obs-lt-cucrzr-cr40"></a>`obs:lt-cucrzr-cr40`<br>[lt-umezawa](https://iopscience.iop.org/article/10.1088/1757-899X/102/1/012006/pdf) | wrought · Aged then cold rolled, 40% final reduction · plate | `elongation` 4.0, 77.0, 293.0 K<br>`reduction_of_area` 4.0, 77.0, 293.0 K<br>`sigma_uts` 4.0, 77.0, 293.0 K<br>`sigma_y` 4.0, 77.0, 293.0 K (0.2% offset) |
| <a name="obs-lt-cucrzr-cr60"></a>`obs:lt-cucrzr-cr60`<br>[lt-umezawa](https://iopscience.iop.org/article/10.1088/1757-899X/102/1/012006/pdf) | wrought · Aged then cold rolled, 60% final reduction · plate | `elongation` 4.0, 77.0, 293.0 K<br>`reduction_of_area` 4.0, 77.0, 293.0 K<br>`sigma_uts` 4.0, 77.0, 293.0 K<br>`sigma_y` 4.0, 77.0, 293.0 K (0.2% offset) |
| <a name="study-thiede19-cucrzr-plate"></a>`study:thiede19-cucrzr-plate`<br>[thiede19](https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf) | **Fit** · wrought · Elbrodur N rolled cold-worked plate, laboratory thermal cycles · published combined longitudinal and through-thickness fits · plate · KME | `rho` 300.0–1000.0 K · polynomial<br>`cp` 300.0–1000.0 K · polynomial<br>`k` 300.0–1000.0 K · polynomial<br>`alpha_mean` 300.0–1000.0 K · polynomial<br>`eps_th` 300.0–1000.0 K · polynomial |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-wrought-other-conditions"></a>

### wrought · other conditions

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="table-vonka-x"></a>`table:vonka-x`<br>[vonka-x](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29) | wrought · CuCrZr-X, as received from supplier · sheet | `k` 5–293.15 K · linear |
| <a name="obs-lt-cucrzr-21017"></a>`obs:lt-cucrzr-21017`<br>[lt-han](https://mdpi-res.com/d_attachment/materials/materials-18-02648/article_deploy/materials-18-02648.pdf#page=6) | wrought · Forged, extruded and deformed, then formed at room temperature · 6.7 × 11 mm rectangular conductor with 1.6 mm corner radii | `E` 77.0, 295.0 K<br>`electrical_conductivity` 77.0, 295.0 K<br>`reduction_of_area` 77.0, 295.0 K<br>`sigma_uts` 77.0, 295.0 K<br>`sigma_y` 77.0, 295.0 K |
| <a name="obs-degroh07-cucrzr-ar"></a>`obs:degroh07-cucrzr-ar`<br>[degroh07](https://ntrs.nasa.gov/citations/20070017311) | wrought · hard-drawn rod, as received · rod, 3/8 to 3/4 in starting diameter range | `compressive_yield` 296.15, 623.15, 773.15, 923.15, 1073.15 K<br>`elongation` 298.15, 473.15, 773.15, 923.15, 1073.15 K<br>`reduction_of_area` 298.15, 473.15, 773.15, 923.15, 1073.15 K<br>`sigma_uts` 298.15, 473.15, 773.15, 923.15, 1073.15 K<br>`sigma_y` 298.15, 473.15, 773.15, 923.15, 1073.15 K (0.2% offset)<br>Observations · creep_rupture_time, steady_creep_rate<br>[10 creep / rupture tests](../../docs/mechanics.md)<br>[Rate fit · 773.15 K](../../docs/mechanics.md#published-cucrzr-rate-fits)<br>[Rate fit · 923.15 K](../../docs/mechanics.md#published-cucrzr-rate-fits) |
| <a name="obs-degroh07-cucrzr-935"></a>`obs:degroh07-cucrzr-935`<br>[degroh07](https://ntrs.nasa.gov/citations/20070017311) | wrought · hard-drawn rod + simulated braze 935 °C · rod, 3/8 to 3/4 in starting diameter range | `compressive_yield` 296.15, 623.15, 773.15, 923.15, 1073.15 K<br>`elongation` 298.15, 473.15, 773.15, 923.15, 1073.15 K<br>`reduction_of_area` 298.15, 473.15, 773.15, 923.15, 1073.15 K<br>`sigma_uts` 298.15, 473.15, 773.15, 923.15, 1073.15 K<br>`sigma_y` 298.15, 473.15, 773.15, 923.15, 1073.15 K (0.2% offset)<br>Observations · creep_rupture_time, steady_creep_rate<br>[8 creep / rupture tests](../../docs/mechanics.md)<br>[Rate fit · 773.15 K](../../docs/mechanics.md#published-cucrzr-rate-fits)<br>[Rate fit · 923.15 K](../../docs/mechanics.md#published-cucrzr-rate-fits) |
| <a name="table-vonka-h"></a>`table:vonka-h`<br>[vonka-h](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29) | wrought · CuCrZr-H, solution annealed at 980 °C for 1.5 h, water quenched, then hardened at 480 °C for 5 h and slowly air cooled · sheet | `k` 6–285 K · linear |
| <a name="table-vonka-a"></a>`table:vonka-a`<br>[vonka-a](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29) | wrought · CuCrZr-A, solution annealed at 980 °C for 1.5 h, water quenched · sheet | `k` 6–293.15 K · linear |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-forged"></a>

### forged

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-pianese21-cucrzr-ph"></a>`study:pianese21-cucrzr-ph`<br>[pianese21](https://journals.aps.org/prab/abstract/10.1103/PhysRevAccelBeams.24.043001) | forged · solution annealed, quenched and aged · bulk reference · Zollern GmbH (CuCr1Zr blanks) | `k` 298.15–573.15 K · linear<br>`sigma_uts` nominal<br>`sigma_y` 293.15, 373.15, 473.15, 573.15, 673.15 K<br>`sigma_uts` 293.15, 373.15, 473.15, 573.15, 673.15 K |
| <a name="study-pintsuk10-arcs"></a>`study:pintsuk10-arcs`<br>[pintsuk10](https://pure.mpg.de/rest/items/item_2140974/component/file_2140973/content) | forged · powder metallurgy, forged, solution annealed, water quenched and aged · parallel to the bar deformation direction · 35 × 35 × 1000 mm bar · Zollern/Laucherthal | `alpha_mean` 93.15–273.15 K · linear<br>`eps_th` 93.15–273.15 K · secant |
| <a name="study-pintsuk10-ic"></a>`study:pintsuk10-ic`<br>[pintsuk10](https://pure.mpg.de/rest/items/item_2140974/component/file_2140973/content) | forged · powder metallurgy, forged, solution annealed, water quenched and aged · parallel to the bar deformation direction · 35 × 35 × 1000 mm bar · Zollern/Laucherthal | `alpha_mean` 373.15–723.15 K · linear<br>`eps_th` 373.15–723.15 K · secant<br>`rho` 323.15–773.15 K · linear<br>`cp` 323.15–773.15 K · linear<br>`diffusivity` 373.15–773.15 K · linear<br>`k` 373.15–773.15 K · linear |
| <a name="study-pianese21-cucrzr-hip"></a>`study:pianese21-cucrzr-hip`<br>[pianese21](https://journals.aps.org/prab/abstract/10.1103/PhysRevAccelBeams.24.043001) | forged · HIP · rear side of cooling plate · Zollern GmbH (CuCr1Zr blanks) | `electrical_conductivity` nominal<br>`brinell_hardness` nominal |
| <a name="study-pianese21-cucrzr-hip-sa"></a>`study:pianese21-cucrzr-hip-sa`<br>[pianese21](https://journals.aps.org/prab/abstract/10.1103/PhysRevAccelBeams.24.043001) | forged · HIP + solution anneal and quench · rear side of cooling plate · Zollern GmbH (CuCr1Zr blanks) | `electrical_conductivity` nominal<br>`brinell_hardness` nominal |
| <a name="study-pianese21-cucrzr-hip-saa"></a>`study:pianese21-cucrzr-hip-saa`<br>[pianese21](https://journals.aps.org/prab/abstract/10.1103/PhysRevAccelBeams.24.043001) | forged · HIP + solution anneal, quench and age · rear side of cooling plate · Zollern GmbH (CuCr1Zr blanks) | `electrical_conductivity` nominal<br>`brinell_hardness` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-extruded"></a>

### extruded

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-billings24-cucrzr-saa2"></a>`study:billings24-cucrzr-saa2`<br>[billings24](https://research-information.bris.ac.uk/ws/portalfiles/portal/437587943/PGR_submission_Billings_Amelia_1520569_Final.pdf#page=98) | extruded · SAA_2 hot-extruded EN 12163 rod · 16 mm rod · Goodfellow Cambridge Ltd. | `E` nominal<br>`sigma_y` nominal<br>`vickers_hardness` nominal |
| <a name="study-billings24-cucrzr-saa1"></a>`study:billings24-cucrzr-saa1`<br>[billings24](https://research-information.bris.ac.uk/ws/portalfiles/portal/437587943/PGR_submission_Billings_Amelia_1520569_Final.pdf#page=98) | extruded · SAA_1 hot-extruded EN 12163 rod · 16 mm rod · Goodfellow Cambridge Ltd. | `E` nominal<br>`sigma_y` nominal<br>`vickers_hardness` nominal |
| <a name="study-billings24-cucrzr-sa"></a>`study:billings24-cucrzr-sa`<br>[billings24](https://research-information.bris.ac.uk/ws/portalfiles/portal/437587943/PGR_submission_Billings_Amelia_1520569_Final.pdf#page=98) | extruded · SA hot-extruded EN 12163 rod · 16 mm rod · Goodfellow Cambridge Ltd. | `E` nominal<br>`sigma_y` nominal<br>`vickers_hardness` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-stock-product"></a>

### Stock product

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="table-aurubis-c18150"></a>`table:aurubis-c18150`<br>[aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1) | **Typical** · stock · PNA 372 / C18150, rolled stock · rolled product · Aurubis | `E_unspecified` nominal<br>`alpha_mean` 573.15 K<br>`cp` 293.15 K<br>`rho` nominal<br>reported melting point |
| <a name="table-aurubis-c18150-soft"></a>`table:aurubis-c18150-soft`<br>[aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1) | **Typical** · stock · Rolled PNA 372, soft condition · rolled product · Aurubis | `k` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

## Other

[Route unspecified (11)](#other-section-route-unspecified) · [simulation (1)](#other-section-simulation)

<a name="other-section-route-unspecified"></a>

### Route unspecified

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-singh04-cucrzr-ht1"></a>`study:singh04-cucrzr-ht1`<br>[singh04](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7711231/ris_r_1436.pdf) | unspecified · prime aged + 1 h at 600 °C · Outokumpu Oyj, Finland | `sigma_y` 323.15, 573.15 K<br>`sigma_uts` 323.15, 573.15 K<br>`uniform_elongation` 323.15, 573.15 K<br>`elongation` 323.15, 573.15 K |
| <a name="study-singh04-cucrzr-ht2"></a>`study:singh04-cucrzr-ht2`<br>[singh04](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7711231/ris_r_1436.pdf) | unspecified · prime aged + 4 h at 600 °C · Outokumpu Oyj, Finland | `sigma_y` 323.15, 573.15 K<br>`sigma_uts` 323.15, 573.15 K<br>`uniform_elongation` 323.15, 573.15 K<br>`elongation` 323.15, 573.15 K |
| <a name="study-singh04-cucrzr-pa"></a>`study:singh04-cucrzr-pa`<br>[singh04](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7711231/ris_r_1436.pdf) | unspecified · prime aged · Outokumpu Oyj, Finland | `sigma_y` 323.15, 573.15 K<br>`sigma_uts` 323.15, 573.15 K<br>`uniform_elongation` 323.15, 573.15 K<br>`elongation` 323.15, 573.15 K |
| <a name="obs-song26-cucrzr-beam1"></a>`obs:song26-cucrzr-beam1`<br>[song26](https://iopscience.iop.org/article/10.1088/1748-0221/21/07/T07004/pdf) | unspecified · First electron-beam heating · surface manually polished with Scotch-Brite, Ra ≈ 0.7 µm · 50.8 × 50.8 × 6.35 mm coupon | `emissivity_ir` 30 points · 462.15 to 926.15 K · no interpolation |
| <a name="obs-song26-cucrzr-beam2"></a>`obs:song26-cucrzr-beam2`<br>[song26](https://iopscience.iop.org/article/10.1088/1748-0221/21/07/T07004/pdf) | unspecified · Second electron-beam heating after cooling under vacuum · surface manually polished with Scotch-Brite, Ra ≈ 0.7 µm · 50.8 × 50.8 × 6.35 mm coupon | `emissivity_ir` 14 points · 389.15 to 616.15 K · no interpolation |
| <a name="obs-song26-cucrzr-plate"></a>`obs:song26-cucrzr-plate`<br>[song26](https://iopscience.iop.org/article/10.1088/1748-0221/21/07/T07004/pdf) | unspecified · Hot-plate heating · surface manually polished with Scotch-Brite, Ra ≈ 0.7 µm · 50.8 × 50.8 × 6.35 mm coupon | `emissivity_ir` 8 points · 420.15 to 570.15 K · no interpolation |
| <a name="study-oschwald-cucrzr-probe1"></a>`study:oschwald-cucrzr-probe1`<br>[oschwald](https://elib.dlr.de/53352/1/EUCASS_Osch_paper.pdf) | unspecified · L42 CuCrZr, manufacture and treatment unreported · probe 1 | `k` 21 points · 5.4 to 290.0 K · no interpolation |
| <a name="obs-kringe23-cucrzr"></a>`obs:kringe23-cucrzr`<br>[kringe23](https://www.eucass.eu/component/docindexer/?id=7158&task=download) | unspecified · coated panel, prior heat treatment unknown · surface coated for laser heating · 48 × 230 × 20 mm, 1 mm test wall | `tmf_cycles` nominal<br>[1 fatigue test](../../docs/mechanics.md) |
| <a name="obs-singh05-cucrzr-ht1"></a>`obs:singh05-cucrzr-ht1`<br>[singh05](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7710886/ris_r_1528.pdf) | unspecified · prime aged + overaged 1 h at 873 K · cylindrical fatigue specimen · Outokumpu Oyj | Observations · fatigue_life_cycles<br>[35 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-singh05-cucrzr-ht2"></a>`obs:singh05-cucrzr-ht2`<br>[singh05](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7710886/ris_r_1528.pdf) | unspecified · prime aged + overaged 4 h at 873 K · cylindrical fatigue specimen · Outokumpu Oyj | Observations · fatigue_life_cycles<br>[33 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-singh05-cucrzr-pa"></a>`obs:singh05-cucrzr-pa`<br>[singh05](https://backend.orbit.dtu.dk/ws/portalfiles/portal/7710886/ris_r_1528.pdf) | unspecified · prime aged · cylindrical fatigue specimen · Outokumpu Oyj | Observations · fatigue_life_cycles<br>[49 fatigue tests](../../docs/mechanics.md) |

[↑ Other](#other) · [All materials](README.md)

<a name="other-section-simulation"></a>

### simulation

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="table-ferraiuolo-c18150"></a>`table:ferraiuolo-c18150`<br>[ferraiuolo-c18150](https://doi.org/10.3390/met13030470) | **Model** · simulation · Precipitation-hardened C18150 liner model | `E` 300.0–900.0 K · linear<br>`alpha_model` 300.0–900.0 K · linear<br>`cp` 300.0–900.0 K · linear<br>`k` 300.0–900.0 K · linear<br>`nu` 300.0–900.0 K · linear<br>`rho` 300.0–900.0 K · linear<br>`sigma_y_model` 300.0, 500.0, 700.0, 900.0 K |

[↑ Other](#other) · [All materials](README.md)

[Full process parameters, uncertainty and dataset hashes](../profiles.json) · [Source notices](../../NOTICE.md)
