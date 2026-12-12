# StackWeft AI Market Catalogue v0.1.3

This catalogue contains 30 domains, 181 categories, and 35 named offerings. Seven new records cover the six categories in accessibility and inclusion. They include assistive captioning, speech communication, visual assistance, voice controls, guided accessibility auditing, and multilingual speech datasets. See [per-capability sources](accessibility-sources.json).

Python 3.10+, standard library:

```
python stackweft.py --offerings --domain "Accessibility and inclusion" --format json
python stackweft.py --offerings --category SW-28-01 --source-host support.apple.com --format json
python init_catalogue.py
python -m unittest -v
```

The source-host filter matches the exact hostname on primary and per-capability citations. It ignores case, without accepting a URL, port, wildcard, or implicit match on subdomains. The CLI operates offline. Named listings document the provider's described capability; the catalogue does not test accessibility effectiveness or recommend products.

The generator rebuilds from the taxonomy seed, historical offering records, and the two provider-source files. This release contains original mapping records, not copied provider documentation or audio datasets.

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
