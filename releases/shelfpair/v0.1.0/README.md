# ShelfPair v0.1.0

ShelfPair reads a list of products already in a basket and suggests other products people bought in similar baskets. Use it to review add-on placements in a gift shop, compare stocking ideas, or learn how a transparent recommender is evaluated. It works offline with Python 3.11+ and no extra dependencies.

Download and extract the ZIP, then run:

```sh
python shelfpair.py rank verified-run/example.json
python shelfpair.py batch verified-run/example-baskets.csv verified-run/example-catalog.csv
python -m unittest discover -v
```

The rank command returns stock codes, a relative ranking score, and, when there is sufficient paired evidence, the known basket item and training pair count that drove the score. The batch command adds availability filtering: only actively marked stock codes are returned. The example returns stock codes 20685 and 85123A after filtering. These are historical gift-product IDs from the released corpus; the weights do not know stock outside this catalogue. Replace inputs with a local mapping/training run before applying the method to your own catalogue.

## Use your own inputs

- Rank JSON: a list of codes in an `items` field, optional `limit` (1–50), optional `baseline` to rank by overall popularity.
- Batch CSV headers: `basket,items` with `|` between codes in a row; inventory CSV headers: `sku,available` with `1` or `0`. Batch output is JSON with each basket and its suggestions. Keep case and five-digit code prefixes.
- Unknown stock codes appear in rank output. When none of the basket codes were in training, no products are suggested. Already present, out-of-stock, and omitted inventory codes are excluded from batch output. Scores rank relative association and are not purchase probabilities.

[Model card](MODEL-CARD.md) · [Provenance and licence](PROVENANCE.md) · [Weights and evidence](verified-run/)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
