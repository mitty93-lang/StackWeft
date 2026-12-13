# AirGapCal v0.1.1 model card

**Open weights · Historical PM2.5 gap estimation · One monitoring station**

**Input:** the Aotizhongxin station name and eight same-hour fields: PM10, SO2, NO2, CO, O3, TEMP, PRES and WSPM, with units as published by PRSA. **Output:** nonnegative estimated PM2.5 in µg/m³ and a training-channel-range indicator. The audit suppresses estimates outside those ranges. A true range indicator alone does not make an estimate reliable.

**Data:** Song Chen's real hourly Beijing Multi-Site Air Quality dataset. This model uses only the Aotizhongxin station. The model never consumes the observed PM2.5 as an input feature. The 35,064 original rows include 3,188 missing at least one selected predictor or the target and excluded from training/evaluation. All three splits are bounded by whole dates: train prior to March 2015 (15,373 usable rows), development March 2015–February 2016 (8,236), holdout March 2016–February 2017 (8,267).

| Method | Holdout MAE µg/m³ | RMSE µg/m³ |
| --- | ---: | ---: |
| Eight-channel quadratic/interactions ridge | 15.980862 | 24.772509 |
| PM10-only ridge | 22.802247 | 35.624989 |
| Fit-period median | 57.539615 | 86.992058 |

Select among predeclared feature families and penalties using development MAE, then fit the selected recipe and single-channel comparator on train plus development. The fixed holdout is scored only after selection. Metrics mask naturally observed targets for evaluation, not true outages with unavailable reference values. The station repeats across periods; spatial transfer, mission-critical use, forecasting, and performance parity with external products are not established. The transparent feature-based gap estimation workflow fits the environmental monitoring catalog class; it does not reproduce a commercial forecasting system.

[Dataset and retraining](../../releases/airgapcal/v0.1.1/PROVENANCE.md) · [Exact split and scores](../../releases/airgapcal/v0.1.1/verified-run/evaluation.json) · [Full trained model](../../releases/airgapcal/v0.1.1/verified-run/weights.json) · [Run example](../../releases/airgapcal/v0.1.1/README.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Software and original model weights MIT; attribution to source data continues to apply.
