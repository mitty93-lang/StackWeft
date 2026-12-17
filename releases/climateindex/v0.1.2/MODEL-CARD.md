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

[Weights](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json) · [Data provenance](PROVENANCE.md) · [Operating guide](README.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Later-vintage check (v0.1.1)

Using the same six frozen coefficient sets, on 12 later NOAA monthly
values (2025) the preselected pooled reference reached 1.97895513 °F MAE.
The 40-year local monthly trend comparator reached 1.94579550 °F MAE, a
0.03315963 °F difference. All 1,560 overlapping NOAA values in the older
and updated snapshots matched. No default change, refit, or forecast.
