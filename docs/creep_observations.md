# Creep tests on additively manufactured IN718

The [observation catalog](observations.md) preserves **12 reported load cases** across six material conditions. Each case has three results, including one time to rupture. The 36 rows include seven review holds. Use these observations to inspect the published experiments. They provide no fitted law, service-life prediction or design allowable.

## Retrieve a load case

```python
from opensolids import observations as obs
from opensolids.units import UREG

db = obs.creep()
at_590 = db.find(route="LPBF", temperature=UREG.Quantity(590, "degC"))
case = {r.property: r for r in at_590 if r.loading["stress_MPa"] == "500"}
life = case["creep_rupture_time"]
assert (life.value, life.unit) == (164.67, "h")
assert (life.value_SI, life.unit_SI) == (592812, "s")
assert life.history["stress_Pa"] == 500_000_000
assert {r.history["case_id"] for r in case.values()} == {"dur-lpbf-590-500"}
assert len(db.find(property="creep_rupture_time", event_observed=True)) == 12
assert len(db.find(held=True)) == 7
```

`loading["stress_MPa"]` preserves the reported tensile stress under constant load. True stress histories are unavailable. `event_observed=True` refers to rupture for the entire case. Count distinct `history["case_id"]` values, or select just `creep_rupture_time`. OpenSolids assigns these case IDs for grouping. The papers lack a complete specimen and replicate inventory, so `specimen_id`, `n` and per-result uncertainty remain unset.

## LPBF, horizontal X

[Borges et al., Table 2, p. 9](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf#page=9) reports seven cases for `dur-718-lpbf-x`. The authors tested at 590 and 620 °C under 500 and 550 MPa, and at 650 °C under 450, 500 and 550 MPa. No result is tabulated for 590 °C under 450 MPa.

The [methods and Figure 3](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf#page=3) describe machined round bars loaded perpendicular to build Z. **DA means double aged** after solution treatment at 1095 °C for one hour and water cooling. Aging at 720 and 620 °C took eight hours each, with air cooling after each step. Figure 3 omits dimensional units. The authors used ASTM E139, a Kappa 10DS and LVDT extensometry.

- `primary_creep_time` records the authors’ primary-stage duration in hours. Both time properties convert to seconds.
- `steady_creep_rate` is a linear fit over the minimum-slope portion of the strain history. Divide the published inverse hours by 3600 for inverse seconds. The catalog retains the printed rate units in Table 2 and Figures 10–11. It flags the separate strain-scale issue and omits failure strain. At 650 °C and 500 MPa, Table 2 prints 0.0463 under a percent header while [p. 10](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf#page=10) gives 4.63%.
- **`creep-anomaly`** holds all six results at 620 °C. Raising the reported stress from 500 to 550 MPa coincides with longer life (20.02 to 34.71 h) and a lower steady rate (2.64 × 10⁻³ to 1.35 × 10⁻³ h⁻¹). The [authors discuss this unreplicated reversal on pp. 10–11](https://www.mdpi.com/2075-4701/16/6/641). The catalog preserves the published assignments.

## EB-PBF, parallel to build

[Palleda et al., Tables 2–3](https://www.mdpi.com/2075-4701/12/3/446) report five EB-PBF cases at 650 °C and 650 MPa. The cast and wrought control is excluded. [Section 2](https://mdpi-res.com/d_attachment/metals/metals-12-00446/article_deploy/metals-12-00446.pdf#page=2) describes a 19.6 mm gauge, 2.5 × 3.0 mm section, RT-20 machine and LVDT. Specimens heated at 10 °C/min and soaked for 30 minutes. The ±2 °C control limit concerns test temperature. It does not quantify scatter in the results.

| Condition ID | Treatment before the common aging sequence |
| --- | --- |
| `dur-718-eb-ab` | As built. No aging. |
| `dur-718-eb-da` | **Direct aged**. No solution step. |
| `dur-718-eb-sa` | Solution at 980 °C for 1 h. |
| `dur-718-eb-hsa` | Homogenize at 1095 °C for 1 h, then solution at 955 °C for 6 h. |
| `dur-718-eb-ha` | Homogenize at 1095 °C for 1 h. |

Each solution and homogenization step ends in air cooling. The four aged conditions share 720 °C for 8 h, furnace cooling to 620 °C, 10 h at 620 °C and air cooling. Use `history["heat_treatment"]` for the ordered steps. Temperature lookup matches the test setpoint only. Comparing the two publications changes stress, treatment and orientation along with manufacturing route.

- `minimum_creep_rate` uses the [Table 3](https://mdpi-res.com/d_attachment/metals/metals-12-00446/article_deploy/metals-12-00446.pdf#page=8) multiplier of 10⁻⁸ s⁻¹. Both `value` and `value_SI` already include it. The DA coefficient 0.15 therefore gives 1.5 × 10⁻⁹ s⁻¹. No fit interval is specified. The SA and HSA rates retain the labels from Tables 2–3 and Figure 10. A flag records the different labels STA in Figure 8b and HT in §3.2. Neither becomes an alias.
- **`creep-check`** holds HA `creep_elongation` only. Table 3 gives 9.64% (0.0964 in SI), while §3.2 gives 9.66%. The latter appears in `history["section_3_2_elongation_pct"]`. No averaging or substitution was applied.

## Credit and reproduction

- [Daniel Augusto de Souza Borges, Gisele Fabiane Costa Almeida, Suzana Noronha Ferreira Ribeiro, Gleicy de Lima Xavier Ribeiro, Paulo Henrique Tedardi do Nascimento, Rodolfo Luiz Prazeres Gonçalves, Carlos Roberto Camello Lima, Marcos Massi and Antônio Augusto Couto, *Metals* 16 (2026), 641](https://doi.org/10.3390/met16060641).
- [Thaviti Naidu Palleda, Santhosh Banoth, Yen-Ling Kuo and Koji Kakehi, *Metals* 12 (2022), 446](https://doi.org/10.3390/met12030446).

Both articles link [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) on page 1. OpenSolids selected and reorganized results, added case keys, linked loading and thermal histories, expanded powers of ten, converted units and attached review flags. Each source includes its PDF URL, SHA-256 and credit. The PDFs are excluded from the package.

All 36 IDs already occur in the [local research index](observations.md#optional-local-research-database). Both copies represent the same results and preserve the same holds. From a checkout with the verified index, `python -B tools/creep_observations.py` checks the archive rows and pack bytes without writing. For the additional PDF audit, place the [Borges PDF](https://mdpi-res.com/d_attachment/metals/metals-16-00641/article_deploy/metals-16-00641.pdf) and [Palleda PDF](https://mdpi-res.com/d_attachment/metals/metals-12-00446/article_deploy/metals-12-00446.pdf) at `.research-work/durability/lpbf.pdf` and `.research-work/durability/ebm.pdf`. With PyMuPDF available, run `python -B tools/creep_observations.py --raw .research-work` to check the original hashes, licenses, methods, table positions, temperatures, units and values. `--write` regenerates only the matching pinned `creep.json`.
