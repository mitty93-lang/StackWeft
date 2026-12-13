# LetterForm · Spoken English letter classification

**Version 0.1.0 · Speech input benchmarks · Offline CPU**

LetterForm is a 26-way regularized logistic model over 617 normalized spectral and acoustic features derived from real recordings. It outputs one letter from A to Z and an uncalibrated winning logit. Complete coefficients, labels and intercepts are supplied as JSON. Inference needs only Python; it does not extract the features from raw audio.

| Model | Official held-out correct | Accuracy | Macro F1 |
|---|---:|---:|---:|
| LetterForm | 1,493 / 1,559 | 95.77% | 0.95763 |
| Standardized nearest centroid | 1,359 / 1,559 | 87.17% | 0.87101 |

**Evaluation.** UCI's ISOLET recording protocol separates the final group of 30 speakers into its official holdout file. Model selection used an ordered subset of the 6,238 training rows and a 156-row guard band between fitting and validation, larger than one speaker's maximum 52 examples. After comparing four regularization settings, the selected setting was refit on the entire official training partition. The released JSON reproduced the labels of the original model for every official holdout example. The release does not establish performance for new microphones, accents, raw audio or continuous speech.

**Reproduction.** Download the [UCI ISOLET archive](https://archive.ics.uci.edu/static/public/54/isolet.zip) as `isolet.zip`, SHA-256 `fe2e0d45f1057d112e051d309070992fc178e7f6922cc7b4e8b2bd310303a053`. Use Python 3.12 with GNU gzip (for the original compress .Z members).
```sh
python -m pip install -r requirements-training.txt
OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3 python train.py isolet.zip reproduced
```
Compare the five JSON artifacts to `verified-run`. Code and model are MIT; original feature examples are CC BY 4.0. See [data notice](https://github.com/mitty93-lang/StackWeft/blob/463b976ca19f94da48eb3bc2e56e1d0af97aabd7/releases/letterform-voice/v0.1.0/DATA-NOTICE.md).

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

[Download](https://raw.githubusercontent.com/mitty93-lang/StackWeft/463b976ca19f94da48eb3bc2e56e1d0af97aabd7/releases/letterform-voice/StackWeft-letterform-voice-v0.1.0.zip) · [Source](https://github.com/mitty93-lang/StackWeft/tree/463b976ca19f94da48eb3bc2e56e1d0af97aabd7/releases/letterform-voice/v0.1.0) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/463b976ca19f94da48eb3bc2e56e1d0af97aabd7/releases/letterform-voice/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/463b976ca19f94da48eb3bc2e56e1d0af97aabd7/releases/letterform-voice/v0.1.0/verified-run/evaluation.json)

ZIP SHA-256: `05aac71c14d5e772a7bbbf7791aee4e984c98c159984be8c820bddce9f69417b`.
