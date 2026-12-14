# IntakeSpool v0.1.0

IntakeSpool helps data engineers load yearly archived sensor batches into a local SQLite spool. Each import verifies the exact source SHA-256, checks the schema, and appends only at the year checkpoint the caller supplies. Repeating identical input gives a replay receipt rather than duplicating records. During later audit, the spool checks the stored row count, order and content before computing a historical reference against measured NOx.

The following commands use Python 3.10+ and its standard library. The last step reports all 16 real example rows without changing the database.

    python -c "import json; print(json.load(open('verified-run/example-load.json'))['source_sha256'])"
    python intakespool.py load sample.db 2015 verified-run/example.csv <printed-digest>
    python intakespool.py audit sample.db 2015
    python -m unittest -v

Replace the placeholder with the first command’s output. A later new year must supply its previously loaded last year as an explicit checkpoint, e.g. --expected-parent 2015. Exports pin the batch and weights hashes, report units as mg/m³, preserve source order without inventing timestamps, and flag feature values more than four training standard deviations from the mean. A feature-range flag indicates a review priority, not a finding about the equipment.

[Model card](MODEL-CARD.md) · [Original data and reproducibility](PROVENANCE.md) · [Weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
