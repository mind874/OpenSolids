# Hot tensile and creep tests on 316L

Ávila Calderón and colleagues [tested LPBF and hot-rolled 316L](https://doi.org/10.1016/j.msea.2021.142223) at **600 and 650 °C**. The [observation catalog](observations.md) contains 30 tensile results from eight pieces and 60 creep results from twelve others. One minimum creep rate carries a review hold. These are individual observations at the tested conditions. They do not define a strength curve, creep law or design allowable.

## Find a proof strength

```python
from opensolids import observations as obs
from opensolids.units import UREG

db = obs.service()
query = dict(condition_id="ht-lpbf-tension", property="sigma_y")
pieces = db.find(**query, temperature=UREG.Quantity(600, "degC"))
assert {r.specimen_id: r.value for r in pieces} == {"1": 315, "2": 323, "3": 316}
assert pieces[0].history["group_summary"] == {
    "n": 3, "reported_mean": 318, "reported_sd": 4, "unit": "MPa"
}
single = db.get(**query, temperature=923.15)
assert single.value_SI == 282e6 and single.history["group_summary"] is None
```

The paper numbers pieces **within** a route, test type and temperature. Use `history["case_id"]` to group all outputs of one physical test. Selecting by piece number alone can return different tests. Each row has `n=1`. No individual measurement uncertainty is supplied.

| Condition | Load direction | Manufacture before machining |
| --- | --- | --- |
| `ht-lpbf-tension`, `ht-lpbf-creep` | Parallel to build Z | Vertical LPBF prisms, SLM 280 HL in argon, 275 W, 700 mm/s, 0.12 mm hatch, 50 µm layers and 90° rotation. Partial stress relief on plate at 450 °C for four hours in argon, then furnace cooling. |
| `ht-hr-tension`, `ht-hr-creep` | Parallel to rolling | 20 mm hot-rolled sheet, solution annealed at 1100 °C and water quenched. |

[Sections 2.1–2.3 and Table 1](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf#page=2) describe specimens machined from the center of the stock. Each material has a single chemical analysis for all its pieces. The two compositions differ. Keep the LPBF and wrought conditions separate. The LPBF process and nine measured concentrations agree with other BAM records, so the conservative validation block remains `dur-bam`. This match cannot identify a common lot or specimen.

## Tensile results

[Table 2, page 6](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf#page=6) reports 0.2% proof strength (`sigma_y`), ultimate tensile strength (`sigma_uts`), elongation (`elongation`) and reduction of area (`reduction_of_area`). The authors measured dimensions before and after fracture. They used DIN EN ISO 6892-2, 6 mm diameter ground cylinders with a 36 mm parallel section, and a 21 mm extensometer. After roughly three hours of heating and 70 minutes soaking, the initial strain rate was 7 × 10⁻⁵ s⁻¹. Around 20% strain, where feasible, control switched to crosshead speed at 0.00252 mm/s.

- **600 °C** · Three tests per material. The first rolled specimen has no ductility entries. Its two strength entries remain. For those rolled ductility groups `group_n` is two while `tests_at_temperature` is three. Each available result carries its group's published mean and SD in the source unit. Repeated summaries describe the same group. Count it once.
- **650 °C** · One test per material. No mean or scatter is assigned.

## Compare two rupture observations at the same initial stress

```python
from opensolids import observations as obs

db = obs.service()
times = db.find(property="creep_rupture_time", temperature=873.15)
pair = [r for r in times if r.loading["stress_MPa"] == "225"]
assert {r.condition.route: r.value for r in pair} == {"LPBF": 260, "wrought": 4287}
assert all(r.unit == "h" and r.event_observed for r in pair)
for r in pair:
    print(r.history["case_id"], r.loading["stress_at_min_rate_MPa"], r.value_SI)
```

[Table 3, page 10](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf#page=10) gives one test at each combination of route, temperature and initial stress. The five quantities from each test share the same `loading` and rupture status. There are twelve observed ruptures. The authors used DIN EN ISO 204:2019-04, ground cylinders of 8 mm diameter and 60 mm parallel length, a 50 or 52 mm extensometer, about 2.5 hours of heating and a 90 minute soak. Force stayed constant. The initial nominal stress and [calculated stress at minimum rate, Equation 9 and Table 4](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf#page=17), describe different points in the test.

| Property | Reported quantity and handling |
| --- | --- |
| `creep_rupture_time` | Hours to rupture, converted to seconds in `value_SI`. |
| `minimum_creep_rate` | Authors' fitted rate. The printed coefficient is in `history["printed_coefficient"]`. Both `value` and `value_SI` already include the 10⁻⁸ s⁻¹ factor. |
| `initial_loading_strain` | Strain at the end of loading, including the elastic contribution. |
| `creep_strain` | Time-dependent component excluding the initial strain, as defined by Equation 1. |
| `creep_reduction_area` | Reduction of area after rupture. All creep fractures were outside the extensometer gauge. Elongation after rupture was unavailable. |

Strain and area reduction are recorded as percentages and converted to fractions in SI.

**Acquisition gap.** [Page 7 and Figure 4](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf#page=7) report missing data around 150 hours at 650 °C and 200 MPa. Only the rolled test lasted that long, with rupture at 640 hours. The LPBF specimen ruptured at 42 hours. The catalog flags all five results for rolled piece 1 at 650 °C. Its fitted minimum rate of 5.0 × 10⁻⁸ s⁻¹ carries the `avila-rate-gap` hold until the fit interval and handling of missing samples can be verified. The paper reports the rupture directly.

The fitted exponents in Table 4 are excluded. For example, a log–log least-squares fit of the displayed rolled 600 °C rates against stress at minimum rate gives 15.3614, while the published exponent is 15.3. The unrounded inputs are unavailable.

## Review and credit

[Luis Ávila Calderón, Birgit Rehmer, Sina Schriever, Alexander Ulbricht, Leonardo Agudo Jácome, Konstantin Sommer, Gunther Mohr, Birgit Skrotzki and Alexander Evans, *Materials Science and Engineering A* 830 (2022), 142223](https://doi.org/10.1016/j.msea.2021.142223). The [BAM repository record](https://opus4.kobv.de/opus4-bam/frontdoor/index/index/docId/53937), [URN](https://nbn-resolving.org/urn:nbn:de:kobv:b43-539373) and [publisher PDF](https://opus4.kobv.de/opus4-bam/files/53937/1-s2.0-S0921509321014878-main.pdf) identify the article. The record and PDF page 1 specify [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). OpenSolids selected and reorganized the data, linked tests with chemistry and loading, converted to SI and added review flags. No source figures or PDFs are bundled.

The historical [local index](observations.md#optional-local-research-database) retains the original `ss316l-avila` hold for lack of archived bytes. The packaged review supersedes that hold only for these 90 stable IDs after checking the rendered tables, methods and source units. All 90 also occur in the local index. The separate Lee DED data remain outside this pack.

From a checkout with the matching local index, run `python -B tools/service_observations.py` to check all nonblank specimen results, group statistics, chemistry, stresses, conversions and package bytes. For an additional source check put the publisher PDF at `.research-work/316-review/avila.pdf` and run `python -B tools/service_observations.py --raw .research-work` with PyMuPDF installed. This verifies SHA-256 `721677a24a9707b79ecb8790e95001cd31b3c8f76c814d497c86dfae991f119f`, the license, DOI, gap and fracture statements, and the original cell order and column positions in Tables 1–4.
