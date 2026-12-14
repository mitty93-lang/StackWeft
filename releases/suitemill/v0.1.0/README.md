# SuiteMill v0.1.0

Turn a numeric model check into a test run people can reproduce. SuiteMill ties your expected cases and group tolerances to one set of prediction inputs, refuses missing or duplicate cases, and shows failures by case and group. Use it to gate a model update in CI or share exact evidence with a reviewer.

## First run

From the unpacked ZIP, use Python 3.10+:

```sh
python suitemill.py predict verified-run/example.json > predictions.json
python suitemill.py run verified-run/example-suite.json predictions.json --require-pass > result.json
python suitemill.py verify verified-run/example-suite.json predictions.json result.json
python -m unittest -v
```

The general runner takes a manifest and a prediction file in the demonstrated JSON formats. Decide each case's tolerance and every group's minimum support, required pass fraction and maximum mean absolute error before testing. The run describes a failed gate rather than dropping the failed rows. With `--require-pass`, exit 3 means a valid test run failed its policy, while exit 2 means the input or evidence was invalid. Under ordinary inspection mode, a valid report is printable whether its criteria pass or fail. The verification command replays the report; digests identify exact bytes, not the authenticity of someone else's predictions.

The included predictor estimates the measured density of a historical laboratory table. On 763 held-out records, model MAE was **0.000535** in published density units, versus **0.001319** using only sugar and **0.001384** using only alcohol. The example suite passed 731 individual tolerances and all three explicit group gates. Those limits demonstrate a test workflow, not a laboratory, quality, consumption or regulatory criterion.

[Model card](MODEL-CARD.md) · [Original source and licensing](PROVENANCE.md) · [Credits](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
