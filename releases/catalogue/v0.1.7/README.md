# StackWeft AI Market Catalogue v0.1.7

The catalogue contains 181 categories in 30 domains and 62 named offerings. Seven first-party records span all six consumer-device categories, covering phones, wearables, home assistants, smart appliances, in-car features and device subscriptions. [First-party sources](consumer-sources.json).

```sh
python stackweft.py --coverage --domain "Consumer devices" --format json
python stackweft.py --coverage --missing-only --format json
python stackweft.py --offerings --category SW-30-06 --format evidence
python -m unittest -v
```

The offline Python 3.10+ coverage report counts listings per category and identifies categories without a named offering. Categories may share an offering; counts per category do not add up to a unique-offering total. `--missing-only` filters displayed rows and preserves totals for the selected scope. Zero records means the catalogue has no linked example yet. It is not a statement about market availability. The package contains original mappings and source links, not copies of provider documentation.

[Release evidence](TEST-RESULTS.txt). Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
