# StackWeft AI Market Catalogue v0.1.2

This catalogue contains 30 domains, 181 categories and 28 named offerings. It adds Qdrant, Elasticsearch, Amazon Bedrock Knowledge Bases, and Neo4j AuraDB under Retrieval and enterprise knowledge. The four records link to provider documentation for each of the domain's six category IDs. Category coverage describes the records in this catalogue, not market share or endorsement.

Python 3.10+, standard library:

```
python stackweft.py --offerings --category SW-11-02 --format json
python stackweft.py --offerings --domain "retrieval and enterprise knowledge" --format csv
python init_catalogue.py
python -m unittest -v
```

Filter using the exact category ID and combine it with the existing domain, text, and category type filters. JSON output retains per-capability citations where present. Source URLs are documentation references; the CLI performs no network requests. The generator rebuilds the catalogue from the preserved taxonomy seed, historical named-offering seed, and the [new evidence records](retrieval-sources.json). Linked pages and product names retain their respective rights.

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
