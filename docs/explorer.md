# Offline materials explorer

[Field guide](../materials/profiles/README.md) · [Python](profiles.md) · [Source data](../materials/README.md)

Run `opensolids explore` or download [explorer.html](../materials/explorer.html) and open the saved file. The wheel includes the same page. No server, network connection or separate data folder is needed. External citations open only on request.

```sh
opensolids explore "AlSi10Mg" --url-only
opensolids explore obs:lt-cucrzr-lpbf-da --url-only
```

## Compare heat treatments

1. Select **All routes** and search for `CuCrZr`. Choose the alloy. Open **More filters** and choose LPBF. Use a property filter for conductivity.
2. Select two to four entries from the Kim study. The ID endings `ab`, `da`, `sa` and `saa` denote as-built, direct-aged, solution-annealed and solution-annealed plus aged. Choose **Compare**.
3. Probe **77 K**. Change the display units or temperature scale as needed. At **200 K** only the direct-aged series of these four has conductivity. Compare does not fill a missing reading.
4. Toggle **Source points** and **Reported spread**. A marker may be a measurement, a fitted table value or a chart reading. Check the source and method. Whiskers and bands use only the stated measure. No band means no displayable uncertainty.
5. Copy the Python call or download the property CSV. Use **Snapshot JSON** to save the selected condition and its provenance for [restoration](profiles.md#save-and-restore).

[![Four printed CuCrZr treatment groups, with overlapping symbols on some series.](assets/plots/cucrzr-lpbf-cold.svg)](assets/tables/cucrzr-lpbf-cold.csv)

To compare results without an assigned test temperature, choose a **Nominal** property and clear the temperature filters. For example, select **Nominal · Density** and compare printed Al6061 treatments in the Yilmaz study. Their chart places one marker per condition on the property axis. For a Hayward 316L transverse fit, expand **Dynamic stiffness** in the source panel for the 6 × 6 matrix and three directions.

## Inspect a test

Select **All routes** and choose **Stress–strain tests** in the property filter. Open CuCrZr and compare the 0, 10 and 20 h exposures at 800 K. Select a point’s tooltip for its plotted coordinates. The [two-temperature figure](../examples/plots.md#hot-cucrzr-tension) has a CSV with all six series. For the NIST IN625 bars, choose a specimen from the list. The page link keeps your selection. The plot CSV saves the visible tests. The condition snapshot keeps every available test for that condition.

Choose **Tensile rate fits** to compare annealed and 47% cold-rolled GRCop-84 sheet. Switch between the two reported temperatures and probe a strain rate in 1/s. The horizontal axis is logarithmic. Markers and **Fit CSV** give the fitted values at the authors’ nominal test rates. The [source and Python calls](mechanics.md#grcop-84-strain-rate-fits) explain the different bounds.

**Fatigue tests** and **Creep tests** open the individual loading records. A lower bound marks a censored endpoint. The CSV keeps the original loading fields and any withheld properties. Filter on a single temperature by entering the same kelvin value in both boxes. Discrete tests cannot satisfy a continuous interval. See [mechanical tests](mechanics.md).

## Check coverage

To find matches before choosing a condition, select **All routes**, then **Transient conduction** under **Analysis inputs**. Open **More filters** and enter 400 and 700 K. The list now shows only conditions with continuous k, cp and density throughout the window. Without a range the inputs must share at least one temperature. Check the source and model label. Choose a result and use **Check coverage** to carry the inputs and range into the report.

Open **Coverage** or use **Check coverage** on a condition. Enter a range in kelvin and select the required properties. Read common support and the individual analysis results separately. Leave **Require continuous support** on for a solver that can visit intermediate temperatures. Turning it off checks the endpoints only. The CSV and JSON show where support ends and flag reported phase transitions reached or exceeded by the window.

The **Browse data** tab retains the original references, observation rows, methods and review holds. Its evidence grid counts distinct temperatures across groups. Only the selected condition's interval check describes numerical support for the requested simulation. For a single search in a script use the [CLI](profiles.md#use-with-scripts-and-assistants).
