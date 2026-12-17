# ThermoLite v0.1.1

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

## Compare forecast error bands before relying on them

The optional ThermoLite Bands workflow freezes empirical one-hour error radii for the existing ridge model and simple drift. Save a band receipt before checking subsequent readings. Audit replays the original forecast, matches measurements by exact UTC target, and reports observed inside/outside outcomes without marking unavailable windows as covered.

```sh
python thermolite_bands.py bands verified-run/example.csv > bands.json
python thermolite_bands.py audit verified-run/example.csv bands.json verified-run/example-outcomes.csv
python thermolite_bands.py reproduce /path/to/sml2010.zip
python independently_check_bands.py /path/to/sml2010.zip
```

On 625 supported windows from eight earlier development days, the 90th-percentile absolute errors set fixed radii of **0.342700 °C (ridge)** and **0.360000 °C (drift)**. In the later file, the bands contained **1,082/1,200 observations (90.17%)** and **1,096/1,200 (91.33%)**, respectively; each contained every supported outcome on only **2/15 days**. Forty-nine later windows were outside training feature support. The row-wise empirical percentile is not a simultaneous day guarantee, a prediction interval with proved coverage, or evidence for another home. The same development slice informed the original model selection; there is no independent calibration claim for the ridge. No default changes, device control, or alarm advice. Outputs express bounds as integer millionths of 1 °C for exact comparison; this is not sensor precision.

The source archives stay unbundled. [Measured-data licensing and attribution](PROVENANCE.md) · [Frozen band study](verified-run/band-study.json).
