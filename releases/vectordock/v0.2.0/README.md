# VectorDock v0.2.0 — persistent local vector workbench
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

VectorDock stores fixed-dimensional numerical vectors and scalar metadata in persistent SQLite collections. Its complete local workflow creates a collection, atomically imports/upserts records, searches exact cosine/L2/dot distances with type-exact filters, deletes records, exports a canonical logical snapshot, restores to a new database, verifies the restored database and runs multiple queries in one consistent read transaction. It is intended for local, offline numerical collections and reproducible historical observations.

## Quick start

Python 3.10+; standard library, no accounts or server. Extract the ZIP.

```sh
python -B vectordock.py create observations.sqlite ozone-archive 72 l2
python -B vectordock.py import-model observations.sqlite ozone-archive verified-run/weights.json
python -B vectordock.py query observations.sqlite ozone-archive verified-run/fixture-query.json --top 5 --where '{"year":2001}'
python -B store_workbench.py snapshot observations.sqlite snapshot.json
python -B store_workbench.py restore snapshot.json restored.sqlite --sha256 SNAPSHOT_DIGEST
python -B store_workbench.py verify restored.sqlite snapshot.json --sha256 SNAPSHOT_DIGEST
python -B store_workbench.py portfolio restored.sqlite example-portfolio.json
python -B -m unittest discover -v
```

Use the SHA-256 printed by snapshot, not the placeholder. The import uses the complete frozen normalized historical measurements. Local query and restored query return the same hits. The portfolio reports each query's ID, metric, hits and one snapshot digest, from the same consistent SQLite read transaction.

## Data and operations

Native create/upsert/query/delete/list/import-model and source training remain unchanged. Generic upsert accepts a JSON list of {id, vector, metadata} records. Metadata supplies only bounded scalar values. IDs are restricted to safe letter/digit punctuation; dimensions 1–512. Filters are scalar equality with the precise JSON type. Vectors must be finite; zero norm is rejected for cosine. Euclidean, cosine and negative dot distances are sorted ascending, with ID tie breaking. Snapshots use up to 128 collections, 10,000 total vectors and 25 MB canonical JSON. Restore validates all records, rejects duplicates, requires a trusted exact external digest and creates a separate file only after native SQLite replay and exact logical comparison. The original database is unchanged. A query portfolio has up to 64 named queries with collection, query vector, top and where. It uses one read transaction; it takes no write lock and executes no remote query.

The included UCI Ozone Level Detection transformed historical reference vectors retain CC BY 4.0. Source attribution and data hashes are in PROVENANCE.md. The 2004 held-out benchmark is a frozen historical evaluation, not current air quality predictions or safety alerts. The original native trained reference set and all five frozen outputs are retained. No new model, approximate index, PostgreSQL extension, distributed or managed serving claimed. Scope is catalogue SW-11-01, exact-search variant of pgvector SWO-0177.

Original MIT code grant retained and exact first-party Synthicsoft attribution license included. Keep backups private when they contain your own data; snapshots contain all stored vectors and metadata, not just hashes. See MODEL-CARD.md, PROVENANCE.md and NOTICE.
