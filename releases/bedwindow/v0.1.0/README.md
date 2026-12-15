# BedWindow v0.1.0

Inspect archived inpatient capacity reports across selected states. BedWindow computes the bed-weighted occupancy percentage only when every requested state has usable staff and occupancy totals for that week. Gaps are shown by state and no combined percentage is printed for incomplete weeks. Use it to review historic reporting and reproduce what went into a summary without a network connection.

Requires Python 3.10+ and no external packages.
```sh
python bedwindow.py audit verified-run/audit-example.csv 2024-04-06 2024-04-27 --state IA --state IL --threshold 72
python bedwindow.py score verified-run/weights.json verified-run/example.json
python -m unittest -v
```

For your own compatible historic export, use UTF-8 CSV with `state,week_ending,staffed,occupied`. Use two-letter capitals for state identifiers and one consistent weekday, one row per state/week. Values represent published average staffed and occupied beds; blank metric fields are treated as missing. The threshold is requested by the operator and is a historical filter, not a service standard. An aggregate percentage is sum of occupied divided by sum of staffed, not a mean of state percentages. Input with duplicate rows, impossible counts or wrong date schema fails explicitly.

The separate research scorer estimates next-week aggregate occupancy as a retrospective benchmark, not live guidance for admissions, staffing, facilities or individual care. It reached 0.9412 percentage-point mean absolute error across a forward holdout versus 0.9701 for a trailing 4-week mean and 0.9913 for last week's occupancy. The audit does not use or require the model.

This covers a narrow historical operations reconciliation workflow under SW-21-03 Hospital operations analytics; see [CDC/NHSN's documented aggregate metrics](https://data.cdc.gov/Public-Health-Surveillance/Weekly-United-States-Hospitalization-Metrics-by-Ju/aemt-mg7g/about_data) as the reference definition. It is not a live capacity platform.

[Model card](MODEL-CARD.md) · [Source and reproduction](PROVENANCE.md). Original software and weights MIT. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
