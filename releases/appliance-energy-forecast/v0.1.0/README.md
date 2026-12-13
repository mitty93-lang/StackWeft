# StackWeft Appliance Energy Forecast v0.1.0

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

Estimate the next ten-minute appliance energy total for the published UCI low-energy-home benchmark using the four latest 10-minute energy measurements and the local calendar. The input timestamp labels the latest observation, not the forecast target. The data covers one house and one part of one year. Performance does not establish accuracy in other houses or on new meters, and the model has high error during peaks.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest discover -q
```

Inference uses the Python 3.10+ standard library. Reproduce training with Python, the requirements file and the [pinned UCI dataset ZIP](https://archive.ics.uci.edu/static/public/374/appliances+energy+prediction.zip):

```sh
python -m pip install -r requirements-training.txt
python train.py appliances-energy-prediction.zip reproduced
```

Train on targets before April 2016, choose model depth and size on April targets, and test once on the May holdout. Each test prediction has access only to earlier readings, including previous observed test intervals; this is one-step forecasting, not a multi-step rollout. Evidence lists all candidate scores, chronological split digests, MAE, RMSE, and errors on observations at or above 250 Wh. The export stores leaf increments in integer hundredths of a Wh and compares its forecast to the original reals. Complete weights are in `verified-run/weights.json`. Source and weights: MIT. See DATA-NOTICE for the data and derived sample.
