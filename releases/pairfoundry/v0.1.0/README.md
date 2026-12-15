# PairFoundry v0.1.0

Build ranking data from ratings you already collected. PairFoundry converts numeric profiles into response pairs with a clear winner, drops ties and items too close to call, removes exact duplicate profiles, and keeps all pairs from a profile in one stable split. Use it to test a ranker without the same profile appearing on both sides of evaluation.

With Python 3.10+ and no additional packages:
```sh
python pairfoundry.py pairs verified-run/example.csv --minimum-gap 250
python pairfoundry.py score verified-run/weights.json verified-run/example.json
python -m unittest -v
```

The built-in archive example has 10 travel rating categories. For your own categories, pass them in the CSV's written order: `python pairfoundry.py pairs ratings.csv --columns clarity accuracy completeness`. Use one row per handled profile with a unique local `row_id` followed by the category codes. Ratings must be 0–4 with no more than three decimal places. The default gap is 0.250; a pair at exactly the threshold is omitted. JSON lines carry preferred/other labels, measured difference in thousandths, the assigned fit/test split and a stable profile fingerprint. Personal row IDs aren't emitted. Fingerprints can be linked across exports with an identical schema and are not anonymization; retain source-data permissions.

The bundled scorer is an optional, standalone reference for the documented Travel Reviews schema, not a universal ranker. Given five measured category ratings, it estimates the user's aggregate ratings for five remaining categories. It improved the frozen baseline from 1,467 to 1,492 correct orders out of 1,562 held-out informative pairs. [Model card](MODEL-CARD.md) · [Data and reproducibility](PROVENANCE.md).

This is the scored-survey conversion variant of SW-05-06 Preference dataset creation. [Label Studio pairwise classification](https://labelstud.io/templates/pairwise_comparison) records a manual choice; this utility starts from existing ratings and creates related labels for local analysis. It does not gather preferences, call external annotation services, or forecast bookings.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and weights MIT; transformed numeric example CC BY 4.0.
