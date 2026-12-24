# VectorDock v0.1.0

VectorDock is a persistent local database for exact nearest-neighbor search. Create fixed-dimension collections, atomically upsert vectors and metadata, filter before ranking, and delete by ID. Connection reopening preserves the collection; queries use read-only SQLite.

    python vectordock.py create observations.sqlite ozone-archive 72 l2
    python vectordock.py import-model observations.sqlite ozone-archive verified-run/weights.json
    python vectordock.py query observations.sqlite ozone-archive verified-run/fixture-query.json --top 5 --where '{"year":2001}'
    python vectordock.py list observations.sqlite

For arbitrary collections a generic upsert file is a JSON array of objects with id, vector and metadata. Filters use type-exact scalar equality. A bad dimension or duplicate batch ID rejects the whole batch without partial writes. Delete accepts the database, collection and ID.

SW-11-01, [pgvector SWO-0177](https://github.com/pgvector/pgvector) exact-search variant only: cosine, L2, and negative inner-product distance over filtered candidates. No PostgreSQL extension, approximate index, distributed serving or broader provider parity.

[Model card](MODEL-CARD.md) · [Source and data rights](PROVENANCE.md) · [Complete weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
