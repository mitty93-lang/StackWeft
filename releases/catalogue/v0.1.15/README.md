# StackWeft AI Market Catalogue v0.1.15

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

This release records 30 new sourced offerings, one per domain across products, tools, resources and services. Eighteen categories receive their first named listing. The catalogue records 256 offerings across 163 of 181 categories; 18 have no listing. The addition covers market categories, not a count of all vendors or listings available.

## Evidence review queue

```sh
python stackweft.py --evidence-review 2027-03-13 --review-days 90 --format json
python stackweft.py --evidence-review 2027-03-13 --type service --format summary
python -m unittest discover -q
```

The queue emits every qualifying offering-to-category citation with an explicit review date, the age of its recorded observation, and the first-party URL. The default threshold is 90 days. A due entry means the recorded observation reached the review threshold; it does not mean the cited page or offering changed. The command is offline. Source records for the new entries are in [cross-domain-round6.json](cross-domain-round6.json).
