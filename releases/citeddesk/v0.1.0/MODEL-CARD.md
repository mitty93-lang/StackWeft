# CitedDesk Attribution-tag benchmark v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

**Question.** Can a tiny fixed-vocabulary Bernoulli model predict whether the Creative Commons curator assigned “Attribution” to an already-tagged case from the curator's English summary? It does not interpret any judgment or predict legal outcomes.

**Fit and chronology.** Creative Commons Legal Database, intentionally limited to 35 entries with known resolution years, summary text and at least one curator tag. Fifteen cases through 2019 are the fit partition (eight positives); 20 cases resolved in 2020 or later are held out (19 positives). Case ID remains entirely within one partition. Threshold 0 is fixed before evaluation. The method applies binary indicators for 26 predetermined common cue words/phrases, smooths class and feature counts, and emits the entire weights JSON. Names, raw summaries, outcome labels, case metadata and tags are not model features. No parameter selection uses the holdout.

| Held-out scorer | F1 | True positives | False positives | False negatives |
| --- | ---: | ---: | ---: | ---: |
| Fitted model | 0.0000 | 0 | 1 | 19 |
| Literal attribution keyword | 0.0000 | 0 | 1 | 19 |
| Constant fit-majority | 0.9744 | 19 | 1 | 0 |

The change in prevalence from 8/15 to 19/20 is large, and the fitted model fails this holdout. Neither the model nor either benchmark comparator fills missing tags; the tool returns only observed curator labels. This small specific archive does not establish whether the method could work on a genuinely representative collection. We publish the complete reproducible negative result.

To reproduce one exported score, run `python citeddesk.py replay-model verified-run/model-example.txt`. See [complete weights](verified-run/weights.json), [evaluation](verified-run/evaluation.json), and [source and retraining](PROVENANCE.md).
