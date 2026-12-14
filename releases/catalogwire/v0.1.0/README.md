# CatalogWire v0.1.0

CatalogWire helps analysts prepare a bounded USGS FDSN catalogue URL and inspect an archived CSV reproducibly. It validates typed records, rejects duplicates, filters exact dates and magnitudes, and can compare each recorded station-coverage gap with a historical reference. The client generates URLs but makes no outbound requests itself.

    python catalogwire.py uri 2022-01-01 2023-01-01 5.5
    python catalogwire.py select verified-run/example.csv 2023-01-01 2023-03-01 5.5
    python catalogwire.py inspect verified-run/example.csv --weights verified-run/weights.json
    python -m unittest -v

The bundled CSV contains 16 genuine archived records with only seven needed factual fields. This is an archive workflow, not a hazard system or operational sensor monitor.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
