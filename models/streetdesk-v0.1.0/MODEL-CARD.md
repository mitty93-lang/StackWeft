# StreetDesk municipal workload model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

StreetDesk estimates aggregate daily NYC 311 Street Condition intake up to seven days ahead. The complete weights contain seven weekday shape terms, twelve monthly adjustments and an empirical planning reserve. Inference scales the fitted shape by the median of known preceding 28-day demand. Input contains daily citywide counts only. Output is a planning estimate and entered-capacity arithmetic, not predictions about individual reports, roads, personal circumstances or resolution.

The selected shape minimizes original 2018 development MAE. Fit uses 1,461 observations from 2014 through 2017, no 2018 or 2019 fit targets. The 2019 holdout is 357 complete Monday-to-Sunday predicted days. Forecasts use outcomes available before their weekly origin. MAE was 42.33 requests/day versus 48.27 for the same weekday one week earlier and 44.11 for the trailing four-week same-weekday median. The runner-up development recipe recorded 40.82 on 2019; it did not replace the preregistered development winner. The selected model's additive 93-request development reserve covered 331 of 357 holdout days; it is not a formal interval or guarantee.

This historical dataset is one NYC complaint category and predates 2020. A different city, workflow, holiday pattern or category needs its own held-out validation. No time-to-resolution or current forecasts are asserted.

[Exact reproduction and terms](https://github.com/mitty93-lang/StackWeft/blob/960b9a18c8037ce1af21339e6abfcf40f1283a44/releases/streetdesk/v0.1.0/PROVENANCE.md)

[Complete source](https://github.com/mitty93-lang/StackWeft/tree/960b9a18c8037ce1af21339e6abfcf40f1283a44/releases/streetdesk/v0.1.0) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/960b9a18c8037ce1af21339e6abfcf40f1283a44/releases/streetdesk/StackWeft-streetdesk-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/960b9a18c8037ce1af21339e6abfcf40f1283a44/releases/streetdesk/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/960b9a18c8037ce1af21339e6abfcf40f1283a44/releases/streetdesk/v0.1.0/verified-run/evaluation.json)
