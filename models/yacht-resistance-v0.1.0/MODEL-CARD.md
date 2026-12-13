# HullWake v0.1.0

## About

HullWake predicts the remaining water resistance of a sailing-yacht hull after friction is accounted for, using the Delft experimental dataset's six inputs. Naval architecture students and researchers can replay a measured benchmark, compare a speed-only baseline with geometry-aware predictions, and inspect the fitted coefficients. The model and all benchmark inputs run on a CPU without an online service.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**

## Quick start

Use Python 3.11+ and run in the extracted ZIP:

```sh
python inference.py verified-run/example.json
```

The example returns a resistance ratio of `0.11203395` and reports whether all fields fall within their training ranges. This is the dataset's nondimensional resistance measure, not force in newtons. The input uses nondimensional buoyancy-center position, prismatic coefficient, length/displacement ratio, beam/draught ratio, length/beam ratio and Froude number. JSON arrays can score multiple rows.

## Method and held-out results

The speed-only baseline uses a curve fitted to training Froude numbers in log-transformed resistance. HullWake fits a ridge correction using standardized geometry and speed interactions. Candidate degree and regularization were selected solely on validation MAE. All speeds measured for a given hull stay together.

| Dataset | Hulls | Rows | HullWake MAE | Speed-only MAE |
| --- | ---: | ---: | ---: | ---: |
| Training | 12 | 168 | 0.53953 | 0.88705 |
| Validation | 5 | 70 | 0.47539 | 0.65117 |
| Holdout | 5 | 70 | 0.48445 | 0.53646 |

Holdout RMSE was 0.75386 versus 0.94824. These estimates apply to this measured Delft hull study. The training-range indicator checks one field at a time and does not establish that a new hull is covered by the experiment. Use independent hydrodynamic testing for design decisions.

## Complete artifacts and reproduction

- [Weights](https://github.com/mitty93-lang/StackWeft/blob/c783c33a9d256dfdf2facd7f81ae4b1c07436496/releases/yacht-resistance/v0.1.0/verified-run/weights.json), SHA-256 `a0eccf3242868e3b91a984ada8175ef9b227e6f5ee550e597738e5a31d42ea4f`.
- [Evaluation and split hashes](https://github.com/mitty93-lang/StackWeft/blob/c783c33a9d256dfdf2facd7f81ae4b1c07436496/releases/yacht-resistance/v0.1.0/verified-run/evaluation.json), [training script](https://github.com/mitty93-lang/StackWeft/blob/c783c33a9d256dfdf2facd7f81ae4b1c07436496/releases/yacht-resistance/v0.1.0/train.py) and [data license and provenance](https://github.com/mitty93-lang/StackWeft/blob/c783c33a9d256dfdf2facd7f81ae4b1c07436496/releases/yacht-resistance/v0.1.0/DATA-NOTICE.md).
- Standard-library inference. Train on a CPU with NumPy 2.3.5: `python train.py yacht_hydrodynamics.data reproduced`. Repeated training recreated the weights and receipts byte-for-byte. The package tests replay the full 70-row held-out group split with the distributed weights.
- Original code and weights are MIT. The Delft dataset is CC BY 4.0.

[Download complete model ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/c783c33a9d256dfdf2facd7f81ae4b1c07436496/releases/yacht-resistance/StackWeft-yacht-resistance-v0.1.0.zip)
