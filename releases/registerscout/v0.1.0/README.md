# RegisterScout v0.1.0

Search a snapshot of 899 Federal Register document titles without uploading your query. RegisterScout builds a local SQLite full-text index, ranks matches, returns dates and source links, and applies an optional agency filter you choose. A complete offline model can suggest an agency without silently changing the result set.

    python registerscout.py build data/public-snapshot.json.gz register.sqlite
    python registerscout.py search register.sqlite 'endangered species' --limit 5 --weights verified-run/weights.json
    python registerscout.py search register.sqlite 'endangered species' --agency fish-and-wildlife-service

Requires Python 3.10 or newer with SQLite FTS5. The build creates a fresh index and refuses an existing destination. Search uses up to 20 literal normalized words, never passed-through SQL or full-text operator syntax. An unknown phrase returns no results, a malformed request exits 2, and an optional mismatching trained-model digest is rejected. An agency suggestion is descriptive, not a filter or a legal determination.

Every result carries its document title, recorded type, publication date and official FederalRegister.gov citation. Confirm official text and current applicability at the source; this archive is a limited government sample, not a current or comprehensive database.

StackWeft SW-11-04 Enterprise search, SWO-0026 [Elastic enterprise search](https://www.elastic.co/enterprise-search) functional reference. This release covers local indexed research with agency faceting and evidence links, without full product parity or API compatibility.

[Model card](MODEL-CARD.md) · [Data and replay](PROVENANCE.md)
