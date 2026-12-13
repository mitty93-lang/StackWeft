# Airfoil Noise Regressor v0.1.0

**Grouped wind-tunnel benchmark · Complete compact coefficients · CPU**

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

| Split / method | Records | MAE (dB) | RMSE (dB) |
|---|---:|---:|---:|
| Training / compact ridge | 908 | 1.395 | 1.842 |
| Validation / compact ridge | 294 | 2.237 | 3.425 |
| Held out / compact ridge | 301 | 2.248 | 2.991 |
| Held out / linear baseline | 301 | 3.829 | 5.025 |

The validation groups selected fourth-degree terms and ridge penalty 0.3. Binary32 coefficients require 504 raw bytes rather than 1,008, excluding normalization and JSON overhead. The release includes all learned coefficients, train-only normalization, exact feature units, log transforms and the polynomial basis definition. On validation, conversion changed a prediction by at most 0.00000714 dB. The held-out groups test new combinations of experimental settings within this dataset, not other airfoils, sites or operating conditions.

[Airfoil Self-Noise, Brooks, Pope and Marcolini](https://doi.org/10.24432/C5VW2C) · CC BY 4.0. MIT software and model coefficients. [Data notice](https://github.com/mitty93-lang/StackWeft/blob/d88af1bbddc56aed8aba973d7410b4965e8ef265/releases/airfoil-noise-regressor/v0.1.0/DATA-NOTICE.md) · [Evaluation and split hashes](https://github.com/mitty93-lang/StackWeft/blob/d88af1bbddc56aed8aba973d7410b4965e8ef265/releases/airfoil-noise-regressor/v0.1.0/verified-run/evaluation.json).

Inference: `python inference.py verified-run/weights.json verified-run/example.json`. Recorded training used CPython 3.12.16, NumPy 2.3.5, single-threaded BLAS on Linux x86-64.

[Source](https://github.com/mitty93-lang/StackWeft/tree/d88af1bbddc56aed8aba973d7410b4965e8ef265/releases/airfoil-noise-regressor/v0.1.0) · [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/d88af1bbddc56aed8aba973d7410b4965e8ef265/releases/airfoil-noise-regressor/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/d88af1bbddc56aed8aba973d7410b4965e8ef265/releases/airfoil-noise-regressor/StackWeft-airfoil-noise-regressor-v0.1.0.zip)

Weights SHA-256: `ec0764060bfbc266ae1642cefffa093e9f343adb58888e1bfecdc29245b5d3b6`  
ZIP SHA-256: `96a9b9ae11578fc47a0969bd55ba557bf1287ce5a088a9c80b9f1c0912b9f53b`
