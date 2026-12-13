# StackWeft Abalone Ring Interval v0.1.0

Estimate microscope-counted shell rings from seven measurements and the source group code. The package includes the complete INT16 quadratic ridge weights, normalization, feature basis, inference and an uncertainty interval derived from a separate calibration split.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -q
curl -fL https://archive.ics.uci.edu/static/public/1/abalone.zip -o abalone.zip
python -m pip install -r requirements-training.txt
python train.py abalone.zip --output replay
```

On 585 held-out measurements, mean absolute error was 1.517 rings versus 1.595 for linear ridge. The interval covered 526 of 585 measurements, with half-width 3.337 rings. The nominal 90% setting is a calibration target, not a guarantee for a different population or for subgroups. Geometry grouping prevents exact length/diameter/height triples from crossing splits; the dataset does not support an independent site or cohort evaluation.

Python 3.10+ standard-library inference. Training: Linux x86-64 CPU, Python 3.12.16 and NumPy 2.3.5. [Data rights](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
