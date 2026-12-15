# GramsShift fitted grid-intensity profile v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Supported by National Energy SO Open Data.

The model uses two robust profiles (weekdays and weekends) with 48 half-hour bins each. A trailing seven-day median profile error adapts the selected scheme. It estimates publisher-reported UK grid-generation carbon intensity in grams of CO₂ per kWh. It does not estimate marginal grid emissions, capacity or household/device usage.

The frozen 61-day November–December 2022 fit produces the profiles. January 2023 development selects the adaptation recipe. Evaluation tests 2,832 half-hour values from February–March 2023; forecasts are made from earlier days only. The fitted recipe scores 54.57 gCO₂/kWh MAE, versus 71.73 for repeating the previous week, and 43.53 for repeating the previous day. This historical result is why the product defaults to the prior-day baseline. The fitted complete artifact remains available with explicit method selection, not as a claim of improvement over the best comparator.

The weights carry all 96 fitted values, chosen adaptation and exact dataset pins. The tool refuses a mismatched dataset and only scores one contiguous run with constant workload power. Within this sample, a later forecast day may use the known previous days in the holdout; it never uses its own day when forecasting.

[Complete source](https://github.com/mitty93-lang/StackWeft/tree/b77c2b6967baff89cbf4e17786c88b4bff086024/releases/gramsshift/v0.1.0) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/b77c2b6967baff89cbf4e17786c88b4bff086024/releases/gramsshift/StackWeft-gramsshift-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/b77c2b6967baff89cbf4e17786c88b4bff086024/releases/gramsshift/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/b77c2b6967baff89cbf4e17786c88b4bff086024/releases/gramsshift/v0.1.0/verified-run/evaluation.json)
