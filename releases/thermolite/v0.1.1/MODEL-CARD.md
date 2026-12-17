# ThermoLite model card

**What it does.** Estimates the next-hour local dining-room temperature with an offline compact fitted model, reports persistence and linear drift alongside it, and supports later outcome reconciliation. Catalogue SW-07-06 (small and edge models) and SW-07-02 (trained model).

**Model and data.** Deterministic ridge fit of the one-hour temperature change. Forms use preceding-hour temperature change alone or with the other room and exterior temperature differences and observed irradiance. A regularization grid was scored on development days only. [Original measured UCI source and attribution](PROVENANCE.md); actual [complete weights](verified-run/weights.json) and [evaluation](verified-run/evaluation.json) included. MIT original code, CC BY 4.0 source, examples, and weights, with attribution.

**Evidence.** 1,889 eligible training windows and 635 chronological development windows from source file 1. A later source file was reserved for testing: 1,249 exact windows, 1,200 within the fit-only feature ranges. The same 1,200 had MAEs of 0.14115516 °C trained, 0.138125667 °C drift, 0.449913667 °C persistence. No claim of model improvement over drift. Days and file ranges do not overlap. Adjacent within-day windows are dependent, so the figures are descriptive, not independent trial counts.

**Intended use.** Retrospective local comparison and compact-model evaluation with sensors named by the input contract. The model does not actuate anything or certify building conditions. Readings from one home do not establish transfer to other buildings, climates, sensors, or time periods. Unavailable and unsupported observations are reported separately.

**Replay.** Fetch the exact source in [PROVENANCE.md](PROVENANCE.md), then run `python thermolite.py train sml.zip rebuilt`. The complete six output files reproduce byte-for-byte with the pinned data and shipped pipeline. For an immediate walkthrough see the version [user guide](README.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## v0.1.1 opt-in band review

Unchanged v0.1.0 downloadable JSON weights and point forecasts; no new fitted predictor. See [frozen band study](verified-run/band-study.json) and [walkthrough](README.md#compare-forecast-error-bands-before-relying-on-them). The empirical estimate band is narrower than drift's on this protocol but covers fewer later rows. Rows within a day are correlated and the archived data represent one home; no coverage guarantee.
