# BedWindow historical occupancy model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

**Scope and data.** Archived CDC NHSN all-cause average inpatient staffed and occupied bed totals for Iowa, Illinois, Indiana, Michigan, Missouri, Ohio and Wisconsin. No patient or diagnosis variables. Model inputs are exactly four latest contiguous weekly ratios in reverse chronological order. One state-specific 5-coefficient linear residual ridge model estimates next week's ratio from latest occupancy and three preceding differences. Fit and scoring are portable standard-library Python. Historical completeness and no individual inference are the tool's design.

**Chronology.** Fit 707 state-weeks through December 31, 2022, choose one global alpha from 1, 10, 50 or 200 only on 175 January–June 2023 validation windows, and freeze the fitted model before evaluating July 1, 2023 to April 27, 2024. Prior windows can overlap chronologically with other predictions, but the predicted weeks in the three cuts are disjoint. Baselines get the same four observations.

| 308 held-out state-week predictions | MAE (percentage points) |
| --- | ---: |
| Fitted residual ridge | 0.94115 |
| Trailing four-week mean | 0.97010 |
| Last week carried forward | 0.99129 |

The error is 2.98% lower than the stronger trailing-mean baseline on this frozen window. There is no guarantee across other states, adjusted reporting processes, future reporting periods or individual facilities. The archive uses reporting hospitals and is not a census of all facilities. State-week prediction errors can be correlated. Do not interpret the model as live healthcare, operational staffing, routing or resource authority.

[Complete weights](../../releases/bedwindow/v0.1.0/verified-run/weights.json) · [Exact holdout evaluation](../../releases/bedwindow/v0.1.0/verified-run/evaluation.json) · [Public data and reproducible projection](../../releases/bedwindow/v0.1.0/PROVENANCE.md).
