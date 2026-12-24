# LexBridge v0.1.0

LexBridge gives English-to-German localization reviewers a complete offline translation-memory workflow: extract supported Fluent labels, look up existing human translations, approve the ones that fit, and export a new Fluent file. An existing file is never overwritten. Each suggestion links back to its source string and file key so the reviewer can judge context rather than trust a match blindly.

```sh
python lexbridge.py review verified-run/example.json
python lexbridge.py export verified-run/example.json verified-run/approval-example.json reviewed.ftl
python -m unittest discover -v
```

For your own files, run `python lexbridge.py extract source.ftl > messages.json`, then `python lexbridge.py review messages.json > suggestions.json`. Prepare explicit approvals as an array of `key`, exact English `source`, reviewed German `translation` and boolean `approved` records. Then run `python lexbridge.py export messages.json approvals.json translated.ftl`. Use the saved English value as shown; stale approvals are rejected.

The first release handles single-line plain labels and attributes. It leaves Fluent variables, selects, markup and multiline text for manual handling and never silently changes them. Fuzzy matches are suggestions, not machine-translated text or automatic publication.

[Model card](MODEL-CARD.md) · [Original source and replay](PROVENANCE.md) · [Complete learned ranker](verified-run/weights.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
