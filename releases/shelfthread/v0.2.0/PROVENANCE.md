# Data provenance and replay

Project Gutenberg publishes a [machine-readable catalogue](https://www.gutenberg.org/ebooks/offline_catalogs.html). The release used its official 2026-12-14 CSV (21,290,329 bytes; SHA-256 8c06ec1c46751dc184b640b8a8ed5842c873ae3b621d575f8e76837f12f33eb6). Two independent downloads had matching bytes. The catalogue can change over time; a newer CSV is not this input. Use the digest to identify the exact vintage.

Only factual document identifiers, normalized titles, declared language/type, author-name strings for split grouping, and hierarchical library class initials are used. The underlying ebooks, subject prose and original catalogue are not bundled. Six catalogue facts are reproduced to demonstrate the model. Project Gutenberg’s bibliographic RDF supplies a [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) rights marker for catalogue metadata, distinct from rights or trademarks for book content. Project Gutenberg and the human cataloguers receive source credit. The software and fitted output artifacts are MIT.

    curl -fL 'https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv' -o pg_catalog.csv
    sha256sum pg_catalog.csv
    python shelfthread.py train pg_catalog.csv reproduced
    diff -r verified-run reproduced

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

v0.2.0 lineage: exact canonical original ZIP https://github.com/mitty93-lang/StackWeft/blob/9cbfc4c86d49b714bae1bc116901f6a2eff0ff64/releases/shelfthread/StackWeft-shelfthread-v0.1.0.zip SHA 832d28286a2f61e1aa9cb97a62abc3063547d9c9e571a450d4af7a1b9c096a64. Original native code, tests, all four frozen artifacts and legacy grant preserved. New local revision history, diff, restore and selected export are separate user-owned data workflows. Full catalogue is not bundled.
