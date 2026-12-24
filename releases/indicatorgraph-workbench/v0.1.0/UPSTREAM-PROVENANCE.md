# IndicatorGraph data and replay

World Bank, [World Development Indicators](https://datacatalog.worldbank.org/infrastructure-data/search/dataset/0037712/world-development-indicators), [World Bank Data Catalog license terms](https://datacatalog.worldbank.org/public-licenses), CC BY 4.0. The captured first-party [Indicator API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries) response uses source ID 2. The preserved snapshot was retrieved December 14, 2026 UTC and projects only official indicator IDs, titles and topic relationships. It excludes source organizations, descriptive source notes, measured values, and logos. Topic suggestions are original derived outputs, not World Bank endorsements or revisions.

```sh
python indicatorgraph.py train replay
diff -r verified-run replay
python fetch_catalog.py fresh-wdi-snapshot.json
```

The official metadata is live. Use the released preserved snapshot for exact historical reproduction; a fresh re-fetch matches only when the source projection is unchanged. Released projection SHA-256: `2db6b53315e0f405ae8f8f162fb5225f82ca83559a5b08da5e290cbe1f70b759`.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
