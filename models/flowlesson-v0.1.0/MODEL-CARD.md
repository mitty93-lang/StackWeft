# FlowLesson v0.1.0 Model Card

**What it does:** Given the previous 14 approved daily average streamflow records ending three days before a historical target, estimates that target's daily average discharge in cubic feet per second (cfs). An instructor can issue a blind historical exercise, retain the answer separately and compare a learner's estimate, the fitted estimate and persistence after introducing the true observation.

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** Software and original trained weights MIT; USGS historical data are public-domain federal observations. This release trains a fresh offline model from the measurements. It contains all 16 fitted coefficients. No third-party model is used or redistributed.

Architecture: L2-regularized linear regression in log discharge with piecewise basis terms, seasonality and past change/dispersion features. Eight candidate family/penalty combinations used the validation period only. Frozen weights use the hinge family and penalty 0.2. The historical window requires 14 consecutive days. The code rejects missing, non-finite, mismatched, future or wrong-site input.

| Period | Targets | Role |
|---|---:|---|
| 1990–2010 | 7,388 | Fit and monthly baseline medians |
| 2011–2016 | 1,990 | Select fit and penalty |
| 2017–2022 | 1,851 | Forward held-out test, no fit or selection |

On 1,851 held-out targets, MAE was **4,783.434205 cfs** vs **5,945.148568 cfs** for last observed discharge and **8,142.722853 cfs** for training-period month medians. RMSE was 11,489.166235, 13,444.730653 and 16,204.142343 cfs. On 214 dates in the training-defined high-flow slice (observed ≥28,030 cfs), MAE was 22,706.480941 cfs vs 27,057.429907 for persistence. That much larger error makes the narrow educational scope important. The bundled generated report preserves all results and selection candidates.

The benchmark represents one historic USGS station, screened days and a three-day horizon. Adjacent windows share known history, so these are chronological targets rather than statistically independent series. No untreated site, external period, live forecast or calibrated uncertainty is evaluated. Do not use for flood warnings, water operations, civil safety decisions or extrapolation. [Amazon Chronos-2](https://www.amazon.science/blog/introducing-chronos-2-from-univariate-to-universal-forecasting) documents support for univariate forecasting; FlowLesson implements that narrow interaction from scratch, without any claim of parity or general-purpose foundation model coverage. Chronos-2 was not evaluated on this benchmark.

[Source](https://github.com/mitty93-lang/StackWeft/tree/097b077a77d8ad192d1b609dfb6371a5f936f950/releases/flowlesson/v0.1.0) · [ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/097b077a77d8ad192d1b609dfb6371a5f936f950/releases/flowlesson/StackWeft-flowlesson-v0.1.0.zip) · [Complete model weights](https://raw.githubusercontent.com/mitty93-lang/StackWeft/097b077a77d8ad192d1b609dfb6371a5f936f950/releases/flowlesson/v0.1.0/verified-run/weights.json) · [Evaluation](https://raw.githubusercontent.com/mitty93-lang/StackWeft/097b077a77d8ad192d1b609dfb6371a5f936f950/releases/flowlesson/v0.1.0/verified-run/evaluation.json).
