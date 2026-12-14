# CellVeil v0.1.0

Turn a local facility occupancy CSV into a report that omits its facility IDs, exact timestamps and raw counts. CellVeil makes weekly summaries in fixed time-of-day groups. It suppresses values from groups with fewer than five contributing facilities, rounds released values to five-percentage-point bands, and gives you a local command to check the outgoing report against your original file.

## First run

From the ZIP, use Python 3.10+:

```sh
python cellveil.py report verified-run/example.csv > report.json
python cellveil.py verify verified-run/example.csv report.json > local-verification.json
python -m unittest -v
```

Inputs use the exact headings `SystemCodeNumber,Capacity,Occupancy,LastUpdated` and source-clock timestamps `YYYY-MM-DD hh:mm:ss`. Use one consistent local clock across the file. The worked example uses real public Birmingham measurements. The forecast columns summarize one-step estimates over the week's snapshots. They are omitted without enough eligible snapshots. An occupancy band of `0.35` means 35%; `null` means the value was suppressed or unavailable.

Publish only the coarse report after your release review. Keep the source CSV and local digest receipt private. The report still shows its ISO week, daypart, and whether a cell was suppressed. Fixed cutoffs and rounding reduce granularity; they don't prevent inference from repeated or overlapping releases. This is not differential privacy, pseudonymization, or an approval to release sensitive data.

On 234 later eligible measured windows, the model averaged **0.83 percentage points** of absolute error, versus 1.10 for linear drift and 3.52 for persistence. This validates a one-step model on one historical city dataset, not the privacy of a particular export or the accuracy of a new facility report.

[Model card](MODEL-CARD.md) · [Data provenance](PROVENANCE.md) · [Credits](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
