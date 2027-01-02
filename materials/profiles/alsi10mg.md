[OpenSolids](../../README.md) / [All materials](README.md) · [By property](properties.md) · [By analysis](analyses.md) · [Coverage matrix](../condition_coverage.csv) · [Python guide](../../docs/profiles.md)

# AlSi10Mg

112 distinct conditions. Copy an ID into `osl.get(id)` or filter with `osl.conditions('AlSi10Mg')`. Nominal values have no temperature. Directions are listed when reported.

[AM · 97](#am) · [Conventional · 14](#conventional) · [Other · 1](#other)

![Selected AlSi10Mg conditions](../../docs/assets/plots/alsi10mg-yield.svg)

[Plot inputs](../../docs/assets/tables/alsi10mg-yield.csv) · [Plot gallery](../../examples/plots.md)

[Sand-cast sections](../../examples/plots.md#sand-cast-alsi10mg) · [LPBF aging and thermal exposure](../../docs/studies.md#lpbf-aging-and-thermal-exposure)

## AM

[LPBF · T5 (4)](#am-section-lpbf-t5) · [LPBF · T6 (12)](#am-section-lpbf-t6) · [LPBF · T6R (4)](#am-section-lpbf-t6r) · [LPBF · as built (5)](#am-section-lpbf-as-built) · [LPBF · as fabricated (9)](#am-section-lpbf-as-fabricated) · [LPBF · as manufactured (14)](#am-section-lpbf-as-manufactured) · [LPBF · HIP (5)](#am-section-lpbf-hip) · [LPBF · stress relieved (23)](#am-section-lpbf-stress-relieved) · [LPBF · other conditions (17)](#am-section-lpbf-other-conditions) · [Route unknown (4)](#am-section-route-unknown)

<a name="am-section-lpbf-t5"></a>

### LPBF · T5

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-as-di-t5"></a>`obs:as-di-t5`<br>[as-di](https://www.confer.cz/metal/2022/download/4433-evaluation-of-high-temperature-tensile-properties-of-heat-treated-alsi10mg-alloy-produced-by-laser-based-powder-bed-fusion.pdf) | LPBF · T5 — artificial aging 160 °C for 4 h, air cooled · Machined round tensile specimen, 5 mm diameter, 25 mm gauge length from 9 mm × 77 mm bar. | `elongation` 473.15 K<br>`sigma_uts` 473.15 K<br>`sigma_y` 473.15 K |
| <a name="study-diegidio22-hot-alsi-t5"></a>`study:diegidio22-hot-alsi-t5`<br>[diegidio22-hot](https://www.confer.cz/metal/2022/4433-evaluation-of-high-temperature-tensile-properties-of-heat-treated-alsi10mg-alloy-produced-by-laser-based-powder-bed-fusion) | LPBF · T5, tested at 200 °C · surface machined · machined round tensile bar | `sigma_y` 473.15 K<br>`sigma_uts` 473.15 K<br>`elongation` 473.15 K<br>`hollomon_n` 473.15 K |
| <a name="study-diegidio23-hcf-alsi-t5"></a>`study:diegidio23-hcf-alsi-t5`<br>[diegidio23-hcf](https://www.mdpi.com/2075-4701/13/2/263) | LPBF · T5 polished, 25 °C staircase · vertical · surface polished, final 2500 grit along axis · hourglass fatigue specimen | `fatigue_strength_2e6_50` 298.15 K |
| <a name="study-diegidio23-tension-alsi-t5"></a>`study:diegidio23-tension-alsi-t5`<br>[diegidio23-tension](https://www.mdpi.com/1996-1944/16/5/2006) | LPBF · T5 bulk tensile group · vertical · surface machined · machined round tensile bar | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-t6"></a>

### LPBF · T6

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-eos-alsi10mg-m290-30-t6-h"></a>`study:eos-alsi10mg-m290-30-t6-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 30 µm · T6 · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`k` nominal<br>`electrical_conductivity` nominal |
| <a name="study-eos-alsi10mg-m290-30-t6-v"></a>`study:eos-alsi10mg-m290-30-t6-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 30 µm · T6 · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`k` nominal |
| <a name="study-eos-alsi10mg-m290-60-t6-h"></a>`study:eos-alsi10mg-m290-60-t6-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 60 µm · T6 · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m290-60-t6-v"></a>`study:eos-alsi10mg-m290-60-t6-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 60 µm · T6 · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m300-4-60-t6-h"></a>`study:eos-alsi10mg-m300-4-60-t6-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 300-4 · 60 µm · T6 · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m300-4-60-t6-v"></a>`study:eos-alsi10mg-m300-4-60-t6-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 300-4 · 60 µm · T6 · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-40-t6-h"></a>`study:eos-alsi10mg-m400-4-40-t6-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 40 µm · T6 · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-40-t6-v"></a>`study:eos-alsi10mg-m400-4-40-t6-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 40 µm · T6 · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-80-t6-h"></a>`study:eos-alsi10mg-m400-4-80-t6-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 80 µm · T6 · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-80-t6-v"></a>`study:eos-alsi10mg-m400-4-80-t6-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 80 µm · T6 · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-90-t6-h"></a>`study:eos-alsi10mg-m400-90-t6-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400 · 90 µm · T6 · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-90-t6-v"></a>`study:eos-alsi10mg-m400-90-t6-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400 · 90 µm · T6 · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-t6r"></a>

### LPBF · T6R

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-as-di-t6r"></a>`obs:as-di-t6r`<br>[as-di](https://www.confer.cz/metal/2022/download/4433-evaluation-of-high-temperature-tensile-properties-of-heat-treated-alsi10mg-alloy-produced-by-laser-based-powder-bed-fusion.pdf) | LPBF · T6R — solution 510 °C for 10 min, water quenched, artificial aging 160 °C for 6 h, air cooled · Machined round tensile specimen, 5 mm diameter, 25 mm gauge length from 9 mm × 77 mm bar. | `elongation` 473.15 K<br>`sigma_uts` 473.15 K<br>`sigma_y` 473.15 K |
| <a name="study-diegidio22-hot-alsi-t6r"></a>`study:diegidio22-hot-alsi-t6r`<br>[diegidio22-hot](https://www.confer.cz/metal/2022/4433-evaluation-of-high-temperature-tensile-properties-of-heat-treated-alsi10mg-alloy-produced-by-laser-based-powder-bed-fusion) | LPBF · T6R, tested at 200 °C · surface machined · machined round tensile bar | `sigma_y` 473.15 K<br>`sigma_uts` 473.15 K<br>`elongation` 473.15 K<br>`hollomon_n` 473.15 K |
| <a name="study-diegidio23-hcf-alsi-t6r"></a>`study:diegidio23-hcf-alsi-t6r`<br>[diegidio23-hcf](https://www.mdpi.com/2075-4701/13/2/263) | LPBF · T6R polished, 25 °C staircase · vertical · surface polished, final 2500 grit along axis · hourglass fatigue specimen | `fatigue_strength_2e6_50` 298.15 K |
| <a name="study-diegidio23-tension-alsi-t6r"></a>`study:diegidio23-tension-alsi-t6r`<br>[diegidio23-tension](https://www.mdpi.com/1996-1944/16/5/2006) | LPBF · T6R bulk tensile group · vertical · surface machined · machined round tensile bar | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-as-built"></a>

### LPBF · as built

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-diegidio23-tension-alsi-ab"></a>`study:diegidio23-tension-alsi-ab`<br>[diegidio23-tension](https://www.mdpi.com/1996-1944/16/5/2006) | LPBF · AB bulk tensile group · vertical · surface machined · machined round tensile bar | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-ruzickova22-alsi-ab"></a>`study:ruzickova22-alsi-ab`<br>[ruzickova22](https://www.mdpi.com/2075-4701/12/9/1497) | LPBF · as-built metallurgy, machined for test · surface CNC machined tensile bars · Ø8 mm × 40 mm tensile gauge · Concept Laser (CL 31AL feedstock) | `sigma_y` nominal<br>`vickers_hardness` nominal<br>Observations · sigma_uts<br>1 held |
| <a name="study-van-cauwenbergh21-ab"></a>`study:van-cauwenbergh21-ab`<br>[van-cauwenbergh21 (k, electrical_conductivity)](https://www.nature.com/articles/s41598-021-85047-2) · [van-cauwenbergh21 (E_dynamic, G_dynamic, nu_dynamic)](https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-021-85047-2/MediaObjects/41598_2021_85047_MOESM1_ESM.docx) | LPBF · as-built · bulk coupons · 3D Systems (feedstock) | `k` nominal<br>`electrical_conductivity` nominal<br>`E_dynamic` nominal<br>`G_dynamic` nominal<br>`nu_dynamic` nominal |
| <a name="study-van-cauwenbergh21-ab-xy"></a>`study:van-cauwenbergh21-ab-xy`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · as-built · XY · surface post-machined · round tensile coupon, ASTM E8M specimen 4 · 3D Systems (feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-van-cauwenbergh21-ab-z"></a>`study:van-cauwenbergh21-ab-z`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · as-built · Z · surface post-machined · round tensile coupon, ASTM E8M specimen 4 · 3D Systems (feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-as-fabricated"></a>

### LPBF · as fabricated

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-lc-akwaboa-1"></a>`obs:lc-akwaboa-1`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `cp` 373.15–673.15 K · linear<br>`diffusivity` 573.15, 673.15 K<br>`rho` nominal<br>Observations · k<br>2 held |
| <a name="obs-lc-akwaboa-2"></a>`obs:lc-akwaboa-2`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `diffusivity` 573.15, 673.15 K<br>`rho` nominal<br>Observations · cp, k<br>6 held |
| <a name="obs-lc-akwaboa-4"></a>`obs:lc-akwaboa-4`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `cp` 373.15–673.15 K · linear<br>`diffusivity` 373.15–673.15 K · linear<br>`k` 373.15–673.15 K · linear<br>`rho` nominal |
| <a name="obs-lc-akwaboa-5"></a>`obs:lc-akwaboa-5`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `cp` 373.15–673.15 K · linear<br>`diffusivity` 373.15–673.15 K · linear<br>`k` 373.15, 473.15, 573.15 K<br>`rho` nominal |
| <a name="obs-lc-akwaboa-6"></a>`obs:lc-akwaboa-6`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `cp` 373.15–673.15 K · linear<br>`diffusivity` 373.15–673.15 K · linear<br>`k` 373.15, 473.15, 573.15 K<br>`rho` nominal |
| <a name="obs-lc-akwaboa-7"></a>`obs:lc-akwaboa-7`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `cp` 373.15–673.15 K · linear<br>`diffusivity` 373.15–673.15 K · linear<br>`k` 373.15–673.15 K · linear<br>`rho` nominal |
| <a name="obs-lc-akwaboa-8"></a>`obs:lc-akwaboa-8`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `cp` 373.15–673.15 K · linear<br>`diffusivity` 373.15–673.15 K · linear<br>`k` 373.15–673.15 K · linear<br>`rho` nominal |
| <a name="obs-lc-akwaboa-9"></a>`obs:lc-akwaboa-9`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `cp` 373.15–673.15 K · linear<br>`diffusivity` 373.15–673.15 K · linear<br>`k` 373.15, 473.15, 573.15 K<br>`rho` nominal |
| <a name="obs-lc-akwaboa-3"></a>`obs:lc-akwaboa-3`<br>[lc-akwaboa](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf) | LPBF · as-fabricated, subsequent thermal history during testing unspecified · discs, density 8 × 5 mm and LFA 12.7 × 3 mm (diameter × thickness) | `diffusivity` 373.15–673.15 K · linear<br>Observations · cp, k, rho<br>8 held |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-as-manufactured"></a>

### LPBF · as manufactured

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-eos-alsi10mg-m290-30-amf-h"></a>`study:eos-alsi10mg-m290-30-amf-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 30 µm · as manufactured · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`k` nominal<br>`electrical_conductivity` nominal |
| <a name="study-eos-alsi10mg-m290-60-amf-h"></a>`study:eos-alsi10mg-m290-60-amf-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 60 µm · as manufactured · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m290-60-amf-v"></a>`study:eos-alsi10mg-m290-60-amf-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 60 µm · as manufactured · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m300-4-60-amf-h"></a>`study:eos-alsi10mg-m300-4-60-amf-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 300-4 · 60 µm · as manufactured · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m300-4-60-amf-v"></a>`study:eos-alsi10mg-m300-4-60-amf-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 300-4 · 60 µm · as manufactured · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-30-amf-h"></a>`study:eos-alsi10mg-m400-4-30-amf-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 30 µm · as manufactured · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-30-amf-v"></a>`study:eos-alsi10mg-m400-4-30-amf-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 30 µm · as manufactured · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-40-amf-h"></a>`study:eos-alsi10mg-m400-4-40-amf-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 40 µm · as manufactured · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-40-amf-v"></a>`study:eos-alsi10mg-m400-4-40-amf-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 40 µm · as manufactured · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-80-amf-h"></a>`study:eos-alsi10mg-m400-4-80-amf-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 80 µm · as manufactured · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-4-80-amf-v"></a>`study:eos-alsi10mg-m400-4-80-amf-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400-4 · 80 µm · as manufactured · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-90-amf-h"></a>`study:eos-alsi10mg-m400-90-amf-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400 · 90 µm · as manufactured · horizontal · horizontal · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m400-90-amf-v"></a>`study:eos-alsi10mg-m400-90-amf-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 400 · 90 µm · as manufactured · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="table-eos-alsi10mg-vertical"></a>`table:eos-alsi10mg-vertical`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 30 µm · as manufactured · vertical · vertical · printed part · EOS | `sigma_y` nominal (0.2% offset)<br>`sigma_uts` nominal<br>`elongation` nominal<br>`k` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-hip"></a>

### LPBF · HIP

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-naeem25-hip-insitu"></a>`study:naeem25-hip-insitu`<br>[naeem25](https://www.nature.com/articles/s43246-025-00793-4) | LPBF · horizontal bars, HIP 520 °C and 100 MPa for 2 h, in situ tensile test · ND, perpendicular to build (Fig. S1) · horizontal bar, 400 layers. Tensile gauge 25 × 4 × 3 mm · Concept Laser (gas-atomized powder) | `sigma_y` 15.0, 293.0 K<br>`sigma_uts` 15.0, 293.0 K<br>`elongation` 15.0, 293.0 K<br>`E` 15.0, 293.0 K<br>`uniform_elongation` 15.0, 293.0 K |
| <a name="study-naeem25-hip-1"></a>`study:naeem25-hip-1`<br>[naeem25](https://www.nature.com/articles/s43246-025-00793-4) | LPBF · horizontal bars, HIP 520 °C and 100 MPa for 2 h, ex situ tensile test · ND, perpendicular to build (Fig. S1) · horizontal bar, 400 layers. Tensile gauge 25 × 4 × 3 mm · Concept Laser (gas-atomized powder) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal<br>`E` nominal |
| <a name="study-naeem25-hip-2"></a>`study:naeem25-hip-2`<br>[naeem25](https://www.nature.com/articles/s43246-025-00793-4) | LPBF · horizontal bars, HIP 520 °C and 100 MPa for 2 h, ex situ tensile test · ND, perpendicular to build (Fig. S1) · horizontal bar, 400 layers. Tensile gauge 25 × 4 × 3 mm · Concept Laser (gas-atomized powder) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal<br>`E` nominal |
| <a name="study-naeem25-hip-3"></a>`study:naeem25-hip-3`<br>[naeem25](https://www.nature.com/articles/s43246-025-00793-4) | LPBF · horizontal bars, HIP 520 °C and 100 MPa for 2 h, ex situ tensile test · ND, perpendicular to build (Fig. S1) · horizontal bar, 400 layers. Tensile gauge 25 × 4 × 3 mm · Concept Laser (gas-atomized powder) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal<br>`E` nominal |
| <a name="study-naeem25-hip-4"></a>`study:naeem25-hip-4`<br>[naeem25](https://www.nature.com/articles/s43246-025-00793-4) | LPBF · horizontal bars, HIP 520 °C and 100 MPa for 2 h, ex situ tensile test · ND, perpendicular to build (Fig. S1) · horizontal bar, 400 layers. Tensile gauge 25 × 4 × 3 mm · Concept Laser (gas-atomized powder) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal<br>`E` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-stress-relieved"></a>

### LPBF · stress relieved

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="ref-alsi10mg-lpbf-sr-0deg"></a>`ref:alsi10mg-lpbf-sr-0deg`<br>[curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386) · [lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf) | LPBF · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 0° polar from Z, azimuth 10° · surface as-built · DIN 50125 round bar, 12 mm diameter, 60 mm gauge | `E` 398.15–523.15 K · linear<br>`sigma_uts` 398.15, 523.15, 723.15 K<br>`sigma_y` 398.15, 523.15, 723.15 K<br>`E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="ref-alsi10mg-lpbf-sr-45deg"></a>`ref:alsi10mg-lpbf-sr-45deg`<br>[curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386) · [lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf) | LPBF · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 45° polar from Z, azimuth 10° · surface as-built · DIN 50125 round bar, 12 mm diameter, 60 mm gauge | `E` 398.15–523.15 K · linear<br>`sigma_uts` 398.15, 523.15, 723.15 K<br>`sigma_y` 398.15, 523.15, 723.15 K<br>`E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="ref-alsi10mg-lpbf-sr-90deg"></a>`ref:alsi10mg-lpbf-sr-90deg`<br>[curated-public-src:lc-lehmhus](https://doi.org/10.3390/ma15207386) · [lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf) | LPBF · stress relieved on plate at 350 °C for 2 h, furnace cooled, as-built surface · 90° polar from Z, azimuth 10° · surface as-built · DIN 50125 round bar, 12 mm diameter, 60 mm gauge | `E` 398.15–523.15 K · linear<br>`sigma_uts` 398.15, 523.15, 723.15 K<br>`sigma_y` 398.15, 523.15, 723.15 K<br>`E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>`sigma_y` nominal |
| <a name="obs-lc-lehmhus-0t"></a>`obs:lc-lehmhus-0t`<br>[lc-lehmhus](https://mdpi-res.com/d_attachment/materials/materials-15-07386/article_deploy/materials-15-07386.pdf) | LPBF · stress relieved on plate at 350 °C for 2 h, furnace cooled, turned surface · 0° polar from Z, azimuth 10° · surface turned · DIN 50125 round bar, 12 mm diameter, 60 mm gauge | `E` nominal<br>`elongation` nominal<br>`sigma_uts` nominal<br>Observations · sigma_y<br>1 held |
| <a name="study-eos-alsi10mg-m290-30-sr-h"></a>`study:eos-alsi10mg-m290-30-sr-h`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 30 µm · stress relieved · horizontal · horizontal · printed part · EOS | `k` nominal<br>`electrical_conductivity` nominal |
| <a name="study-eos-alsi10mg-m290-30-sr-u"></a>`study:eos-alsi10mg-m290-30-sr-u`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 30 µm · stress relieved · unassigned · printed part · EOS | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-eos-alsi10mg-m290-30-sr-v"></a>`study:eos-alsi10mg-m290-30-sr-v`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS M 290 · 30 µm · stress relieved · vertical · vertical · printed part · EOS | `k` nominal |
| <a name="study-ruzickova22-alsi-e"></a>`study:ruzickova22-alsi-e`<br>[ruzickova22](https://www.mdpi.com/2075-4701/12/9/1497) | LPBF · 300 °C for 2 h, water quench · surface CNC machined tensile bars · Ø8 mm × 40 mm tensile gauge · Concept Laser (CL 31AL feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`vickers_hardness` nominal |
| <a name="study-ruzickova22-alsi-p"></a>`study:ruzickova22-alsi-p`<br>[ruzickova22](https://www.mdpi.com/2075-4701/12/9/1497) | LPBF · 300 °C for 2 h, furnace to 100 °C, then air · surface CNC machined tensile bars · Ø8 mm × 40 mm tensile gauge · Concept Laser (CL 31AL feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`vickers_hardness` nominal |
| <a name="study-ruzickova22-alsi-t"></a>`study:ruzickova22-alsi-t`<br>[ruzickova22](https://www.mdpi.com/2075-4701/12/9/1497) | LPBF · 240 °C for 6 h, furnace to 100 °C, then air · surface CNC machined tensile bars · Ø8 mm × 40 mm tensile gauge · Concept Laser (CL 31AL feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`vickers_hardness` nominal |
| <a name="study-ruzickova22-alsi-z"></a>`study:ruzickova22-alsi-z`<br>[ruzickova22](https://www.mdpi.com/2075-4701/12/9/1497) | LPBF · 240 °C for 2 h, furnace to 100 °C, then air · surface CNC machined tensile bars · Ø8 mm × 40 mm tensile gauge · Concept Laser (CL 31AL feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`vickers_hardness` nominal |
| <a name="study-van-cauwenbergh21-sr"></a>`study:van-cauwenbergh21-sr`<br>[van-cauwenbergh21 (k, electrical_conductivity)](https://www.nature.com/articles/s41598-021-85047-2) · [van-cauwenbergh21 (E_dynamic, G_dynamic, nu_dynamic)](https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-021-85047-2/MediaObjects/41598_2021_85047_MOESM1_ESM.docx) | LPBF · stress relieved 270 °C, 2 h · bulk coupons · 3D Systems (feedstock) | `k` nominal<br>`electrical_conductivity` nominal<br>`E_dynamic` nominal<br>`G_dynamic` nominal<br>`nu_dynamic` nominal |
| <a name="study-van-cauwenbergh21-sr-xy"></a>`study:van-cauwenbergh21-sr-xy`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · stress relieved 270 °C, 2 h · XY · surface post-machined · round tensile coupon, ASTM E8M specimen 4 · 3D Systems (feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-van-cauwenbergh21-sr-z"></a>`study:van-cauwenbergh21-sr-z`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · stress relieved 270 °C, 2 h · Z · surface post-machined · round tensile coupon, ASTM E8M specimen 4 · 3D Systems (feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="obs-dur-al-l1"></a>`obs:dur-al-l1`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Large Block, 1 mm specimen | Observations · fatigue_reversals<br>[7 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-l2"></a>`obs:dur-al-l2`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Large Block, 2 mm specimen | Observations · fatigue_reversals<br>[8 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-l3"></a>`obs:dur-al-l3`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Large Block, 3 mm specimen | Observations · fatigue_reversals<br>[9 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-s1"></a>`obs:dur-al-s1`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Small Block, 1 mm specimen | Observations · fatigue_reversals<br>[7 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-s2"></a>`obs:dur-al-s2`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Small Block, 2 mm specimen | Observations · fatigue_reversals<br>[8 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-s3"></a>`obs:dur-al-s3`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Small Block, 3 mm specimen | Observations · fatigue_reversals<br>[8 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-w1"></a>`obs:dur-al-w1`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Wall, 1 mm specimen | Observations · fatigue_reversals<br>[7 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-w2"></a>`obs:dur-al-w2`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Wall, 2 mm specimen | Observations · fatigue_reversals<br>[10 fatigue tests](../../docs/mechanics.md) |
| <a name="obs-dur-al-w3"></a>`obs:dur-al-w3`<br>[dur-al-life](https://data.mendeley.com/datasets/w4vsnk9z6w/2) | LPBF · Stress relieved on plate, wire EDM, hand polished through P4000 · surface hand polished through P4000 · Wall, 3 mm specimen | Observations · fatigue_reversals<br>[8 fatigue tests](../../docs/mechanics.md) |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-lpbf-other-conditions"></a>

### LPBF · other conditions

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-diegidio23-oa-alsi-t5"></a>`study:diegidio23-oa-alsi-t5`<br>[diegidio23-oa](https://advanced.onlinelibrary.wiley.com/doi/10.1002/adem.202201238) | LPBF · T5, overaged, tested at 200 °C · surface machined · machined round tensile bar | `sigma_y_loss` 473.15 K<br>`sigma_uts_loss` 473.15 K |
| <a name="study-diegidio23-oa-alsi-t6r"></a>`study:diegidio23-oa-alsi-t6r`<br>[diegidio23-oa](https://advanced.onlinelibrary.wiley.com/doi/10.1002/adem.202201238) | LPBF · T6R, overaged, tested at 200 °C · surface machined · machined round tensile bar | `sigma_y_loss` 473.15 K<br>`sigma_uts_loss` 473.15 K |
| <a name="table-eos-alsi10mg"></a>`table:eos-alsi10mg`<br>[eos-alsi10mg](https://www.eos.info/var/assets/03_system-related-assets/material-related-contents/metal-materials-and-examples/metal-material-datasheet/aluminium/material_datasheet_eos_aluminium-alsi10mg_en_web.pdf) | **Typical** · LPBF · EOS AlSi10Mg product data · printed part · EOS | `alpha_mean` 373.15–573.15 K · linear |
| <a name="study-diegidio23-dlc-alsi-t5-c-fatigue"></a>`study:diegidio23-dlc-alsi-t5-c-fatigue`<br>[diegidio23-dlc](https://www.mdpi.com/1996-1944/16/9/3313) | LPBF · T5-C integrated deposition · vertical · surface Ni-P + DLC · hourglass fatigue specimen | `fatigue_strength_2e6_50` nominal |
| <a name="study-diegidio23-dlc-alsi-t5-c-hardness"></a>`study:diegidio23-dlc-alsi-t5-c-hardness`<br>[diegidio23-dlc](https://www.mdpi.com/1996-1944/16/9/3313) | LPBF · T5-C integrated deposition · vertical · surface Ni-P + DLC · tensile and fatigue substrate | `vickers_hardness` nominal |
| <a name="study-diegidio23-dlc-alsi-t5-c-tension"></a>`study:diegidio23-dlc-alsi-t5-c-tension`<br>[diegidio23-dlc](https://www.mdpi.com/1996-1944/16/9/3313) | LPBF · T5-C integrated deposition · vertical · surface Ni-P + DLC · machined round tensile bar | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-diegidio23-hcf-alsi-t5-runout"></a>`study:diegidio23-hcf-alsi-t5-runout`<br>[diegidio23-hcf](https://www.mdpi.com/2075-4701/13/2/263) | LPBF · T5 after rotating bending · vertical · surface polished, final 2500 grit along axis · hourglass fatigue specimen | `brinell_hardness` nominal |
| <a name="study-diegidio23-tension-alsi-t6b"></a>`study:diegidio23-tension-alsi-t6b`<br>[diegidio23-tension](https://www.mdpi.com/1996-1944/16/5/2006) | LPBF · T6B bulk tensile group · vertical · surface machined · machined round tensile bar | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-diegidio23-dlc-alsi-t6r-c-fatigue"></a>`study:diegidio23-dlc-alsi-t6r-c-fatigue`<br>[diegidio23-dlc](https://www.mdpi.com/1996-1944/16/9/3313) | LPBF · T6R-C integrated deposition · vertical · surface Ni-P + DLC · hourglass fatigue specimen | `fatigue_strength_2e6_50` nominal |
| <a name="study-diegidio23-dlc-alsi-t6r-c-hardness"></a>`study:diegidio23-dlc-alsi-t6r-c-hardness`<br>[diegidio23-dlc](https://www.mdpi.com/1996-1944/16/9/3313) | LPBF · T6R-C integrated deposition · vertical · surface Ni-P + DLC · tensile and fatigue substrate | `vickers_hardness` nominal |
| <a name="study-diegidio23-dlc-alsi-t6r-c-tension"></a>`study:diegidio23-dlc-alsi-t6r-c-tension`<br>[diegidio23-dlc](https://www.mdpi.com/1996-1944/16/9/3313) | LPBF · T6R-C integrated deposition · vertical · surface Ni-P + DLC · machined round tensile bar | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-diegidio23-hcf-alsi-t6r-runout"></a>`study:diegidio23-hcf-alsi-t6r-runout`<br>[diegidio23-hcf](https://www.mdpi.com/2075-4701/13/2/263) | LPBF · T6R after rotating bending · vertical · surface polished, final 2500 grit along axis · hourglass fatigue specimen | `brinell_hardness` nominal |
| <a name="study-van-cauwenbergh21-da"></a>`study:van-cauwenbergh21-da`<br>[van-cauwenbergh21 (k, electrical_conductivity)](https://www.nature.com/articles/s41598-021-85047-2) · [van-cauwenbergh21 (G_dynamic, nu_dynamic)](https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-021-85047-2/MediaObjects/41598_2021_85047_MOESM1_ESM.docx) | LPBF · direct aged 170 °C, 6 h · bulk coupons · 3D Systems (feedstock) | `k` nominal<br>`electrical_conductivity` nominal<br>`G_dynamic` nominal<br>`nu_dynamic` nominal<br>Observations · E_dynamic<br>1 held |
| <a name="study-van-cauwenbergh21-da-xy"></a>`study:van-cauwenbergh21-da-xy`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · direct aged 170 °C, 6 h · XY · surface post-machined · round tensile coupon, ASTM E8M specimen 4 · 3D Systems (feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-van-cauwenbergh21-da-z"></a>`study:van-cauwenbergh21-da-z`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · direct aged 170 °C, 6 h · Z · surface post-machined · round tensile coupon, ASTM E8M specimen 4 · 3D Systems (feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-van-cauwenbergh21-ph"></a>`study:van-cauwenbergh21-ph`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · baseplate preheated to 200 °C · bulk coupons · 3D Systems (feedstock) | `k` nominal<br>`electrical_conductivity` nominal |
| <a name="study-van-cauwenbergh21-ph-z"></a>`study:van-cauwenbergh21-ph-z`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | LPBF · baseplate preheated to 200 °C · Z · surface post-machined · round tensile coupon, ASTM E8M specimen 4 · 3D Systems (feedstock) | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ AM](#am) · [All materials](README.md)

<a name="am-section-route-unknown"></a>

### Route unknown

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="obs-aa-adams-si-xy"></a>`obs:aa-adams-si-xy`<br>[aa-adams (E)](https://doi.org/10.1088/1757-899X/1302/1/012006) · [aa-adams (sigma_uts)](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf) | unknown · printed, post-build treatment unknown · XY in layer · ASTM D638 type V with modified grips | `E` 20.0 K<br>`sigma_uts` 20.0 K |
| <a name="obs-aa-adams-si-zx"></a>`obs:aa-adams-si-zx`<br>[aa-adams](https://iopscience.iop.org/article/10.1088/1757-899X/1302/1/012006/pdf) | unknown · printed, post-build treatment unknown · ZX perpendicular to layer · ASTM D638 type V with modified grips | `E` 20.0 K<br>`sigma_uts` 20.0 K |
| <a name="obs-aa-shenton-si-xy"></a>`obs:aa-shenton-si-xy`<br>[aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf) | unknown · printed, post-build treatment unknown · xy print orientation · cylindrical section 127 mm long, reported radii 30 mm and 6.35 mm | `eps_th` 77.0 K<br>Observations · k<br>5 held |
| <a name="obs-aa-shenton-si-z"></a>`obs:aa-shenton-si-z`<br>[aa-shenton](https://iopscience.iop.org/article/10.1088/1757-899X/1301/1/012171/pdf) | unknown · printed, post-build treatment unknown · z print orientation · cylindrical section 127 mm long, reported radii 30 mm and 6.35 mm | `eps_th` 77.0 K<br>Observations · k<br>5 held |

[↑ AM](#am) · [All materials](README.md)

## Conventional

[cast · T6 (7)](#conventional-section-cast-t6) · [cast · as cast (6)](#conventional-section-cast-as-cast) · [cast · other conditions (1)](#conventional-section-cast-other-conditions)

<a name="conventional-section-cast-t6"></a>

### cast · T6

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-neuser22-alsi-sand-2p0-t6"></a>`study:neuser22-alsi-sand-2p0-t6`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, T6 · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-2p5-t6"></a>`study:neuser22-alsi-sand-2p5-t6`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, T6 · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-3p0-t6"></a>`study:neuser22-alsi-sand-3p0-t6`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, T6 · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-3p5-t6"></a>`study:neuser22-alsi-sand-3p5-t6`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, T6 · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-4p0-t6"></a>`study:neuser22-alsi-sand-4p0-t6`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, T6 · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser23-alsi-trc-ht2"></a>`study:neuser23-alsi-trc-ht2`<br>[neuser23](https://www.mdpi.com/2504-4494/7/4/132) | cast · twin-roll cast, ht2 · 1.9 mm strip | `brinell_hardness` nominal<br>`sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |
| <a name="study-van-cauwenbergh21-ac-unknown"></a>`study:van-cauwenbergh21-ac-unknown`<br>[van-cauwenbergh21](https://www.nature.com/articles/s41598-021-85047-2) | cast · cast T6, 540 °C, 8 h + 160 °C, 6 h · cast tensile coupon | `sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-cast-as-cast"></a>

### cast · as cast

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-neuser22-alsi-sand-2p0-f"></a>`study:neuser22-alsi-sand-2p0-f`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, as-cast (F) · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-2p5-f"></a>`study:neuser22-alsi-sand-2p5-f`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, as-cast (F) · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-3p0-f"></a>`study:neuser22-alsi-sand-3p0-f`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, as-cast (F) · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-3p5-f"></a>`study:neuser22-alsi-sand-3p5-f`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, as-cast (F) · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser22-alsi-sand-4p0-f"></a>`study:neuser22-alsi-sand-4p0-f`<br>[neuser22](https://link.springer.com/content/pdf/10.1007/s11740-022-01106-1.pdf) | cast · sand cast, as-cast (F) · stepped plate · Trimet SE (feedstock) | `sigma_uts` nominal<br>`elongation` nominal<br>`brinell_hardness` nominal |
| <a name="study-neuser23-alsi-trc-as-cast"></a>`study:neuser23-alsi-trc-as-cast`<br>[neuser23](https://www.mdpi.com/2504-4494/7/4/132) | cast · twin-roll cast, as-cast · 1.9 mm strip | `brinell_hardness` nominal<br>`sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

<a name="conventional-section-cast-other-conditions"></a>

### cast · other conditions

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="study-neuser23-alsi-trc-ht1"></a>`study:neuser23-alsi-trc-ht1`<br>[neuser23](https://www.mdpi.com/2504-4494/7/4/132) | cast · twin-roll cast, ht1 · 1.9 mm strip | `brinell_hardness` nominal<br>`sigma_y` nominal<br>`sigma_uts` nominal<br>`elongation` nominal |

[↑ Conventional](#conventional) · [All materials](README.md)

## Other

| Condition ID and source | Process and history | Properties and support |
| --- | --- | --- |
| <a name="table-wu-alsi10mg"></a>`table:wu-alsi10mg`<br>[wu-alsi10mg](https://doi.org/10.3390/cryst12091309) | **Model** · simulation · AlSi10Mg model for selective laser melting | `E` 293.15–673.15 K · linear<br>`alpha_model` 293.15–673.15 K · linear<br>`cp` 293.15–673.15 K · linear<br>`k` 293.15–673.15 K · linear<br>`nu` 293.15–673.15 K · linear<br>`sigma_y_model` 293.15, 373.15, 473.15, 573.15, 673.15 K<br>`rho` 293.15–673.15 K · linear |

[Full process parameters, uncertainty and dataset hashes](../profiles.json) · [Source notices](../../NOTICE.md)
