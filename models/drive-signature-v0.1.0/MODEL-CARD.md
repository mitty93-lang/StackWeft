# DriveSignature v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT source and weights; example data CC BY 4.0.

**About.** A small, portable industrial research benchmark for predicting one of 11 laboratory motor conditions from 48 already-extracted motor-current features. The model is most useful for studying the limitations of simple classifiers under held-out blocks of a real measurement file. It neither reads devices nor recommends machine maintenance decisions.

**Quick start.** Python 3.10 or later; inference uses only the standard library.

```sh
python inference.py verified-run/example.json
python -m unittest -v
```

The input is a JSON list of exactly 48 finite numeric features in upstream order, or a batch of such lists. The model outputs a condition ID from 1 to 11 and a winning logit, not a calibrated probability. It does not extract features from raw current signals.

## Training and evidence

[UCI source](https://doi.org/10.24432/C5VP5F) describes 58,509 measured feature rows. Training uses contiguous per-class blocks in original row order; a 64-row guard on each side of the train/validation and validation/test boundaries omits 2,816 rows in total. Identical full feature vectors never cross splits. Resulting row counts are 34,397 train, 10,296 validation and 11,000 test. Acquisition run IDs are not supplied, so this is not a claim of independent machines or acquisition sessions. The chronological meaning of the within-class row order is unknown.

The training code fits feature scaling and regularized multinomial logistic regression on the training split only, chooses regularization on validation balanced accuracy, and freezes the winner (C=0.3). The test split was not used for selection. On the fixed test split, the logistic model predicted **5,765/11,000** conditions correctly (**52.41%**), versus **2,912/11,000** for one prototype centroid per class (**26.47%**) and **1,000/11,000** majority. The portable scorer reproduced all holdout decisions. This improvement does not support use as a production diagnosis model. The accuracy and per-condition confusion data are retained for reproducible comparison.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/325/dataset+for+sensorless+drive+diagnosis.zip' -o upstream.zip
python -m pip install -r requirements-training.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python train.py upstream.zip replay
```

[Weights](../../releases/drive-signature/v0.1.0/verified-run/weights.json), [evaluation](../../releases/drive-signature/v0.1.0/verified-run/evaluation.json) and [data notice](../../releases/drive-signature/v0.1.0/DATA-NOTICE.md).

[Source](https://github.com/mitty93-lang/StackWeft/tree/20560428c0a87b6b8293a72bf0fab81a1a28a2cf/releases/drive-signature/v0.1.0) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/20560428c0a87b6b8293a72bf0fab81a1a28a2cf/releases/drive-signature/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/20560428c0a87b6b8293a72bf0fab81a1a28a2cf/releases/drive-signature/v0.1.0/verified-run/evaluation.json) · [Download](https://raw.githubusercontent.com/mitty93-lang/StackWeft/20560428c0a87b6b8293a72bf0fab81a1a28a2cf/releases/drive-signature/StackWeft-drive-signature-v0.1.0.zip)
