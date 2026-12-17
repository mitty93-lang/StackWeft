# ClimateIndex v0.1.1

ClimateIndex gives science educators, analysts, and data librarians a way to share an exact historical climate time slice with its source attached. It bundles the official NOAA monthly contiguous-US mean temperature CSV, checks units and continuity, and makes an export a second person can verify against the same file. Its included reference model adds a fitted national historical comparison to a slice without changing the original observations.

```sh
python climateindex.py catalog
python climateindex.py slice 2023-10 2024-03 --reference > recent.json
python climateindex.py check recent.json
python -m unittest -v
```

Use a plain slice without `--reference` to export any recorded month from 1895 through 2024. The reference works only on the frozen 2010–2024 evaluation range and only with the exact input snapshot used to train it. Other exports can be supplied with `--data`; use `--sha256` to require a known pin. The inputs must be this NOAA series and declare Fahrenheit. The local verification compares the full stored JSON against the indicated source and included model, even if the row hash was recomputed.

[Model card](MODEL-CARD.md) · [Source and data rights](PROVENANCE.md) · [Frozen weights](verified-run/weights.json)

Attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Audit a later NOAA release

`python climateindex.py vintage-audit > comparison.json` independently
checks the archived source, the NOAA 1895–2025 dataset and a separate
January–December 2025 query from NOAA. It produces exact overlap/revision
counts and six frozen reference-method comparisons on the 12 newly
available months. `python climateindex.py vintage-verify comparison.json`
recomputes the exact receipt. The historical reference and all normal
commands retain the published default and original date guard.

Observed result: all 1,560 shared monthly values matched, and both NOAA
queries supplied the same 12 added values. On those months, the preselected
pooled trend MAE was 1.97895513 °F versus 1.94579550 °F for the frozen
40-year monthly trend. The shipped coefficients and default are unchanged. The comparison covers the twelve months of 2025.
