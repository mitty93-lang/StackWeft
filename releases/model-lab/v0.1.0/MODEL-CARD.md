# StackWeft text classifier baseline v0.1.0

Multinomial naive Bayes, trained from scratch using Python standard-library code. No third-party model weights. The original source, bundled synthetic fixtures, and JSON weights are made available under the accompanying MIT License.

- Inputs: local UTF-8 text. Labels: applications, compute, data.
- Split: 18 synthetic training examples, 9 separate synthetic evaluation examples, 3 evaluation examples per label.
- Evaluation: 9/9 correct; majority baseline 3/9. This measures the bundled fixture, not external performance.
- Configuration: additive smoothing alpha 1.0; deterministic closed-form fitting; Python 3.12.16. No GPU.
- Provenance: fixture hashes, confusion matrix, and settings are in verified-run/evaluation.json.
- Deployment: inference weights have no executable payload. The included container profile was not run. Local training and tests were executed.
