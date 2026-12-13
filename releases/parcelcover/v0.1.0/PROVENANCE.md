# Provenance and exact retraining

Johnson, B. (2013). [Urban Land Cover](https://doi.org/10.24432/C53S48). UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The example copies one genuine official test row per label, preserves the published measurement values, and normalizes CSV line endings. There are no synthetic segments or fabricated measurements. Audit tests perturb rows only to exercise error handling.

1. Download the [pinned UCI ZIP](https://archive.ics.uci.edu/static/public/295/urban+land+cover.zip), 144,090 bytes SHA-256 `277a27000a4a4b593f655595b92904ccb30ece48b8bb2a35cf5d3854d7204f79`.
2. Verify `training.csv` SHA-256 `b4b6e7333acee92c90e290bb10879d993626b1d6a695487bc8f3b48846af052f` and `testing.csv` SHA-256 `23d16543928c78a2b54bfff3a7d2260723115dc4e9e1c62ad4a946e6f53e55dd` automatically with `python parcelcover.py train /path/to/source.zip --out reproduced`.
3. Compare `reproduced/weights.json` and `reproduced/evaluation.json` to their matches in `verified-run/`. These are the entire estimator and the frozen holdout results.

Use the pin because the dataset listing records a December 2024 field-name correction. The table header has 148 fields total: one class label and 147 measurements. The archive contains no coordinates or source images. Same-scene features can be correlated even after exact cross-split vectors are removed; this is not geographic validation.
