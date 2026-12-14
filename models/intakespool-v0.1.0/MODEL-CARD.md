# IntakeSpool archival NOx reference

The model estimates an expected recorded NOx concentration from nine simultaneous historical sensor values. The audit compares it with the measured NOx and preserves both values. It supports replay and screening of recorded data, not live alerts, operational optimization, emissions policy, certification, or guidance about changing equipment. No CO or NOx values are used as predictor features.

| Frozen 2015 holdout, 7,384 records | MAE (mg/m³) |
|---|---:|
| Selected nine-feature linear ridge | 7.73394601 |
| Pair interactions | 8.02374215 |
| Squared terms | 9.23183407 |
| Ambient temperature only | 9.40899070 |
| Training median | 10.21624242 |

The initial fit used 22,191 2011–2013 rows. The 7,158 2014 development rows selected the variant and regularization. Complete coefficients were then refit on the 29,349 2011–2014 rows and compared on the untouched last year. This uses the official files but not the publication’s two-year test protocol. The archive has ordered rows but no timestamps in the CSV, one historical facility, and no evidence for transfer to a new site or for use in control decisions.

**Mapped capability:** [Azure Data Factory incremental data copy](https://learn.microsoft.com/en-us/azure/data-factory/tutorial-incremental-copy-overview) documents watermark-driven ingestion. IntakeSpool implements a specific local checkpoint and replay mechanism with archived evidence. It does not provide a managed service or connect to Azure.

[Weights](../../releases/intakespool/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/intakespool/v0.1.0/verified-run/evaluation.json) · [Provenance](../../releases/intakespool/v0.1.0/PROVENANCE.md) · [Guide](../../releases/intakespool/v0.1.0/README.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
