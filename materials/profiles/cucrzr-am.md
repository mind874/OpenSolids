[<img src="../../docs/assets/brand/stripes.svg" alt="" width="18"> OpenSolids](../../README.md) · [All materials](README.md) · [Additive](README.md#additive-manufacturing) · [Conventional](README.md#conventional) · [By property](properties.md) · [Exact records](../material_sources.md)

# CuCrZr AM

<img align="right" width="27%" src="../../docs/assets/materials/copper-fins.jpg" alt="">

**[Additive manufacturing](README.md#additive-manufacturing)** · 10 properties · 7 sources

LPBF CuCr1Zr direct aged for 2 h at 500 °C supplies cold conductivity and 77 K strengths. Separate studies cover room and hot inputs. Rolled sheet and plate are proxies.

[Python](#use-in-python) · [Plots](#temperature-plots) · [Sources](#sources-and-conditions) · [Exact records and observations](#exact-records-and-observations)

**Related profiles**  [CuCrZr as-built](cucrzr-as-built.md) · [CuCrZr direct aged](cucrzr-direct-aged.md) · [CuCrZr solution annealed](cucrzr-solution-annealed.md) · [CuCrZr solution + aged](cucrzr-solution-aged.md) · [CuCrZr](cucrzr.md)

**Example**  [Compare four LPBF conditions](../../examples/plots.md#printed-cucrzr)

## Use in Python

Thermal conductivity at 298.15 K · **271.2 W/(m·K)** · source point · [S01 · CuCrZr · LPBF](#s01)

```python
import opensolids as osl

metal = osl.get("CuCrZr AM")
reading = metal.estimate("k", 298.15)
print(reading.value, reading.units)
print(reading.source.url)
```

Use `metal.at(298.15)` for all available estimates in SI units. [Install](../../README.md#quick-start) · [Python guide](../../docs/profiles.md) · [Temperature sweep](../../examples/README.md#build-a-temperature-table)

## Estimates at 25 °C

| Property, basis and source | Value |
| --- | ---: |
| **[Thermal conductivity](properties.md#thermal-conductivity)** `k`<br>source point · [S01 · CuCrZr · LPBF](#s01) | 271.2 W/(m·K) |
| **[Specific heat](properties.md#specific-heat)** `cp`<br>**Proxy** · nearby room value · [S11 · CuCrZr · stock](#s11) | 383 J/(kg·K) |
| **[Density](properties.md#density)** `rho`<br>**Proxy** · nominal room value · [S12 · CuCrZr · stock](#s12) | 8940 kg/m³ |
| **[Thermal diffusivity](properties.md#thermal-diffusivity)** `diffusivity`<br>source point · [S10 · CuCrZr · LPBF](#s10) | 99 mm²/s |
| **[Young’s modulus](properties.md#youngs-modulus)** `E`<br>**Proxy** · nominal room value · [S13 · CuCrZr · stock](#s13) | 117 GPa |

Select a property to compare profiles or a source to check the condition. The rows can describe different specimens or treatments. Ambient estimates use a 20 to 30 °C window. Values are for preliminary comparison only. No design allowables are provided.

## Temperature plots

![CuCrZr AM property inputs by temperature, with source numbers](plots/cucrzr-am.svg)

Each trace stays within its own dataset. Circles identify tabulated inputs, including model inputs and group means. Dashed lines indicate proxies. The plot includes alternatives where sources overlap. Use `estimate` to see which one supplies a particular value.

## Sources and conditions

Use the linked source ID to keep one dataset, for example `metal.estimate("k", 298.15, source="curated-public-src:bhandari")`. Outside its support the call raises `NoEstimateError`.

| Dataset and temperature | Material, process and source |
| --- | --- |
| <a name="s01"></a>**S01** · `k`<br>298.15–1273.15 K, ambient 293.15–303.15 K | CuCrZr · LPBF · [curated-public-src:bhandari](https://doi.org/10.3390/jmmp7050160)<br>solution 1000 °C 9 h, cooling unspecified |
| <a name="s02"></a>**S02** · `k`<br>8–293 K | CuCrZr · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>CuCr1Zr, direct aged at 500 °C for 120 min, 25 × 25 × 50 mm block |
| <a name="s03"></a>**S03** · `sigma_y`<br>77 K | CuCrZr · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>CuCr1Zr, direct aged at 500 °C for 120 min, pin-loaded tensile bars |
| <a name="s04"></a>**S04** · `sigma_uts`<br>77 K | CuCrZr · LPBF · [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf)<br>CuCr1Zr, direct aged at 500 °C for 120 min, pin-loaded tensile bars |
| <a name="s05"></a>**S05** · `k`<br>5–293.15 K | **Proxy** · CuCrZr · wrought · [vonka-x](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29)<br>CuCrZr-X, as received from supplier |
| <a name="s06"></a>**S06** · `k`<br>6–285 K | **Proxy** · CuCrZr · wrought · [vonka-h](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29)<br>CuCrZr-H, solution annealed at 980 °C for 1.5 h, water quenched, then hardened at 480 °C for 5 h and slowly air cooled |
| <a name="s07"></a>**S07** · `k`<br>6–293.15 K | **Proxy** · CuCrZr · wrought · [vonka-a](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=41707#page=29)<br>CuCrZr-A, solution annealed at 980 °C for 1.5 h, water quenched |
| <a name="s08"></a>**S08** · `k`<br>4.47–55.2 K | **Proxy** · CuCrZr · wrought · [lt-umezawa](https://iopscience.iop.org/article/10.1088/1757-899X/102/1/012006/pdf)<br>Cu-0.3Cr-0.1Zr plate, aged then cold rolled 20% |
| <a name="s09"></a>**S09** · `cp`<br>373.15–1173.15 K | CuCrZr · LPBF · [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139)<br>Direct aged at 500 °C for 1 h under nitrogen, furnace cooled |
| <a name="s10"></a>**S10** · `diffusivity`<br>298.15–1173.15 K, ambient 293.15–303.15 K | CuCrZr · LPBF · [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139)<br>Direct aged at 500 °C for 1 h under nitrogen, furnace cooled |
| <a name="s11"></a>**S11** · `cp`<br>293.15 K, ambient 293.15–303.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s12"></a>**S12** · `rho`<br>ambient 293.15–303.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s13"></a>**S13** · `E`<br>ambient 293.15–303.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s14"></a>**S14** · `alpha_mean`<br>573.15 K from 293.15 K | **Proxy** · CuCrZr · stock · [aurubis-c18150](https://www.aurubis.com/dam/jcr%3Ad6d50d64-69d6-4742-821d-8fb8b48c9044/PNA%20372_CuCrZr_C18150-En.pdf#page=1)<br>PNA 372 / C18150, rolled stock |
| <a name="s15"></a>**S15** · `cp`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s16"></a>**S16** · `rho`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s17"></a>**S17** · `alpha_model`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s18"></a>**S18** · `E`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |
| <a name="s19"></a>**S19** · `nu`<br>300–900 K | **Proxy** · CuCrZr · simulation · [ferraiuolo-c18150](https://doi.org/10.3390/met13030470)<br>Precipitation-hardened C18150 liner model |

### How to read the sources

- **S01**  Derived · reported product of diffusivity, mass-specific heat and density · Tables 1 and 2, section 2.1 and Eq. 1. General treatments summarized in Table 1 after Zeng et al. [33]. C18150, general solution treatment, calculated conductivity. Other aging schedules have separate reference points.
- **S02**  Derived · steady state · Mechanical and thermal properties of 3D printing metallic materials at cryogenic temperatures. Kim et al., Table 5. Reported comparison grid from the heat-flow test. Specimen count and heat-flow direction relative to build unresolved. CW106C powder specification, no C18150 certification. Mean porosity of 5.3% across six specimens, individual porosity unknown.
- **S03, S04**  Measured · uniaxial tensile · Mechanical and thermal properties of 3D printing metallic materials at cryogenic temperatures. Kim et al., mechanical Table 4. Means of three tests. The ± error type, yield offset in copper and build orientation are unresolved.
- **S05**  Chart estimate · resampled conductivity chart · J. Voňka, Brno University of Technology (2011), pp. 21–28, Fig. 3.4, CuCrZr-X. OpenSolids estimate from measured markers on log axes. The RRR predictions are excluded. 0.8 mm cold-rolled sheet, 0.71% Cr, 0.23% Zr. No UNS grade assigned. Rounded resampling grid, not the original test coordinates. Experimental uncertainty unresolved. Conventional rolled CuCrZr. No matching printed microstructure or process.
- **S06**  Chart estimate · resampled conductivity chart · J. Voňka, Brno University of Technology (2011), pp. 21–28, Fig. 3.4, CuCrZr-H. OpenSolids estimate from measured markers on log axes. The RRR predictions are excluded. 0.8 mm cold-rolled sheet, 0.71% Cr, 0.23% Zr. No UNS grade assigned. Rounded resampling grid, not the original test coordinates. Experimental uncertainty unresolved. Conventional rolled CuCrZr. No matching printed microstructure or process.
- **S07**  Chart estimate · resampled conductivity chart · J. Voňka, Brno University of Technology (2011), pp. 21–28, Fig. 3.4, CuCrZr-A. OpenSolids estimate from measured markers on log axes. The RRR predictions are excluded. 0.8 mm cold-rolled sheet, 0.71% Cr, 0.23% Zr. No UNS grade assigned. Rounded resampling grid, not the original test coordinates. Experimental uncertainty unresolved. Conventional rolled CuCrZr. No matching printed microstructure or process.
- **S08**  Digitized · steady state · Tensile properties and conductivities of a precipitation hardened and cold-rolled Cu-0.3Cr-0.1Zr alloy at cryogenic temperature. Umezawa, Fig. 7. Steady-state heat flow. Both temperature and conductivity are approximate chart readings. Use only the stated measurement interval. Conventional rolled CuCrZr. No matching printed microstructure or process.
- **S09**  Measured, digitized · differential scanning calorimetry · Tensile and thermal properties, and microstructural evolution of additive-manufactured CuCrZr alloy at elevated temperature. Xie et al., Fig. 2. XOY discs, heat-flow direction unreported. Interior points include digitized readings. This is a separate treatment from the conductivity series.
- **S10**  Measured, digitized · laser flash · Tensile and thermal properties, and microstructural evolution of additive-manufactured CuCrZr alloy at elevated temperature. Xie et al., Fig. 2. XOY discs, heat-flow direction unreported. Interior points include digitized readings. This is a separate treatment from the conductivity series.
- **S11, S12, S13, S14**  Typical · Aurubis, PNA 372, EN 2026 01, p. 1, physical properties. Specific heat listed at 20 °C. No numerical temperature for modulus, density or conductivity. Conductivity applies to soft material. Expansion is an interval mean. Stock CuCrZr. Printing and aging history unresolved.
- **S15, S17, S18**  Model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input. The source does not specify a printed condition.
- **S16, S19**  Constant model · Ferraiuolo et al. (2023), introduction and Tables 3–4, after Ref. 5. Literature model parameters. No verified manufacturing route, aging cycle, test method or uncertainty. The thermal expansion definition and reference temperature are unspecified. C18150 model input. The source does not specify a printed condition.

## Exact records and observations

These records cover the family across **all routes**. Check each condition before using it. Observations and review holds stay separate from reference calculations.

Select a reference ID for temperatures, units and sources.

| Reference ID and properties | Process and condition |
| --- | --- |
| [cucrzr-lpbf-bhandari](../material_sources.md#record-cucrzr-lpbf-bhandari)<br>k | **LPBF** · solution 1000 °C 9 h, cooling unspecified |
| [cucrzr-lpbf-ab-zheng](../material_sources.md#record-cucrzr-lpbf-ab-zheng)<br>k | **LPBF** · as-built |
| [cucrzr-lpbf-dat-zheng](../material_sources.md#record-cucrzr-lpbf-dat-zheng)<br>k | **LPBF** · direct age 490 °C for 60 min, air cooled |
| [cucrzr-lpbf-sat-zheng](../material_sources.md#record-cucrzr-lpbf-sat-zheng)<br>k | **LPBF** · 980 °C for 30 min, water quenched, aged 490 °C for 60 min, air cooled |
| [cucrzr-lpbf-st-zheng](../material_sources.md#record-cucrzr-lpbf-st-zheng)<br>k | **LPBF** · 980 °C for 30 min, water quenched |

| Specimen source, route and pack | Results |
| --- | ---: |
| [lc-candela](https://iris.unibs.it/retrieve/149bf76b-83ae-4733-8186-9f53bac9a858/2024-Candela%20INFN-Heat%20treatments%20of%20CuCrZr%20alloy.pdf) · LPBF · `cucrzr` | 40 (2 held) |
| [lc-xie](https://www.sciencedirect.com/science/article/pii/S2238785425027139) · LPBF · `cucrzr` | 35 (7 held) |
| [lc-zheng](https://mdpi-res.com/d_attachment/coatings/coatings-16-00705/article_deploy/coatings-16-00705.pdf) · LPBF · `experimental` | 9 (0 held) |
| [lt-kim](https://koreascience.or.kr/article/JAKO202423274140713.pdf) · LPBF · [`low-temperature`](../../docs/low_temperature.md) | 28 (0 held) |
| [lc-biffi](https://d-nb.info/1330136861/34) · LPBF · `tensile` | 6 (2 held) |
| [lt-han](https://mdpi-res.com/d_attachment/materials/materials-18-02648/article_deploy/materials-18-02648.pdf#page=6) · wrought · [`low-temperature`](../../docs/low_temperature.md) | 10 (0 held) |
| [lt-niu](https://public.magnet.fsu.edu/AToth/NSF%20publication%20access/2022/02%20Newly%20Entered%20Pubs%20February%202022/2022%20cited/2022_Cryogenic%20Temperature%20Properties.pdf#page=2) · wrought · [`low-temperature`](../../docs/low_temperature.md) | 6 (0 held) |
| [lt-umezawa](https://iopscience.iop.org/article/10.1088/1757-899X/102/1/012006/pdf) · wrought · [`low-temperature`](../../docs/low_temperature.md) | 77 (0 held) |

```python
import opensolids as osl

record = "cucrzr-lpbf-bhandari"
data = osl.describe(record)
print(list(data["properties"]))

tests = osl.observations.bundled()
groups = tests.discover(
    material="CuCrZr"
)
print(len(groups))
```

[← Inconel 625](inconel-625.md) · [All materials](README.md) · [CuCrZr as-built →](cucrzr-as-built.md)

[↑ Python example](#use-in-python) · [Machine index](../profiles.json) · [Source notices](../../NOTICE.md) · OpenSolids 0.8.0 · `08ca3e9756f0feca`
