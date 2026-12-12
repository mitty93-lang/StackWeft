# StackWeft Auto MPG Ridge v0.1.0

A portable quadratic ridge model for city-cycle MPG on historical Auto MPG records. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python verify.py
python -m unittest -v
```

Inference and benchmark replay use Python 3.10+ and the standard library. Inputs, in order: cylinders, displacement in cubic inches, horsepower, weight in pounds, acceleration in seconds, two-digit model year, origin code (1 US, 2 Europe, 3 Japan). The output is predicted miles per US gallon. Suitable for reproducing the benchmark; not for predicting modern vehicles or making regulatory claims.

To retrain, install the pinned NumPy requirement, obtain `auto-mpg.data` from the official archive in [Data Notice](DATA-NOTICE.md), and run `python train.py auto-mpg.data --out reproduced`. The trainer checks the source digest and separates model years before fitting. Included weights contain coefficient values, feature order, normalization means and scales, and polynomial degree. The public evaluation receipt lists all split hashes and metrics.
