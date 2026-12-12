# StackWeft Pulsar Candidate Ranker v0.1.0

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**

This compact historical benchmark ranks radio survey candidates using eight existing summary measurements. The complete model includes 120 feature bin edges, 129 signed 16-bit coefficients (including the bias), feature order, fixed-point scale and classification threshold. The score is a rank score, not a calibrated probability.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -q
curl -fL https://archive.ics.uci.edu/static/public/372/htru2.zip -o htru2.zip
python train.py htru2.zip --output replay
cmp replay/weights.json verified-run/weights.json
```

Python 3.10+ standard library. Actual training used Linux x86-64, CPython 3.12.16 and CPU only. On the 3,615-record holdout the compact model found 302 of 362 pulsars with 47 false positives (F1 0.8495). A validation-tuned excess-kurtosis threshold found 291 with 26 false positives (F1 0.8571). The model is a benchmark, not a replacement for that baseline under F1. Exact evaluation, split hashes, and example output accompany the weights. No evaluation was run on another instrument or survey.

[Data notice](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Qualification evidence](TEST-RESULTS.txt)
