# ClimateIndex v0.1.0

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
