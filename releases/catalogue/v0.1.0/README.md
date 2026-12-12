# StackWeft

A catalogue of the AI industry: products, tools, resources and services across the value chain and application markets.

The starting taxonomy has 30 domains and 180 category records. It covers infrastructure, data, research, classical and generative models, developer tooling, assurance, consumer and enterprise software, and sector offerings. Category records describe market segments. The starter also contains eight named offerings with a provider, category mapping, observation date, and official source.

Use Python 3.10+ to query the starter catalogue.

```
python stackweft.py
python stackweft.py --type service --format csv
python stackweft.py --offerings --format csv
python stackweft.py --domain research --format json
python -m unittest -v
```

The initial taxonomy draws on the OECD AI market and infrastructure reports, Stanford HAI's AI Index and the NIST AI risk-management profile. The source registry distinguishes domain references from sources for individual offerings. Preserve category IDs when adding coverage and keep a separate release status for implemented software.
