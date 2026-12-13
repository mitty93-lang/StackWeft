# RainWindow v0.1.0

RainWindow checks daily weather-station records for gaps and estimates whether a measurable amount of precipitation was likely on the next day. Use it to inspect archived station data, benchmark a local model against a weather baseline, or teach how a next-day estimate stays separated from its eventual outcome. This is a historical Chicago O'Hare experiment, not an official forecast or alert.

## Run offline

Extract the ZIP. With Python 3.11 or later and no extra packages, run:

```sh
python rainwindow.py audit verified-run/example.csv
python rainwindow.py estimate verified-run/example.csv
python rainwindow.py walk verified-run/walk-example.csv
python -m unittest discover -v
```

- **Audit** lists missing date intervals, earliest/latest date, row count and count of precipitation days.
- **Estimate** uses the last three consecutive daily observations. The included example estimates ~27.8% for January 1, 2016; two independently fitted baseline values are reported beside it. The known observation for January 1 is not an input.
- **Walk** lines up archived next-day estimates with their recorded outcomes, one JSON line per usable target day. Prediction never reads the outcome or weather for that day. Gaps are excluded, not filled.

To audit a local file, use the exact CSV header `date,tmin_tenth_c,tmax_tenth_c,precip_tenth_mm`; temperatures and precipitation are integer tenths. Decimal millimeters or Fahrenheit must be converted before input. Zero precipitation is distinct from a missing day. Estimates are fit to O'Hare; do not apply the weights to another station without local qualification.

[Model card](MODEL-CARD.md) · [Source and attribution](PROVENANCE.md) · [Weights and evaluation](verified-run/)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
