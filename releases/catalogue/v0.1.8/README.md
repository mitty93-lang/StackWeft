# StackWeft AI Market Catalogue v0.1.8

The catalogue contains 181 categories in 30 domains and 69 named offerings. Seven new provider and research records cover all six evaluation and assurance categories, including evaluation harnesses, benchmark data, audits, expert review, test management and regression testing.

```sh
python stackweft.py --provider-matrix --domain "Evaluation, verification" --format json
python stackweft.py --provider-matrix --category SW-13-03 --format json
python stackweft.py --coverage --missing-only --format json
python -m unittest -v
```

The offline provider matrix groups offerings by recorded provider and exact category. An offering can belong to multiple categories; the distinct total counts its ID once per provider. Provider display names are matched as recorded and are not a parent-company or market-share estimate. This release ships original classifications and links, not provider documentation or benchmark data.

[First-party sources](assurance-sources.json) · [Release evidence](TEST-RESULTS.txt). Python 3.10+. Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
