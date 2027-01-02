# OpenSolids artwork

[![OpenSolids · Materials field guide](opensolids.svg)](../../../README.md)

The [field guide banner](opensolids.svg) pairs a cream wordmark with three racing stripes on navy. The lettering is drawn as paths, including the orange dot over the “i”. The subtitle uses bold, widely spaced monospace type.

[<img src="stripes.svg" width="48" alt="OpenSolids racing stripes">](stripes.svg)

Use the [square icon](stripes.svg) for browser tabs and small navigation links. The [offline explorer](../../../materials/explorer.html) embeds the wordmark and icon so they work without a network connection.

## Navigation

| [![Additive](additive.svg)](../../../materials/profiles/README.md#additive-manufacturing) | [![Conventional](stock.svg)](../../../materials/profiles/README.md#conventional-products) | [![Properties](properties.svg)](../../../materials/profiles/properties.md) |
| --- | --- | --- |

Keep the labels with the colors. The [gallery](../../../materials/profiles/README.md) uses [surface illustrations](../materials/README.md) for navigation. The plot generators draw the curves and points from the library.

| Color | Use |
| --- | --- |
| Navy `#0C283E` | Banner and icon background |
| Cream `#FFF5DB` | Wordmark and subtitle |
| Orange `#FF792E` | First stripe |
| Light orange `#FF9250` | Additive manufacturing |
| Gold `#FFCF65` | Second stripe and property comparisons |
| Turquoise `#80D8C9` | Third stripe and conventional profiles |

## Worked examples

The [plot gallery](../../../examples/plots.md) uses the same palette on GitHub and PyPI. The [catalog generator](../../../tools/profile_catalog.py) and [plot code](../../../tools/guide_plots.py) build eight figures from library lookups and the coverage matrix. New comparisons include [CSV tables](../tables) with source rows. Keep units, symbols, series labels, source credits and a text alternative with each chart.

## Updating the artwork

The banner contains the source groups `wordmark` and `stripes`. After editing it, run both commands from the repository root to refresh the icon, profile pages and explorer.

```sh
python tools/profile_catalog.py
python tools/catalog_explorer.py
```

Add `--check` to both commands to verify generated files without writing them.
