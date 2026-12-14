# PathShelf v0.1.0

PathShelf helps Malay Wikipedia editors and reading-list curators choose related articles without a visitor profile or a live service. Enter the title of an article. Review the pages people actually followed next, compare recent and pooled evidence, then save only the links you've chosen. The output is a local JSON reading list. It doesn't edit Wikipedia or contact readers.

## Start here

Use Python 3.11 or later; no packages or account needed. From the extracted ZIP:

```sh
python pathshelf.py compare verified-run/example.json
python pathshelf.py review verified-run/example.json > review.json
python pathshelf.py assemble review.json verified-run/approval-example.json reading-list.json
python -m unittest discover -v
```

Change the example request to a supported title to review a different origin. Use your own JSON array of exact proposed titles to approve. For the most recent profile, use `--weights verified-run/recent-weights.json` on both `review` and `assemble`. The export rejects changed review evidence and unreviewed links; it includes the reviewed profile and both hashes. Use a fresh output filename.

## What the evidence says

On 282,415 eligible March 2025 transitions, the pooled list accounted for 161,438 top-five hits (57.16%), compared with January only 157,739 (55.85%), February only 162,234 (57.44%), and generic popularity 2,511 (0.89%). The February-only result is slightly stronger in that month, so both profiles ship. The experiment measures alignment with published aggregate behavior, not editorial quality, causal uplift, or personalized engagement. The tool abstains outside the 300 article subset with enough January evidence.

[Model card](MODEL-CARD.md) · [Source and data license](PROVENANCE.md) · [Benchmark](verified-run/evaluation.json) · [Weights](verified-run/weights.json) · [Recent weights](verified-run/recent-weights.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC; MIT code. Wikimedia aggregate data is CC0, credited in [NOTICE](NOTICE).
