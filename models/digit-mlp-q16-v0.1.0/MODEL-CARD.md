# Digit MLP Q16 · v0.1.0

**Open weights · offline CPU inference · 8 × 8 input · 96.05% UCI holdout accuracy**

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Performance

| Split | Correct | Accuracy |
|---|---:|---:|
| Train | 3,062/3,062 | 100.00% |
| Validation | 740/761 | 97.24% |
| Holdout | 1,726/1,797 | 96.05% |

The [published prototype baseline](https://github.com/mitty93-lang/StackWeft/blob/9497dde41bcf1f10ceb7acb2382e38d2a4608c91/models/digit-prototypes-u8-v0.1.0/MODEL-CARD.md) scored 1,720/1,797 on the identical holdout, six fewer correct predictions. Its raw weights are smaller: 5,120 bytes versus 7,220 for this model. See [evaluation](https://github.com/mitty93-lang/StackWeft/blob/fbbb2aa8b5cd9e4ffe51d4449c32699cb011b813/releases/digit-mlp-q16/v0.1.0/verified-run/evaluation.json) for the confusion matrix and split fingerprints.

## Model and data

A 64→48→10 supervised classifier with a tanh hidden layer, deterministic Adam training, and scaled signed 16-bit tensors. The complete file includes both layers' weights, biases, and scales. Quantization changed zero validation labels compared with the floating-point model.

Trained on real 8 × 8 measurements from [UCI Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49), CC BY 4.0. Train and validation partitions follow the published split and the original UCI test asset is held out. [Data attribution and hashes](https://github.com/mitty93-lang/StackWeft/blob/fbbb2aa8b5cd9e4ffe51d4449c32699cb011b813/releases/digit-mlp-q16/v0.1.0/DATA-NOTICE.md).

## Use

Input: 64 integers from 0 to 16 in UCI row order. Output: one digit from 0 to 9. Intended for benchmark replication and lightweight OCR experiments. The benchmark does not measure arbitrary photos, multi-character OCR, or calibrated probabilities. The model made 71 errors on the held-out split.

Python 3.10+ standard library for inference. Training uses NumPy 2.3.5. Model and code use MIT. [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/fbbb2aa8b5cd9e4ffe51d4449c32699cb011b813/releases/digit-mlp-q16/v0.1.0/verified-run/weights.json) SHA-256: `1ea7095ddf30432c300b16fd214615f9f453856767b11fe335c15b86906d29eb`.

```
python inference.py verified-run/weights.json predict pixels-example.json
python inference.py verified-run/weights.json evaluate verified-run/held-out-data.b64
```
