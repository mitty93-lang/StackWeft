# CellVeil model card

**Purpose.** Coarse reporting of locally owned measured logs with bounded facility contributions, suppressed small cells and a separate local verification artifact; includes a portable one-step aggregate predictor. Catalogue SW-04-03 Privacy-preserving transformations and SW-07-02 trained models. [Google Research federated analytics](https://research.google/blog/federated-analytics-collaborative-data-science-without-data-collection/) describes the design aim of keeping raw measurements local while releasing aggregates. CellVeil implements one local deterministic transformation, not federated analytics, cryptographic aggregation, or differential privacy.

**Fitted model.** Ridge estimate of the next half-hour change in mean occupancy ratio, given the current/prior aggregate difference, current ratio and time of day. Full [weights](verified-run/weights.json), [evaluation](verified-run/evaluation.json), fit/predict code and original [source recipe](PROVENANCE.md) included. No venue ID feeds the model. Fit 685, development 235, heldout 234 windows separated by source-clock day. The model and three-feature form were chosen before using final scores.

**Same-window heldout MAE.** Fitted 0.0082847228 (0.83 percentage points), extrapolated recent drift 0.0109876942 (1.10 points), and present ratio carried forward 0.0352233695 (3.52 points). Each case includes a stable common set across prior/current/later snapshot; the runtime cannot observe the future contributor set, and forecasts are rounded and pooled. No claim of on-site operations accuracy, universal generalization, or privacy proof.

**Exact replay.** Fetch [the original first-party archive](PROVENANCE.md), then `python cellveil.py train original.zip replay`. All five outputs are shipped and reproduce from the exact byte-pinned input. [Guide](README.md) and [attribution](NOTICE). Original code MIT; open source data, derived weights and transformed examples CC BY 4.0 with original study attribution.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
