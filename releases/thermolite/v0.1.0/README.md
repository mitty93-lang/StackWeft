# ThermoLite v0.1.0

Compare the next hour's indoor temperature estimated from a tiny trained model with a simple trend, then check both against the later thermometer reading. This is an offline tool for home-monitoring researchers and people evaluating small models on limited hardware. No account, network access, device integration, or HVAC automation is needed.

## First run

Use Python 3.10+ in the unpacked ZIP. These commands use real SML2010 observations:

```sh
python thermolite.py forecast verified-run/example.csv > forecast.json
python thermolite.py reconcile verified-run/example.csv forecast.json verified-run/example-outcomes.csv
python -m unittest -v
```

Use `time_utc,indoor_c,other_room_c,outdoor_c,irradiance_w_m2` as the exact header for input CSV. Use UTC `YYYY-MM-DDTHH:MM:SSZ` timestamps, degrees Celsius, and W/m². Supply the previous-hour reading at the exact timestamp. Reconciliation takes a separate `time_utc,measured_c` file, reruns the exact receipt for its pinned input and weights, and joins outcomes at the precise target hour. Missing lags, day-boundary cases and out-of-fit inputs are explicit. A missing measurement is not zero. The returned receipt hashes provide reproducibility, not authentication.

The 520-byte plain JSON weight file uses a ridge fit that runs with Python's standard library. In 1,200 supported later observations, estimated temperature MAE was 0.1412 °C, versus 0.4499 °C using the current reading and 0.1381 °C extending the last hour's drift. **Drift was the best tested method on this holdout.** The software retains both model and comparator, with per-row reconciliation so users can decide whether added signals are worth collecting in their setting. Forty-nine valid later windows fell outside training support. This is one home, not evidence for another house, building control or safety decisions.

[Model card](MODEL-CARD.md) · [Data and decision provenance](PROVENANCE.md) · [Licensing and credit](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
