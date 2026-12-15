# ShiftPanel order model v0.1.0

**Use.** Historical order planning and offline application-framework demonstration using a small real aggregate order archive. Inputs are the known weekday, the prior observed total for comparison, and the preceding five observed totals' median. This is not a live demand feed, purchasing tool, or operational guarantee.

**Complete model.** A blend of weekday-specific training medians and the recent five-record median. Only the blend weight is selected on validation. The selected blend is 0.75 weekday, 0.25 recent median. No same-day volume breakdowns are used as predictors.

**Data and split.** The first five of 60 observed rows warm the lag; archive rows 6–36 train, 37–48 validate, and 49–60 test. Test inputs use preceding observed rows only, not future values. File order is preserved but no external timestamps are claimed.

**Results.** MAE 47.823417 archive units on 12 held-out rows versus 62.636750 previous observed, 49.009500 global training median, and 55.154792 weekday-only. A decimal oracle independently recomputes the first test forecast and full held-out MAE. This small single-company dataset does not establish performance on other sites or periods.

[Complete weights](../../releases/shiftpanel/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/shiftpanel/v0.1.0/verified-run/evaluation.json) · [Provenance](../../releases/shiftpanel/v0.1.0/PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
