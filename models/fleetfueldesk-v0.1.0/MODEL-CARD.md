# FleetFuelDesk certified MPG historical reference

Complete fitted bucket medians predict a retrospective combined city/highway MPG comparison without using city or highway MPG as predictor inputs. Only regular gasoline, complete archived configurations are used. The selected model (combined) uses displacement/cylinder and vehicle/drive metadata buckets, with pooled fallback where relevant.

Train until 2008 (8731), use 2009–2011 development only (1794) for selection, refit on 10525, then hold out 2012–2014 vehicles with unseen exact make/model/drive/transmission/cylinder/displacement keys (548 rows, 313 groups).

| Holdout strategy | MAE MPG |
|---|---:|
| Pooled | 7.89963504 |
| Engine | 4.27554745 |
| Vehicle | 6.02554745 |
| Combined | 3.61678832 |

Certified results are from laboratory/official protocols. This is historical configuration QA, not advice about safety, budget, driving, or each real vehicle's consumption. No year generalization beyond the observed snapshot.

[Provenance](../../releases/fleetfueldesk/v0.1.0/PROVENANCE.md) · [Weights](../../releases/fleetfueldesk/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/fleetfueldesk/v0.1.0/verified-run/evaluation.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
