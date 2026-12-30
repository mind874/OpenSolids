# LPBF AlSi10Mg thermal observations

[Stephen Akwaboa, Congyuan Zeng, Nigel Amoafo-Yeboah, Samuel Ibekwe and Patrick Mensah, *Materials* 16 (2023), 4920](https://doi.org/10.3390/ma16144920) report nine combinations of laser power and scan speed. This [observation catalog](observations.md) retains **105 original table cells and figure readings**. The data support inspection of particular tests. There is no continuous curve, property-provider fallback or design allowable.

## Inspect one conductivity marker

```python
from opensolids import observations as obs
from opensolids.units import UREG

db = obs.thermal()
test = db.get(condition_id="lc-akwaboa-7", property="k", temperature=UREG.Quantity(200, "degC"))
assert test.history["designation"] == "Al-100-0.2"
assert (test.value, test.unit, test.T_K) == (144, "W/(m*K)", 473.15)
assert test.uncertainty == 2 and "read-off" in test.uncertainty_kind
assert test.history["source_basis"] == "derived" and test.basis == "digitized"
print(test.history["figure"], test.source.doi)
for key, uid in test.history["input_row_ids"].items():
    if uid is None:
        print(key, "No separable source marker")
        continue
    row = db.get(uid)
    print(key, row.temperature_kind, row.T_K, row.value, row.unit, row.holds)
```

The measured inputs here are flash diffusivity and comparative heat capacity at 200 °C, plus a **room-temperature** helium density. Equation 1 multiplies these three quantities. The exported conductivity is the independently read Figure 2f marker. Recomputing with rounded inputs changes the number. Input links follow processing condition and temperature, with a separate density disc. They establish no one-to-one pairing of physical specimens.

## Coverage and methods

The [powder composition and process design](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf#page=2) identify AlSi10Mg powder, Mlab-cusing-R, argon, 100 µm hatch and 30 µm layers. Table 2 numbers the 50 W conditions 1–3, 75 W conditions 4–6 and 100 W conditions 7–9. In each group the scan speeds are 0.2, 0.4 and 0.6 m/s respectively. Each number identifies a process setting. Orientation, individual specimen identities and thermal sequence during testing are unspecified.

| Property | Records | Source and support | Uncertainty field |
| --- | ---: | --- | --- |
| `rho` | 9 | [Table 3](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf#page=5), helium pycnometry on 8 × 5 mm discs, RT only | Reported ± in g/cm³, type unspecified |
| `cp` | 36 | Figure 2b, molybdenum reference | Estimated reading tolerance 0.006 J/(g·K) |
| `diffusivity` | 32 | Figure 2d, Netzsch LFA 467 | Estimated reading tolerance 0.6 mm²/s |
| `k` | 28 | Figure 2f, derived in the paper | Estimated reading tolerance 2 W/(m·K) |

The [test protocol](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf#page=3) specifies 12.7 × 3 mm flash discs, 600 mesh SiC preparation, graphite coating and three samples per test temperature. For the graph rows, `n=3` records this protocol. The paper does not provide the raw replicate values or clarify each marker’s exact aggregation. The reading tolerances describe **digitization only**. Error bars were not transcribed. The tolerances cannot quantify specimen scatter, method uncertainty or propagated conductivity uncertainty.

[Figure 2](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf#page=4) uses the numbered settings on x. In the three right panels, the green downward triangle, blue upward triangle, red circle and black square denote 100, 200, 300 and 400 °C. The corresponding left panels concern Ti-6Al-4V and are excluded. Each graph row’s `history["figure"]` gives the original 1587 × 1946 JPEG digest, panel, symbol, coordinates, tick pairs and rounding. The origin is the upper left, with y increasing downward. For a tick pair at pixel positions `a, b` with values `u, v`, read `u + (pixel - a) * (v - u) / (b - a)`. The estimated tolerance covers a four-pixel vertical allowance and half the last rounded unit.

## Holds and gaps

The 16 distinct held rows are included by default. Hold counts overlap.

| Hold ID | Rows | Reason |
| --- | ---: | --- |
| `akwaboa-density` | 4 | Sample 3 has 2.715 ± 0.005 g/cm³ against the authors’ 2.7 reference. Open pores admitting helium may bias density. This affects one density and three conductivity markers. |
| `akwaboa-cp-label` | 13 | [Page 6](https://mdpi-res.com/d_attachment/materials/materials-16-04920/article_deploy/materials-16-04920.pdf#page=6) singles out sample 3 for low specific heat. In Figure 2b sample 2 is lower than sample 3 at all four temperatures. The plotted labels remain unchanged. Verify eight heat capacities and five dependent conductivity markers. |
| `akwaboa-input-gap` | 4 | For samples 1 and 2 at 100 and 200 °C, conductivity markers are visible but corresponding diffusivity markers are missing. Their input links contain `None`. |

There are no retained conductivity markers for samples 1 and 2 at 300 or 400 °C, or for 3, 5, 6 and 9 at 400 °C. No missing marker has been inferred from a product or division.

```python
gap = db.get(condition_id="lc-akwaboa-1", property="k", temperature=373.15)
assert gap.held and "akwaboa-input-gap" in gap.holds
assert gap.history["input_row_ids"]["diffusivity"] is None
assert not db.find(temperature=373.15, property="rho")
assert len(db.find(temperature="RT", property="rho")) == 9
```

## Reproduction and credit

© 2023 the authors. The [publication](https://www.mdpi.com/1996-1944/16/14/4920) is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). OpenSolids selected the AlSi10Mg data, digitized separable symbols, added SI units and reading tolerances, linked inputs and applied review holds. No source images are bundled. All 105 stable IDs also occur in the local research database. The review holds here were added after that snapshot. Counting both would duplicate the same observations.

From a checkout with the [matching local index](observations.md#optional-local-research-database), run `python -B tools/thermal_observations.py`. The builder checks the source identity, table controls, all 96 markers, SI conversions, input associations, holds and pack bytes. For all 24 complete input sets the calculated product differs by less than 0.5% from its conductivity marker. That arithmetic check cannot resolve sample labeling or density bias.

With an archived PDF at `.research-work/light_copper/al_k.pdf` and PyMuPDF available, `python -B tools/thermal_observations.py --raw .research-work` also checks the PDF and figure hashes, rights notice, processing labels, nine density pairs and every retained marker’s central color. Neither PyMuPDF nor the raw file is required to use the catalog.
