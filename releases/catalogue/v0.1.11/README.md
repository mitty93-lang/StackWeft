# StackWeft AI Market Catalogue v0.1.11

Adds 30 sourced offerings: one in each domain, spanning products, resources, services, and tools. There are now 136 named offerings across 87 of 181 categories. Four categories gained their first named offering.

```sh
python stackweft.py --source-index --format json
python stackweft.py --source-index --category SW-26-06 --format json
python stackweft.py --against ../v0.1.10/catalogue-v0.1.10.json
```

The new source index groups exact evidence URLs, offering IDs and category IDs by hostname without network access. A hostname is not a provider identity or a measure of independence. It shows where evidence came from and which relationships it supports.

[New first-party sources](cross-domain-round2.json) · [Release testing](TEST-RESULTS.txt).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
