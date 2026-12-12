# StackWeft Digit Prototypes 8-bit v0.1.0

A trained classifier for 8 × 8 handwritten-digit measurements. The download includes complete model weights, portable inference, pinned source acquisition, training code, a model card, and all 1,797 original test examples in a lossless packet.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** Engineering assistance: Clueweld (ChatGPT).

```
python inference.py verified-run/weights.json predict pixels-example.json
python inference.py verified-run/weights.json evaluate verified-run/held-out-data.b64
python -m unittest -v
```

Inference and tests use Python 3.10+ with no third-party libraries. For retraining, install the pinned NumPy version from `requirements-train.txt`, run `python acquire.py data`, then run `python finalize.py data new-run`.

The selected 8-bit model scored 1,720/1,797 on the UCI held-out split. A single-prototype baseline scored 1,609/1,797. See [model card](MODEL-CARD.md), [data attribution](DATA-NOTICE.md), and [cycle evidence](cycle-evidence.json) for scope, sources and the measured changes.
