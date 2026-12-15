# PairFoundry profile ranker v0.1.0

**Creator:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The reference model independently fits five ridge regressions using the first five recorded category aggregate ratings as inputs. Intercepts are not regularized. The fitted matrix and scale are fully exported as JSON; the requested ratings are clamped to the documented 0–4 source scale. Hardware accelerator, framework, and user identities are not required.

The fixed experimental setup uses categories 1–5 as known: galleries, clubs, juice bars, restaurants and museums. Targets are resorts, parks/picnic spots, beaches, theaters and religious institutions. Exact rating-profile duplicate removal occurs before split (980 source rows to 941 profiles). Assignment uses SHA-256 of the numeric profile and its first eight hexadecimal digits modulo five. It yields 756 fit profiles and 185 held out. The ridge coefficient is fixed at 5 with no validation tuning. All eligible held-out target pairs differing by more than 0.250 points count, except ties in predicted order receive no credit. The simple comparator predicts category means computed on the fit split only.

| Held-out metric | Fitted | Mean baseline |
| --- | ---: | ---: |
| Informative pair order | 1,492 / 1,562 (95.52%) | 1,467 / 1,562 (93.92%) |
| Mean absolute error, 925 estimates | 0.19205 | 0.22307 |

The model adds 25 correct pair orders and reduces rating MAE by 13.91% on this split. Results describe just one archived East Asian category-score collection, not current choices or future user behavior. Ratings at the same split are dependent within each profile; aggregate pair counts are not 1,562 independent people. The output applies only when the intended anchor and target semantics match. No causal or demographic effect is inferred.

[Complete weights](../../releases/pairfoundry/v0.1.0/verified-run/weights.json) · [Held-out evidence](../../releases/pairfoundry/v0.1.0/verified-run/evaluation.json) · [Data attribution and exact training](../../releases/pairfoundry/v0.1.0/PROVENANCE.md).
