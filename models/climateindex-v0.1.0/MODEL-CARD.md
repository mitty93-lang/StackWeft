# ClimateIndex historical temperature reference

**What it does.** Gives a retrospective monthly benchmark for the national contiguous-U.S. average air temperature, alongside the original NOAA recorded estimate. Works offline using interpretable 12 monthly offsets and a shared linear trend. The bundled export also includes all fitted comparison coefficients.

| Frozen holdout: 2010–2024, 180 months | MAE °F |
|---|---:|
| Selected pooled linear trend | 1.77253692 |
| Fixed seasonal means on all fit years | 2.18772947 |
| Seasonal means on recent 30 fit years | 1.87907963 |
| Independent monthly full-history linear fits | 1.85589535 |
| Independent monthly 20-year fits | 1.80174064 |
| Independent monthly 40-year fits | 1.69924268 |

The pooled model led on the 120 development months (1.60349595 °F) after fitting 1,260 months through 1999. The model choice was then frozen, and all methods were refit through 2009 using 1,380 records. The 40-year comparator did better on the untouched holdout; the release retains the preselected model, not a test-selected winner. No other geographic coverage, daily observations, live prediction, forecast intervals, climate attribution or agency endorsement is claimed.

**Mapped capability.** [Azure Open Datasets](https://learn.microsoft.com/en-us/azure/open-datasets/overview-what-are-open-datasets) documents curated public data for machine learning. ClimateIndex supplies one offline source-pinned and reproducible historical collection workflow. It does not connect to Azure or replicate the broader catalogue.

[Weights](../../releases/climateindex/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/climateindex/v0.1.0/verified-run/evaluation.json) · [Data provenance](../../releases/climateindex/v0.1.0/PROVENANCE.md) · [Operating guide](../../releases/climateindex/v0.1.0/README.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
