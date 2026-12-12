# Bikeshare Daily Ridge · v0.1.0

**STACKWEFT MODEL LIBRARY** · Historical demand forecasting · Complete int16 weights · CPU inference

**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

[Weights](https://github.com/mitty93-lang/StackWeft/blob/43950e2f77182587027074c677b93d8471856577/releases/bikeshare-daily-ridge/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/43950e2f77182587027074c677b93d8471856577/releases/bikeshare-daily-ridge/StackWeft-bikeshare-daily-ridge-v0.1.0.zip) · [Source](https://github.com/mitty93-lang/StackWeft/tree/43950e2f77182587027074c677b93d8471856577/releases/bikeshare-daily-ridge/v0.1.0) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/43950e2f77182587027074c677b93d8471856577/releases/bikeshare-daily-ridge/v0.1.0/verified-run/evaluation.json) · [Dataset notice](https://github.com/mitty93-lang/StackWeft/blob/43950e2f77182587027074c677b93d8471856577/releases/bikeshare-daily-ridge/v0.1.0/DATA-NOTICE.md)

## Result

The trained model improves validation error but loses to yesterday's count on the chronological holdout. **It is not promoted.** Yesterday's actual total is the recommended baseline for this benchmark.

| Split | Date range | Days | Ridge MAE | Ridge RMSE | Yesterday MAE |
|---|---|---:|---:|---:|---:|
| Train | 2011-01-08–2012-04-30 | 479 | 586.86 | 803.26 | 677.61 |
| Validation | 2012-05-01–2012-08-31 | 123 | 645.24 | 923.35 | 775.20 |
| Test | 2012-09-01–2012-12-31 | 122 | 990.19 | 1361.20 | 916.40 |

Errors are in rentals per day. The model uses the seven prior actual daily counts, a calendar trend, annual terms and weekend interactions. It receives no future values or realized target-day weather. Validation selected the model and baseline before testing. The holdout simulates one prediction per day after observing the prior day's total, not multi-day forecasting. Raw coefficients use 22 bytes versus 88 for float64; max validation prediction change was 0.042472 rentals.

## Data and use

[Hadi Fanaee-T, UCI Bike Sharing](https://doi.org/10.24432/C5W894), CC BY 4.0. The release contains the 731 original date/count pairs. Python 3.10+ inference has no external dependencies. The single historical network and period do not establish current demand performance. Code and weights use MIT.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python inference.py verified-run/weights.json verified-run/example.json --persistence
```

Weights SHA-256: `8535758e85015c2389e1dd2cb0599b9b0b30024e3cb51028726ff3c6e9855265`  
ZIP SHA-256: `1ffe08db23c7cb876555abdfe3c09239454affd769269a1a9988f85bf5920828`
