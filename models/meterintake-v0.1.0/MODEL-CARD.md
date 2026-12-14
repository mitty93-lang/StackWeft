# MeterIntake model card

The fitted ridge estimates one 15-minute interval of electricity use at the site from six readings already available at prediction time (1, 2, 4, 96, 192 and 672 previous slots) and calendar features. It uses no contemporaneous power-factor, CO₂, load-class or other measurement. Fit January–August; select regularization from September–October; refit using both periods. The holdout starts November 1 and includes 5,857 intervals. Earlier observations are permitted as lag features only when their time precedes the target.

| Method | Held-out MAE, kWh |
| --- | ---: |
| Last observed interval (default) | 5.15645 |
| Fitted ridge (experimental) | 6.10508 |
| Previous week, same time | 12.72097 |
| Fit-period median | 21.29235 |

Measurements come from one facility in 2018. Errors are correlated across consecutive intervals. The model is not a claim of transfer to other facilities or ability to predict from stale or missing readings. Use as a retrospective research tool only. It does not make dispatch, inventory or operator decisions.

[Complete weights](../../releases/meterintake/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/meterintake/v0.1.0/verified-run/evaluation.json) · [Open data and methodology](../../releases/meterintake/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software and fitted coefficients MIT; attributed measurements CC BY 4.0.
