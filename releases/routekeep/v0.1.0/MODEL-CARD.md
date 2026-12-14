# RouteKeep model card

**Function.** A fixed local policy chooses the fitted model, latest-value persistence, a monthly historical reference, or strict abstention, recording exact reasons and verifiable replay. Catalogue SW-12-04 Fallback and routing infrastructure and SW-07-02 trained model. [Microsoft Foundry model router documentation](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-how-it-works) describes route selection, fallback and decision trace. RouteKeep implements one narrow offline version for numeric history and does not call that service, route prompts, or claim interoperability or parity.

**Method.** Regularized linear one-month-change model using the current anomaly, prior differences, and fixed cyclic month features when selected. Fit-only feature support; development compared supported-model versus persistence to choose the route. Complete portable [weights](verified-run/weights.json) and [evaluation](verified-run/evaluation.json) are included. Fit 501 windows, dev 204 (200 within numeric support), test 216. No test labels chose form or policy.

**Historical results.** Jan 2007 to Dec 2024: routed 0.2064054866 °C MAE vs 0.2194907407 persistence, 0.2252314815 recent drift, 0.7122420635 monthly means fit on historical training period. Route counts: learned 212 and persistence four on out-of-support inputs; source months were consecutive in this holdout. Missing-data and strict abstention are exercised on the published example by intentional omission, not falsely counted as observed outage experience. Adjacent window errors are time-dependent; the comparison is descriptive and only for this index edition and test period.

**Replay and licensing.** The exact unchanged source is included and documented in [provenance](PROVENANCE.md). Run `python routekeep.py train data/noaa-psl-original.dat replay` for all six outputs. Original code MIT. NOAA source public-domain as documented; no endorsement and no claim of providing official forecasts. See [guide](README.md) and [credit](NOTICE).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
