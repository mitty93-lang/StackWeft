# RainWindow · Chicago O'Hare daily precipitation · v0.1.0

**Use.** Given three completed, consecutive daily observations at one station, estimate whether the next day had at least 0.1 millimeters of recorded precipitation. The event is measurable precipitation, not necessarily rain: melted frozen precipitation is included according to the source record. Model values demonstrate retrospective skill on the documented station; use the official local forecast for decisions.

**Trained model.** Ridge logistic regression with ten features: seasonal phase, recent temperatures and their range, temperature change, and precipitation over the trailing three days. Complete coefficients, offsets, transformations and fitted baseline probabilities are [verified-run/weights.json](../../releases/rainwindow/v0.1.0/verified-run/weights.json). Code runs offline using Python's standard library.

| Model, chronological test 2016–2025 | Days | Brier ↓ | Log loss ↓ |
| --- | ---: | ---: | ---: |
| RainWindow | 3,653 | .21439 | .61883 |
| Month and previous-day wet/dry | 3,653 | .21751 | .62564 |
| Monthly climatology | 3,653 | .22699 | .64641 |

The fit uses 10,585 dates through 2007, and 2,922 dates from 2008–2015 select ridge regularization. Fit means, scales and baseline frequencies are learned only from the training period. At test time previous *actual* observations are available through each preceding day, but never observations from the target day. Results are from one airport station, not forecasts across wider Chicago or calibrated probabilities for rare extremes. Full split dates, label hashes, class counts and the development grid are in [verified-run/evaluation.json](../../releases/rainwindow/v0.1.0/verified-run/evaluation.json).

**Capability reference.** Google [WeatherNext 2](https://developers.google.com/weathernext/guides/models-wn2) includes global ensemble forecasts and precipitation output. RainWindow implements a smaller related task: a next-day precipitation event for one fixed station, with no gridded forecast or global ensembles. The measured comparison above is against the local statistical baselines, not WeatherNext.

**Reproduce.** `python train.py replay` retrieves the official station file and checks the digest of the exact 1979–2025 projection. If NOAA revises those historical values, only the original verified snapshot will reproduce this version. [Source and attribution](../../releases/rainwindow/v0.1.0/PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC; original software and weights MIT with NOAA data attribution.
