# StackWeft Airfoil Noise Regressor v0.1.0

Estimate historic wind-tunnel scaled sound-pressure level from five measured inputs. The complete archive includes the transformations, normalization, and all coefficients for the degree-four regularized polynomial model. The model does not simulate aerodynamics, predict other aircraft geometries, or validate design choices.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -q
curl -fL 'https://archive.ics.uci.edu/static/public/291/airfoil+self+noise.zip' -o airfoil.zip
python -m pip install -r requirements-training.txt
python train.py airfoil.zip --output replay
```

Average absolute error was 2.25 dB on 301 records across 21 held-out settings versus 3.83 dB for the linear baseline. The model expects frequency in Hz, angle in degrees, chord length in meters, free-stream velocity in m/s, and displacement thickness in meters. Inference is standard library Python 3.10+. Training used Linux x86-64 CPU, Python 3.12.16 and NumPy 2.3.5.

[Data and license](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
