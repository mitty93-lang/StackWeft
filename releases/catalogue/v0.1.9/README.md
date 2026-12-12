# StackWeft AI Market Catalogue v0.1.9

The catalogue records 76 named offerings across 69 of its 181 categories. Seven new first-party records cover all six developer platform and integration categories.

Compare a previous catalogue with this one by stable ID:

```sh
python stackweft.py --against ../v0.1.8/catalogue-v0.1.8.json --format json
python stackweft.py --coverage --format json
```

The comparison reports added and removed IDs, fields changed on retained entries, and categories that gained their first named offering or lost their last. It compares the full snapshots offline. It ignores reordering in record lists, category memberships and category references. The default summary shows counts. A prior snapshot can come from any StackWeft release using the same schema.

[Developer platform sources](developer-sources.json) · [Release evidence](TEST-RESULTS.txt). Python 3.10+. Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
