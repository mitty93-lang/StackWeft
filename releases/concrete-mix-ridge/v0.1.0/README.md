# Concrete Mix Ridge · v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

A small trained model for reproducing a historical UCI materials benchmark. It estimates measured compressive strength in MPa from seven mixture-component quantities (kg/m³) and age (days). The release contains the entire model, normalization constants, inference and training source, licensed observations, and split hashes. It does not establish strength for construction or replace a materials test.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -v
OPENBLAS_NUM_THREADS=1 python train.py verified-run
```

Inference and tests use Python 3.10+ without third-party dependencies; training uses NumPy 2.3.5, and source conversion uses xlrd 2.0.1. See [dataset attribution](DATA-NOTICE.md), [evaluation](verified-run/evaluation.json), and [test results](TEST-RESULTS.txt). Raw coefficient sizes describe binary int16 versus float64 values, not the JSON file size.
