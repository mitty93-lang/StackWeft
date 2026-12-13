# LocaleLens v0.1.0

LocaleLens checks a saved localization CSV for text that appears to be in the wrong language. It supports Spanish, French and Portuguese. Use it to catch a French sentence placed in a Spanish column or to find strings too short to identify before sending an export for human review. It runs on your computer, does not upload text, and does not rewrite translations.

## Run it offline

Extract the ZIP and use Python 3.11 or newer:

```sh
python localelens.py audit verified-run/example.csv
python localelens.py label verified-run/example.json
python -m unittest discover -v
```

Audit expects `id,locale,text` in UTF-8 CSV. The locale may include a region such as `pt-BR`; LocaleLens checks only the base language. Audit returns one JSON line per row with its ID, declared locale, guess, score-share and reasons to review. It does not repeat your source strings. The included `review-demo` row uses a genuine source sentence with a deliberately mismatched declared locale to exercise the check. Unsupported locales and short rows are left for reviewers, and a score is not a verified language label.

The full model, usage examples, original training code and fair baseline evaluation are included. See [model card](MODEL-CARD.md), [provenance](PROVENANCE.md), and [weights and evaluation](verified-run/).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
