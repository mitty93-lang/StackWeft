# CoursePulse model card

**Purpose:** course-level VLE traffic review, not student risk, grading or outcomes. **Inputs:** observed nonnegative seven-day aggregate click totals from the previous two weeks and mean of the entire observed course history. **Output:** expected aggregate clicks next week. The log-scale ridge recipe is trained only on presentation-week summaries; no learner identities, click histories, site identifiers or demographics enter the model.

## Holdout

Nine complete 2013B/J course presentations supplied 252 fit targets. Six 2014B presentations supplied 168 development targets to select feature recipe and penalty. Refit the selected model on all 420 fit and development targets. Hold out seven entire 2014J presentations, 196 weekly targets. Within the held-out presentations, observations from prior weeks supply permitted lookback; later outcomes do not fit coefficients or choose a recipe. The seven course codes can reappear across presentations, so this does not establish performance for new courses, institutions or systems. Individual weekly targets within a presentation are not independent of each other.

| Model | MAE in clicks | RMSE in clicks |
| --- | ---: | ---: |
| CoursePulse | 13808.2420402 | 24068.1762013 |
| Previous week | 15195.9897959 | 27203.2411437 |
| Previous two-week average | 16401.7142857 | 26888.8456235 |

Mean signed error for CoursePulse was −4,688.86 clicks per course-week. The model reduced absolute error here but tended to underestimate; this does not answer why users click, whether they learned, or how much support staffing is needed. Keep it as one course-level planning input rather than an automated decision rule.

[Reproduction and attribution](../../releases/coursepulse/v0.1.0/PROVENANCE.md) · [Complete learned model](../../releases/coursepulse/v0.1.0/verified-run/weights.json) · [Exact evaluation](../../releases/coursepulse/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Code and fitted coefficients MIT; upstream dataset and aggregate excerpt CC BY 4.0.
