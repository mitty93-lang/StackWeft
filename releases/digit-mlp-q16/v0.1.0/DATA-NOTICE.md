# Data attribution

E. Alpaydin and C. Kaynak (1998). Optical Recognition of Handwritten Digits [Dataset]. UCI Machine Learning Repository. DOI: https://doi.org/10.24432/C50P49.

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [UCI dataset page](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits).

Exact sources, retrieved 2026-12-12 UTC:

- https://archive.ics.uci.edu/ml/machine-learning-databases/optdigits/optdigits.tra — SHA-256 `e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd`
- https://archive.ics.uci.edu/ml/machine-learning-databases/optdigits/optdigits.tes — SHA-256 `6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8`

The holdout packet contains the exact UCI test file compressed with gzip and encoded in base64. `pixels-example.json` is a converted row from that file. Training code reads the two original assets, checks hashes and pixel ranges, removes duplicate rows and cross-split duplicates if present, separates validation deterministically, and scales integer features. StackWeft’s code and published weights use the accompanying MIT license; upstream data retains CC BY 4.0.

StackWeft project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
