# CriticalWeft v0.1.0

## About

CriticalWeft estimates a known material’s superconducting critical temperature in kelvin from 81 calculated elemental descriptors. Materials-science students and model evaluators can inspect the lightweight tree ensemble, compare it with linear and constant baselines, or test it on a separately measured set. It does not compute descriptors from a formula or run an experiment.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Extract the archive and run with Python 3.11+:

```sh
python inference.py verified-run/example.json
python -m unittest -v
```

The example is a real held-out measurement's descriptor row and returns `25.47332724 K` as an estimate (not an experimentally measured value). Supply the same 81 feature names and conventions as the linked UCI training file. Batches take 1–10,000 records. Inference needs only the standard library. The complete tree weights, feature ordering, leaf values, thresholds and code are included.

## Data and evaluation

[UCI Superconductivty Data](https://doi.org/10.24432/C53P47) contains 21,263 published material observations. See [data notice](../../releases/critical-temperature/v0.1.0/DATA-NOTICE.md) for CC BY 4.0 and attribution. Exact sets of elements are disjoint across training (14,631 rows, 2,153 families), validation (3,367 rows, 539 families), and test (3,265 rows, 673 families). The composition table defines groups only; raw formula, group identifiers and measured temperature are not inputs. Exact feature vectors encoded under multiple element group labels would be excluded; the source contained no cases with that conflict.

The candidates are 24-tree ExtraTrees ensembles with 16, 32, or 64 leaves per tree. Validation selected 64 leaves by MAE; a fixed ridge regression on training-standardized descriptors and the training median are reference baselines.

| Held-out input families | MAE (K) | RMSE (K) |
| --- | ---: | ---: |
| CriticalWeft | 9.0322 | 13.1783 |
| Ridge baseline | 12.1177 | 16.7269 |
| Training median | 25.4651 | 32.7738 |

Portable inference agrees with training-library results within 5.1e−9 K (including eight-decimal output rounding) on all 3,265 held-out inputs. See [evaluation record](../../releases/critical-temperature/v0.1.0/verified-run/evaluation.json) for full precision, split digests and hyperparameter selection. This is a retrospective extrapolation to exact unseen element sets, not to entirely unseen elements or independent measurement sites. The observations are drawn from superconductors and cannot establish whether an arbitrary material superconducts. Temperature depends on experimental conditions and is not certified by a model prediction.

## Reproduce

Download the [hashed UCI archive](https://archive.ics.uci.edu/static/public/464/superconductivty+data.zip) and install `requirements-training.txt`. Run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python train.py superconductivty+data.zip replay
sha256sum -c SHA256SUMS
```

[Complete weights](../../releases/critical-temperature/v0.1.0/verified-run/weights.json) · [Worked input](../../releases/critical-temperature/v0.1.0/verified-run/example.json) · [Worked output](../../releases/critical-temperature/v0.1.0/verified-run/example-result.json). Original code and trained parameters are MIT; the adapted sample retains CC BY 4.0.

[Source](https://github.com/mitty93-lang/StackWeft/tree/be3e106d639a8a58878bd75cbcc82eeb9d8f4d88/releases/critical-temperature/v0.1.0) · [Immutable complete weights](https://github.com/mitty93-lang/StackWeft/blob/be3e106d639a8a58878bd75cbcc82eeb9d8f4d88/releases/critical-temperature/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/be3e106d639a8a58878bd75cbcc82eeb9d8f4d88/releases/critical-temperature/v0.1.0/verified-run/evaluation.json) · [Complete ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/be3e106d639a8a58878bd75cbcc82eeb9d8f4d88/releases/critical-temperature/StackWeft-critical-temperature-v0.1.0.zip)
