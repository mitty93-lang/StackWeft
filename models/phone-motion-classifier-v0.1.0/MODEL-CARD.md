# Phone Motion Classifier · v0.1.0

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## About

The model classifies six types of movement from the UCI smartphone benchmark's standardized 561-feature representation. Teams can use it as a reproducible sensor-classification reference and compare laptop-scale inference against other classifiers. It ships the complete coefficient matrix and the exact feature positions required for independent CPU use.

## Quick start

```sh
python inference.py verified-run/weights.json verified-run/example.json
```

The real example outputs `{"activity":"standing"}`. Python 3.11+; no inference dependency.

## Evaluation

| Model | Correct on 2,947 held-out windows | Macro F1 |
|---|---:|---:|
| Compact logistic classifier | 2,798 (94.94%) | 0.9495 |
| Standardized nearest-centroid baseline | 2,424 (82.25%) | 0.8133 |

UCI fixed train/test split: 21 training participants and nine entirely held-out participants. Four group-disjoint training folds selected 256 of 561 features. Rounding coefficients to five decimals changed 0 held-out labels relative to the unrounded classifier. The confusion ledger shows the largest error direction was sitting predicted as standing (68 windows). This historical benchmark does not establish cross-device accuracy or raw sensor compatibility.

Data: [UCI Human Activity Recognition Using Smartphones](https://doi.org/10.24432/C54S4K), CC BY 4.0. Original source and weights: MIT. No raw records or participant identifiers are included.

[Source](https://github.com/mitty93-lang/StackWeft/tree/2ee94ae68172d7a29b6014f577afff9ebe1cbfec/releases/phone-motion-classifier/v0.1.0) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/2ee94ae68172d7a29b6014f577afff9ebe1cbfec/releases/phone-motion-classifier/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/2ee94ae68172d7a29b6014f577afff9ebe1cbfec/releases/phone-motion-classifier/v0.1.0/verified-run/evaluation.json) · [Complete ZIP](https://github.com/mitty93-lang/StackWeft/blob/2ee94ae68172d7a29b6014f577afff9ebe1cbfec/releases/phone-motion-classifier/StackWeft-phone-motion-classifier-v0.1.0.zip)

ZIP SHA-256: `8e4f467160da9b6952aa1a22e820e2120fca1529c4a0b9c1cbeb7e377e3cfc41`
