# IndicatorGraph v0.1.0

IndicatorGraph is an offline lookup and review tool for data-catalog curators. Find World Bank indicator names, see their official topic paths, and review possible tags for new records whose topic assignments are missing. Publish local approvals as a separate file; the tool never edits the official snapshot or sends data to the World Bank.

```sh
python indicatorgraph.py find 'renewable energy'
python indicatorgraph.py show NY.GDP.MKTP.CD
python indicatorgraph.py topic 3
python indicatorgraph.py review verified-run/example.json > review.json
python indicatorgraph.py export-review review.json verified-run/approval-example.json local-edges.json
python -m unittest discover -v
```

Supply an array of objects with a unique `key` and indicator `title`; add `code` only to verify an exact official record in this captured snapshot. Results clearly distinguish `official`, `provisional_review`, and `unknown`. An approval object names the `key`, `topic_id`, and explicit boolean `approved`. Exported edges are marked `curator_approved_local` and their receipt records the snapshot and supplied review hashes.

The model surfaced at least one official topic among three candidates for 252 of 351 held-out indicators, versus 181 for a topic-keyword comparator. Predictions remain suggestions; the data snapshot contains names and links only, no country values.

[Model card](MODEL-CARD.md) · [Source and replay](PROVENANCE.md) · [Complete weights](verified-run/weights.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
