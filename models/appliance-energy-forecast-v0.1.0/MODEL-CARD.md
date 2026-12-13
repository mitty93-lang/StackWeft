# Appliance Energy Forecast · v0.1.0

**Historical one-step benchmark · Python CPU inference · MIT**

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## What it does

Predicts appliance energy use in Wh for the next ten-minute interval. Four previous meter readings and a local timestamp feed a 48-tree gradient-boosted median regressor, maximum depth 3. The release contains every tree, threshold and leaf increment. No model server or account is needed.

## Measured on May 2016

| Method | MAE (Wh) | RMSE (Wh) | Peak MAE (Wh) |
|---|---:|---:|---:|
| Packed trained model | 23.05 | 59.24 | 159.87 |
| Latest measured value | 25.58 | 64.25 | 160.75 |
| Median of latest four readings | 30.30 | 74.55 | 211.17 |

Holdout: 3,853 forecasts, including 239 observed peaks of at least 250 Wh. The packed model differed from its unrounded counterpart by at most 0.047 Wh on the holdout. Accuracy on real peaks remains poor.

## Data and use

Measured data from one low-energy house, [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), Luis Candanedo, CC BY 4.0. Chronological target splits: 11,558 train (before April); 4,320 validation (April); 3,853 test (May). This benchmark did not measure transfer to other homes or seasons. Use for reproducible research rather than appliance control or utility billing.

```sh
python inference.py verified-run/weights.json verified-run/example.json
```

[Source](https://github.com/mitty93-lang/StackWeft/tree/6acf404928cbc0fc5e7d6e0e959fba882e24bda7/releases/appliance-energy-forecast/v0.1.0) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/6acf404928cbc0fc5e7d6e0e959fba882e24bda7/releases/appliance-energy-forecast/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/6acf404928cbc0fc5e7d6e0e959fba882e24bda7/releases/appliance-energy-forecast/v0.1.0/verified-run/evaluation.json) · [Complete ZIP](https://github.com/mitty93-lang/StackWeft/blob/6acf404928cbc0fc5e7d6e0e959fba882e24bda7/releases/appliance-energy-forecast/StackWeft-appliance-energy-forecast-v0.1.0.zip)

ZIP SHA-256: `c7dfda5e3496a1f17afbc00b5fd0fb9688e18aad07f3f3f8798c49b2bf754b9f`
