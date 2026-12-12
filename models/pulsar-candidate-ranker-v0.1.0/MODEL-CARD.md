# Pulsar Candidate Ranker v0.1.0

**HTRU2 · CPU inference · Complete int16 weights · Historical benchmark**

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

## Evaluation

| Split / method | Records | True positives | False positives | F1 |
|---|---:|---:|---:|---:|
| Train / int16 | 10,789 | 832 | 110 | 0.8640 |
| Validation / int16 | 3,494 | 253 | 39 | 0.8650 |
| Held out / int16 | 3,615 | 302 | 47 | 0.8495 |
| Held out / excess-kurtosis threshold | 3,615 | 291 | 26 | 0.8571 |

The model found 11 more held-out pulsars than the baseline and raised 21 more false positives. Keep the baseline if F1 is the criterion. The int16 model matched all 3,494 float-model validation decisions. Raw coefficient storage fell from 1,032 to 258 bytes; edge tables and JSON serialization are not part of that comparison.

## Model and data

Sixteen training quantile bins per feature; the regularized model jointly fits one coefficient per bin and a bias. The artifact holds all coefficients, bin edges, feature order, scale and threshold. The single-feature baseline and model thresholds were set only on validation. The model is intended for reproducing candidate triage on historical HTRU2, not ranking candidates from untested surveys. The score is not a calibrated probability.

Dataset: [R. J. Lyon, HTRU2 v1](https://doi.org/10.6084/m9.figshare.3080389.v1) · CC BY 4.0. Code and coefficients: MIT. The exact source archive, transformations and split fingerprints are recorded in the [data notice](https://github.com/mitty93-lang/StackWeft/blob/1c1ae8506ecd76cb720045cb56fa144a70f253c0/releases/pulsar-candidate-ranker/v0.1.0/DATA-NOTICE.md) and [evaluation](https://github.com/mitty93-lang/StackWeft/blob/1c1ae8506ecd76cb720045cb56fa144a70f253c0/releases/pulsar-candidate-ranker/v0.1.0/verified-run/evaluation.json).

Python 3.10+ standard library. Training ran on Linux x86-64, CPython 3.12.16. Reproducible entry point: `python inference.py verified-run/weights.json verified-run/example.json`.

[Source](https://github.com/mitty93-lang/StackWeft/tree/1c1ae8506ecd76cb720045cb56fa144a70f253c0/releases/pulsar-candidate-ranker/v0.1.0) · [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/1c1ae8506ecd76cb720045cb56fa144a70f253c0/releases/pulsar-candidate-ranker/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/1c1ae8506ecd76cb720045cb56fa144a70f253c0/releases/pulsar-candidate-ranker/StackWeft-pulsar-candidate-ranker-v0.1.0.zip)

Weights SHA-256: `8f0814878ea0e5c052428dfc800fcc145cea8057f138cb6d6b92530628e1797a`  
ZIP SHA-256: `4a7930a7a1723f7104ce5d6fdf5a13953b6169b38581faab09262d4e2c6d8403`
