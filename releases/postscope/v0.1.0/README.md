# PostScope v0.1.0

**Compare a historical campaign estimate with the simple baseline, then check both against actual results.** PostScope takes a batch of coded campaign drafts and reports which have enough similar posts in the historical data to run an estimate. After publication, supply the aggregate interaction counts you observed to reconcile the plan and compare errors. The program works on local files. It never posts, targets people, reads comments, connects to a platform, or spends money.

## Run it

Use Python 3.11 or later. From the extracted ZIP:

```sh
python postscope.py review verified-run/example.json --out review.json
python postscope.py reconcile verified-run/example.json review.json verified-run/example-outcomes.json comparison.json
python -m unittest discover -v
```

The sample drafts are actual anonymized archive posts mapped to four inputs: format, category code, weekday code, and hour. The source publish-time coding must match; the dataset does not establish semantic equivalence to your organization’s category labels. Paid status, page likes, engagement history, post text, and audience attributes are not model inputs. An unsupported format/category combination receives no estimate. Never read the development error band as a promise; it is a historical absolute-error reference. The reconciliation detects a substituted model, changed review, and unrecognized draft IDs. No file is overwritten.

## What the result says

The model selected in September–October scored 151.74 versus 170.46 mean absolute error for the global median on development posts. It **did not beat the median on the later test cohort**: 122.89 versus 120.74 interactions on 87 of 95 retained posts. Treat the median as the reference, and use the comparison to require fresh evidence before relying on the model. Counts come from one unidentified cosmetics page in 2014; the release does not estimate today’s distribution, causation, return on spending, or the effect of changing time, format or content.

[Model card](MODEL-CARD.md) · [Dataset](PROVENANCE.md) · [Full weights](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software is MIT; measurements credited in [NOTICE](NOTICE).
