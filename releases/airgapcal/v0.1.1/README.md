# AirGapCal v0.1.1

AirGapCal checks archived hourly air-quality files from Beijing's Aotizhongxin station. It keeps measured PM2.5 values intact, distinguishes missing readings from missing hours, and labels estimates separately. Historic records analysts can test a repair pipeline without assuming all blanks are recoverable. It uses other readings from the same hour; it does not predict future air quality.

Version 0.1.1 fixes JSON number serialization in training replay without changing predictions, the data split or evaluation scores.

## Run offline

Extract the ZIP and use Python 3.10+:

```sh
python airgapcal.py audit verified-run/example.csv
python airgapcal.py predict verified-run/example.json
python -m unittest discover -v
```

Use the station's original PRSA CSV with `audit`. The tool rejects other stations, repeated timestamps and malformed numeric records. A missing PM2.5 value is estimated only when all eight required inputs are present and inside the fitted channel ranges. No value replaces an observed reading; absent timestamps are counted, not synthesized. The 96-hour example contains authentic observed records. To see a gap estimate on that fixture, mask one observed PM2.5 reference without changing the other eight readings and rerun the audit.

[Model card](MODEL-CARD.md) · [Dataset and retraining](PROVENANCE.md) · [Citation](CITATION.cff)

Catalog: SW-25-05 Environmental monitoring; associated SW-07-02 specialized model. The source and full coefficients are available without an account so the archive's estimates are inspectable. No alarms, regulatory validation, or health/exposure decisions.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
