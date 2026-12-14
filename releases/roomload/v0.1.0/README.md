# RoomLoad v0.1.0

**Keep appliance-meter gaps visible without treating estimates as measurements.** RoomLoad lets a home energy reviewer compare hourly whole-home, kitchen, laundry, and combined water-heating/air-conditioning readings. It marks rows that reconcile, meters that are missing, and readings that contradict one another. If only the combined thermal meter is missing, a trained model proposes a bounded estimate and leaves it explicitly marked for review. It does not infer which individual appliance ran.

## Try the included measured example

Extract the ZIP and use Python 3.11 or newer. No installation, login, or device connection is needed.

```sh
python roomload.py audit verified-run/example.csv --export review.json
python -m unittest discover -v
```

The example has four recorded and four deliberately withheld thermal readings, from genuine historical sensor measurements. On the report, `measured` means meter balance is consistent, `estimate_review` means the thermal value was not observed, and `insufficient_inputs`, `inconsistent_meter_balance`, or `outside_training_residual` means the tool abstained. Measured energy and provisional energy are kept in separate totals. Clock gaps are reported rather than filled. The export records SHA-256 of the original input and model and refuses to overwrite a prior report.

For your own data, use the exact CSV columns shown in the example. Give whole-hour timestamps in strictly increasing order and nonnegative integer watt-hours, leaving only missing fields blank. Resolve timezone or daylight-saving duplicates before import. The meters must cover non-overlapping circuits comparable to the source. `unallocated_wh` is a residual balance, not a category label.

## Verified result

Training used published measurements from one historical French home. On 7,608 eligible 2010 hours with the actual target withheld from the estimator, mean absolute error was **125.96 Wh**. Bounded calendar-only error was **268.51 Wh**, residual-only median **137.36 Wh**, and assigning all remaining energy to the thermal circuit **500.37 Wh**. This is a same-house retrospective gap study, not validation on other homes, real-world sensor outages, billing, savings or device safety.

[Model card](MODEL-CARD.md) · [Dataset and license](PROVENANCE.md) · [Full trained profile](verified-run/weights.json) · [Held-out evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT software; original dataset and adapted example credited in [NOTICE](NOTICE).
