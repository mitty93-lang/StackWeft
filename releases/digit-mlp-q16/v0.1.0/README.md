# StackWeft Digit MLP Q16 v0.1.0

A compact neural classifier for real UCI handwritten-digit measurements. This release includes the entire model, a standard-library inference CLI, the exact pinned holdout, trainer, and the generated [model card](MODEL-CARD.md).

```
python inference.py verified-run/weights.json predict pixels-example.json
python inference.py verified-run/weights.json evaluate verified-run/held-out-data.b64
python -m unittest -v
```

Reproduce training with the pinned NumPy dependency and UCI assets:

```
python -m pip install -r requirements-train.txt
python acquire.py ./uci-data
python train.py ./uci-data final ./reproduction
```

See [data notice](DATA-NOTICE.md) for CC BY 4.0 attribution and SHA-256. The included model and source are MIT. Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
