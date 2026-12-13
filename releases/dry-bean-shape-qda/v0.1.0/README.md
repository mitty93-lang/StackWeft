# StackWeft Dry Bean Shape Classifier v0.1.0

Classifies seven varieties from 16 existing shape measurements. The full model stores train-only normalization, feature order and all class-specific quadratic coefficients. It does not process raw images.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -q
curl -fL 'https://archive.ics.uci.edu/static/public/602/dry+bean+dataset.zip' -o dry-bean.zip
python -m pip install -r requirements-training.txt
python train.py dry-bean.zip --output replay
```

Holdout: 2,489/2,703 correct, macro-F1 0.9333; prototype baseline: 2,406/2,703, macro-F1 0.9063. Inference uses the Python 3.10+ standard library. Recorded training used CPython 3.12.16, NumPy 2.3.5, one BLAS thread and Linux x86-64 CPU. These results are from the historical UCI data, not a new crop, site or imaging system.

[Data notice](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Release tests](TEST-RESULTS.txt).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
