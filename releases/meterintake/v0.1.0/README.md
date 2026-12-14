# MeterIntake v0.1.0

MeterIntake turns a quarter-hour electricity meter export into ordered dates, readings in kWh, and flags that mark missing intervals. Analysts can use it before comparing load over time or feeding records into another tool. It ships with a fully fitted, optional short-horizon estimator and a last-interval baseline. On the real test period, the simpler baseline performed better, so it is the default.

```sh
python meterintake.py verified-run/meter-excerpt.csv --archive-endday-midnight
python forecast.py predict verified-run/example.json
python forecast.py predict verified-run/example.json --method ridge
python -m unittest discover -v
```

Use the midnight flag only for the documented UCI archive. It accepts 00:00 as the previous nominal date’s end only after 23:45 with the same nominal date. The input is otherwise strict about order and valid values. Missing intervals are marked rather than filled. No device connection or plant control.

[Model card](MODEL-CARD.md) · [Source and replay](PROVENANCE.md) · [Complete weights](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
