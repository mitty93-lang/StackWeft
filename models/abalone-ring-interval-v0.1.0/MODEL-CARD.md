# Abalone Ring Interval v0.1.0

**Historic shell measurements · Four disjoint geometry splits · Complete INT16 model**

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

| Split / comparison | Records | MAE (rings) |
|---|---:|---:|
| Train / compact candidate | 2,338 | 1.488 |
| Validation / compact candidate | 608 | 1.483 |
| Held out / compact candidate | 585 | 1.517 |
| Held out / linear ridge | 585 | 1.595 |

The nominal 90% interval used a separate 646-record calibration split. On test it covered 526/585 measurements (89.9%) with a half-width of 3.337 rings. Coverage by recorded group: F 165/189, I 180/194, M 181/202. These are observed estimates, not guarantees.

Quadratic ridge uses a validation-selected penalty of 10.0. INT16 reduces raw coefficient size from 440 to 110 bytes; the largest validation prediction shift was 0.002674 rings rounded up. Full weights contain all 55 coefficients, normalizer, feature order and interval radius. The model estimates shell rings, not chronological age.

[Abalone, Nash et al.](https://doi.org/10.24432/C55C7W) · CC BY 4.0. Code and weights MIT. [Data notice](https://github.com/mitty93-lang/StackWeft/blob/bdb55a6876914c20232985f4af11b6ca51263690/releases/abalone-ring-interval/v0.1.0/DATA-NOTICE.md) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/bdb55a6876914c20232985f4af11b6ca51263690/releases/abalone-ring-interval/v0.1.0/verified-run/evaluation.json). Training: NumPy 2.3.5, Python 3.12.16, Linux x86-64 CPU.

Inference: `python inference.py verified-run/weights.json verified-run/example.json`.

[Source](https://github.com/mitty93-lang/StackWeft/tree/bdb55a6876914c20232985f4af11b6ca51263690/releases/abalone-ring-interval/v0.1.0) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/bdb55a6876914c20232985f4af11b6ca51263690/releases/abalone-ring-interval/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/bdb55a6876914c20232985f4af11b6ca51263690/releases/abalone-ring-interval/StackWeft-abalone-ring-interval-v0.1.0.zip)

Weights SHA-256: `1936693823bc0260d6c012b971892b3d3cebf7d490a9a5819020ba5020c8b0b0`  
ZIP SHA-256: `29a72b0c364000dd378abaa5a3a60da32d1445bc04d27180b40818adce86705e`
