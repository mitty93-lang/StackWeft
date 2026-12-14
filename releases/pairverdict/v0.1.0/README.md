# PairVerdict v0.1.0

Check two models on the same labeled cases before switching between them. PairVerdict rejects duplicate or missing IDs, shows which cases only one model got right, and flags labels where a candidate has too little evidence or loses more recall than your policy allows. It saves a report you can reproduce from the exact same prediction, label, and policy files.

## First run

From the unpacked ZIP, with Python 3.10+:

```sh
python pairverdict.py predict verified-run/example.json > predictions.json
python pairverdict.py audit verified-run/example-truth.json predictions.json verified-run/example-policy.json > audit.json
python pairverdict.py verify verified-run/example-truth.json predictions.json verified-run/example-policy.json audit.json
python -m unittest -v
```

The example recognizes real, already-published handwritten digits. To audit your own digit results, supply an array of `id` and integer `label` rows, plus a prediction JSON in the format in `verified-run/example-predictions.json`. The candidate, raw-reference and majority columns must correspond to identical cases; a model name or supplied SHA-256 pointer by itself is not proof that the model generated the predictions. Change the minimum-case and maximum-drop policy in your review file before evaluation. A result without triggered conditions is not a certification.

On 323 held-out draws, five-neighbor candidate matched **286**, the three-neighbor comparator **281**, and fit-majority **33**. Neither method was correct on 32. Ten records favored the candidate and five favored the baseline, with some label-specific drops under the configured review threshold. These descriptive results are not evidence on another writer population or an OCR product.

[Model card](MODEL-CARD.md) · [Exact data and observed features](PROVENANCE.md) · [Rights](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
