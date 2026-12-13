# MailSift v0.1.0 | Email spam review baseline

**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- **Use:** Reproduce a portable, offline spam-review decision on the 57 precomputed Spambase features, in the order listed in [FEATURE-ORDER.txt](../../releases/mail-sift/v0.1.0/FEATURE-ORDER.txt).
- **Model:** Logistic regression on log-transformed features with train-fitted standardization. The inference JSON contains all 57 coefficients, scale and center vectors, intercept and decision threshold. Model and source are MIT; see [data credit and terms](../../releases/mail-sift/v0.1.0/DATA-NOTICE.md).
- **Evidence:** 2,732 training, 630 validation and 842 frozen test rows after exact-vector deduplication. Identical features cannot cross splits. Three unique vectors with inconsistent labels were excluded. Sender and campaign IDs are not available.
- **Scores:** Validation spam F1 0.9317; test F1 0.9124 and average precision 0.9735. Test accuracy 785/842 (93.23%); a classifier that always predicts non-spam scores 506/842 (60.10%). The logistic validation grid retained the starting regularization and cutoff; no gain is claimed over that initial logistic model.
- **Error counts:** 18 false positives and 39 missed spam messages on the fixed test. This benchmark is from one historical collection. Scores are not evidence of current inbox performance, sender-independent generalization or suitability for automatic deletion. The score is the model's logistic output, not a calibrated guarantee.
- **Requirements:** Python 3.10+ standard library for inference. CPU training uses the versions in requirements-training.txt and the exact archive pinned in DATA-NOTICE.md.

Run `python inference.py verified-run/example.json` after extracting the package. Reproduce with `python -m pip install -r requirements-training.txt`, then `python train.py spambase.zip rebuilt`. Compare the generated weights, evaluation and examples against `verified-run/`; the SHA-256 manifest covers each packaged file.

[Full weights](https://github.com/mitty93-lang/StackWeft/blob/08ad9e6d61ae68c89bb0775a7f6c36fb393fe2f5/releases/mail-sift/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/08ad9e6d61ae68c89bb0775a7f6c36fb393fe2f5/releases/mail-sift/v0.1.0/verified-run/evaluation.json) · [Download complete ZIP](https://github.com/mitty93-lang/StackWeft/blob/08ad9e6d61ae68c89bb0775a7f6c36fb393fe2f5/releases/mail-sift/StackWeft-mail-sift-v0.1.0.zip)
