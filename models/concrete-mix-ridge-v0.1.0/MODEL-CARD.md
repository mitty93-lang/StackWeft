# Concrete Mix Ridge · v0.1.0

**STACKWEFT MODEL LIBRARY** · **Materials regression** · **Complete int16 weights** · **CPU inference**

**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

[Weights](https://github.com/mitty93-lang/StackWeft/blob/5679cd30b4f9628579f1869c5a3cea8bbcc7c9c2/releases/concrete-mix-ridge/v0.1.0/verified-run/weights.json) · [Full ZIP](https://github.com/mitty93-lang/StackWeft/blob/5679cd30b4f9628579f1869c5a3cea8bbcc7c9c2/releases/concrete-mix-ridge/StackWeft-concrete-mix-ridge-v0.1.0.zip) · [Source](https://github.com/mitty93-lang/StackWeft/tree/5679cd30b4f9628579f1869c5a3cea8bbcc7c9c2/releases/concrete-mix-ridge/v0.1.0) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/5679cd30b4f9628579f1869c5a3cea8bbcc7c9c2/releases/concrete-mix-ridge/v0.1.0/verified-run/evaluation.json) · [Dataset notice](https://github.com/mitty93-lang/StackWeft/blob/5679cd30b4f9628579f1869c5a3cea8bbcc7c9c2/releases/concrete-mix-ridge/v0.1.0/DATA-NOTICE.md)

## Task and architecture

Estimate historical concrete compressive-strength measurements in MPa from seven ingredient quantities and age. Train-only standardization and a log-age transform feed degree-2 polynomial ridge regression. Validation selected λ = 0.1. Encoded coefficients occupy 90 raw bytes versus 360 for float64. The weight file also carries the scale and normalization values.

## Measured results

| Split | Rows | Mix groups | MAE (MPa) | RMSE (MPa) | Linear baseline MAE |
|---|---:|---:|---:|---:|---:|
| Train | 689 | 299 | 4.221104 | 5.536024 | 8.083665 |
| Validation | 158 | 64 | 4.182222 | 5.545236 | 8.198466 |
| Test | 158 | 65 | 5.530845 | 7.527939 | 8.686973 |

75% smaller raw coefficient payload; maximum validation prediction difference from float64 was 0.006874 MPa. The split held out entire exact ingredient recipes. This tests generalization within one historical dataset and does not establish performance for other materials, vendors or regional standards. Do not use it to certify construction, substitute for materials tests, or approve a mix.

## Data and reproducibility

[I-Cheng Yeh, UCI Concrete Compressive Strength](https://doi.org/10.24432/C5PK67), CC BY 4.0. The distribution preserves the licensed 1,030 numeric observations. Training removes 25 exact duplicates. All 428 recipe groups are assigned once; hashes and runtime are in the evaluation receipt. Source and weights are MIT. Inference runs in Python 3.10+ without packages. Training used NumPy 2.3.5 on CPU. See the package README for commands.

```sh
python inference.py verified-run/weights.json verified-run/example.json
```

Weights SHA-256: `ccb2ea4ee890ec929820f0e0c221ab3b1fab38a4af635d94c3ed9c3d16f8734e`  
ZIP SHA-256: `6b261fb6b316edd3026e8c88a5d41b96c0c802813d2e65bfb5581e273e6d8a65`
