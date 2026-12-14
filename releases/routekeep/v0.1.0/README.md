# RouteKeep v0.1.0

Choose what happens when a model can't use a record. RouteKeep tries a fitted one-step model when its input history is complete and within fit range, falls back to carrying the latest value forward when a model input is missing or out of range, and records why it took each route. Without a current observation, it either shows the historical seasonal reference or abstains in strict mode.

## First run

From the unpacked ZIP, use Python 3.10+:

```sh
python routekeep.py forecast verified-run/example.json 2006-12 2008-03 > receipt.json
python routekeep.py review verified-run/example.json receipt.json verified-run/example-observations.json
python -m unittest -v
```

The input and later outcome files map `YYYY-MM` to original numeric values. Add `--reference-only` to disable the fitted route for a comparison, or `--strict-current` to abstain if the current observation is absent. A record may retain a seasonal estimate as a named reference when it abstains, but the selected estimate stays null. The review replays the exact input, policy and weights and compares estimates with subsequently provided outcomes. The command uses no network model service.

On 216 historical NOAA target months, the chosen routes averaged **0.2064 °C** absolute error, versus 0.2195 °C for persistence, 0.2252 °C for continuing recent drift, and 0.7122 °C for the historical monthly reference. This is a single-series historical software benchmark, not an operational forecast of El Niño or its impacts.

[Model card](MODEL-CARD.md) · [NOAA data and exact replay](PROVENANCE.md) · [Credit](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
