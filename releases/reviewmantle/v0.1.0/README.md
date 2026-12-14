# ReviewMantle v0.1.0

Give reviewers a model estimate, a simple reference, and the measured outcome in one place. ReviewMantle shows what needs attention, asks for an explicit accept, hold, or reject decision for every record, and rejects approval of a record with unresolved evidence.

## First run

Use Python 3.10+ from the unpacked ZIP:

```sh
python reviewmantle.py dossier verified-run/example.json 2006-01 2007-06 > dossier.json
python reviewmantle.py adjudicate verified-run/example.json dossier.json verified-run/example-decisions.json
python -m unittest -v
```

The example uses historical NOAA atmospheric CO₂ observations. Your numeric time-series input maps `YYYY-MM` to measured `ppm` and `observed_days` fields. Review output records the fitted estimate, simpler references, actual measurement when present, and exact integrity fingerprints. To make your own review decision, provide the exact `dossier_sha256`, a reviewer label, and an explicit action plus reason code for every month. The supplied demonstration file is not a human sign-off. A digest makes a review reproducible; it does not authenticate a person or establish professional approval.

On 192 historical held-out months, the fitted estimate averaged **0.3497 ppm** absolute error versus **0.3563 ppm** for the recent-growth reference, a small difference. This is historical model review on one station’s data, not an operational greenhouse-gas forecast or NOAA decision.

[Model card](MODEL-CARD.md) · [Data and replay](PROVENANCE.md) · [Credit](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
