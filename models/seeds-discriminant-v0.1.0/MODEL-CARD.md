# Seeds Discriminant · v0.1.0

**40/42 held out** · **95.24% accuracy** · 3 wheat varieties

**Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## What the model does

It predicts the recorded wheat variety from seven kernel geometry measurements. A regularized shared covariance accounts for correlated features. The model accepts measured values, not photographs or X-ray images.

- Training: 123/126 correct.
- Validation: 40/42 correct, versus 38/42 for the standardized nearest-centroid baseline.
- Held out: 40/42 correct, versus 38/42 for the baseline. Both misses were Canadian samples classified as Kama.

The team selected shrinkage on validation alone. Hash-ordered stratification fixed membership, and no exact feature vectors overlapped. Float32 storage reduced raw coefficient size from 192 to 96 bytes and preserved all validation predictions.

## Run offline

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -v
```

Python 3.10+ standard-library inference; NumPy 2.3.5 training. [Full weights](https://github.com/mitty93-lang/StackWeft/blob/0231b07a0866de8f4ee64df5645353d33b16ff46/releases/seeds-discriminant/v0.1.0/verified-run/weights.json) · [Evaluation receipt](https://github.com/mitty93-lang/StackWeft/blob/0231b07a0866de8f4ee64df5645353d33b16ff46/releases/seeds-discriminant/v0.1.0/verified-run/evaluation.json) · [Source](https://github.com/mitty93-lang/StackWeft/tree/0231b07a0866de8f4ee64df5645353d33b16ff46/releases/seeds-discriminant/v0.1.0) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/0231b07a0866de8f4ee64df5645353d33b16ff46/releases/seeds-discriminant/StackWeft-seeds-discriminant-v0.1.0.zip).

Weights SHA-256: `cc15163cabda13186aeb3cfc4219cba6f866670e658a5bb3958e20b28428ab8f`  
ZIP SHA-256: `405ae1a93205af296704446a8ee254cda2c9af399b680737cd1f0d043b8ba714`

## Data and intended use

[UCI Seeds](https://doi.org/10.24432/C5H30K), [dataset provenance and license](https://github.com/mitty93-lang/StackWeft/blob/0231b07a0866de8f4ee64df5645353d33b16ff46/releases/seeds-discriminant/v0.1.0/DATA-NOTICE.md). Data: CC BY 4.0. Original code and weights: MIT. No raw-image input or evidence for other cultivars, acquisition systems or grading standards.
