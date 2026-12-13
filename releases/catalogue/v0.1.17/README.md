# StackWeft Procurement Shortlist and AI Catalogue v0.1.17

## About

The shortlist helps procurement teams and technical reviewers turn specific market requirements into a source-linked provider comparison. It shows which requested category IDs each provider covers, what it does not cover, and the individual offering behind each match. A provider can meet multiple categories via different offerings; the tool does not infer interoperability, pricing, or present availability. Publishing the ranking code and evidence lets anyone reproduce the shortlist from the same catalogue, extend it with review records, or apply it to another snapshot.

This release adds 30 named offerings, one in each category domain, and first records public-service support and procurement oversight. The catalogue now has 316 offerings across 179 of 181 categories.

## Quick start

Extract the ZIP, then use Python 3.11+:

```sh
python shortlist.py SW-11-01 SW-11-02 --min-covered 2
python shortlist.py SW-11-01 SW-11-02 --min-covered 2 --format csv
```

The example requests vector databases and hybrid retrieval. It finds one provider, Qdrant, with recorded evidence for both requirements. JSON preserves the match tree and unmapped requirements. CSV gives one row per cited offering-to-category relationship, useful for a review spreadsheet.

## Reference

Supply one to 30 distinct category IDs and a minimum coverage from one to the number requested. Exact provider labels group together; no inferred corporate aliases. Use `--catalogue` to compare another validated snapshot. The report hashes the exact source catalogue and retains recorded observation dates. A missing match is a research gap, not evidence no product exists. The offline HTML browser remains available with `python offline_browser.py market.html`. Run `python -m unittest discover -q` for package tests. Review the new [first-party source records](cross-domain-round8.json).

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** MIT.
