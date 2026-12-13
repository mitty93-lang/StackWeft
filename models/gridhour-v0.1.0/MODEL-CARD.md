# GridHour model card

GridHour predicts the sum of the three reported zone values at the next whole hour. The portable model uses four same-source historical aggregate values from the issue hour, one hour earlier, and the two matching prior-day clock values. The final recipe uses no weather values, though candidate recipes using contemporaneous weather and calendar terms were considered on the development window. No target-time weather or demand enters inference.

## Frozen test

Train on targets through June 2017 (4,319); select settings July–September (2,208); refit on those 6,527 train/development targets; score October–December 30 (2,184). The original source contains 52,416 consecutive 10-minute rows. Evaluation uses one next-hour target at each whole-hour issue with complete historical lags. Early holdout predictions may use previously observed loads from before the cut, as they would have been available at issue time.

| Method | MAE | RMSE |
| --- | ---: | ---: |
| GridHour lag ridge | 927.439353 | 1318.692633 |
| Same target clock previous day | 2053.686315 | 3121.690138 |
| Latest reading carried forward | 4181.235962 | 5948.618374 |

Scores are in original aggregate numerical scale; source record does not unambiguously label the CSV power unit. Only this historic three-zone aggregate is supported; no cross-location validation, actual dispatch, billing, safety or power-system control. [PJM's load and forecast viewer](https://dataviewer.pjm.com/dataviewer/pages/public/load.jsf) illustrates the industry capability; GridHour is not tested against PJM and does not ingest its data.

[Provenance and training](../../releases/gridhour/v0.1.0/PROVENANCE.md) · [Usable model weights](../../releases/gridhour/v0.1.0/verified-run/weights.json) · [Exact evaluation](../../releases/gridhour/v0.1.0/verified-run/evaluation.json) · [CLI guide](../../releases/gridhour/v0.1.0/README.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software and coefficients MIT; measured source and excerpt CC BY 4.0.
