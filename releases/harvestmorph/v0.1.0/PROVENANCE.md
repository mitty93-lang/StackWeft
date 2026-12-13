# Data and reproducibility

[Cinar, I. & Koklu, M. (2019), Classification of Rice Varieties Using Artificial Intelligence Methods](https://doi.org/10.18201/ijisae.2019355381). Dataset: [Rice (Cammeo and Osmancik)](https://doi.org/10.24432/C5MW4Z), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). All seven measurements derive from photographed real rice grains. The example copies measured values, preserves the reference labels, converts the ARFF rows to CSV, and adds demonstrative identifiers only. Those identifiers do not enter training.

1. [Download the exact UCI ZIP](https://archive.ics.uci.edu/static/public/545/rice+cammeo+and+osmancik.zip) (171,738 bytes; SHA-256 `fe94e42046b829de21b92b0ffb6a22774fde021328cae799faa802a14e8dbed9`).
2. Run `python harvestmorph.py train /path/to/source.zip --out reproduced`. The trainer enforces both the ZIP and the contained `Rice_Cammeo_Osmancik.arff` SHA-256 `1af97883100c89de2ea2972f7a28d428f4f1c14711a61defc0b0569e9eb65665`.
3. Compare `reproduced/weights.json` and `reproduced/evaluation.json` to the package's `verified-run/` copies. The exported weights contain both complete fitted predictors.

The package uses only Python standard library. The selected model computes regularized two-class covariance scores over the same seven source features; regression tests mutate copied measured rows to check expected error paths, not to create new training observations.
