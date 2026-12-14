# RecipeBench v0.1.0

RecipeBench compares small tabular classification recipes under a fixed trial budget. It records every tried transform and regularization setting, selects the winner on development groups, and writes portable weights. Use it to make a small offline model selection repeatable and see what an unchanged holdout says about the winner.

```sh
python recipebench.py predict verified-run/weights.json verified-run/example.json
python recipebench.py train-csv your.csv out --budget 9
python -m unittest discover -v
```

The example predicts an anonymized wholesaler's historical sales channel from six annual spending totals. It classifies the recorded channel of 68 of 77 cases in a held-out region; a raw-feature baseline classifies 67. The difference is one case, not evidence of a general advantage.

The CSV contract is `Channel,Region,Fresh,Milk,Grocery,Frozen,Detergents_Paper,Delicassen`. Channel labels are 1 and 2; Region 1 is held out, Regions 2 and 3 alternate for selection, and each region needs both classes. Spend values must be nonnegative integers. Define group membership before tuning. Region selects partitions; it never enters inference. Output destinations must not already exist.

[Model card](MODEL-CARD.md) · [Complete weights](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json) · [Source and replay](PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
