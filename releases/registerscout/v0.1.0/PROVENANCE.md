# Source and exact reproduction

US Office of the Federal Register and Government Publishing Office, [FederalRegister.gov API](https://www.federalregister.gov/developers/documentation/api/v1), documents endpoint. This archive republishes federal agency publication metadata only, not documents, public comments or submitted exhibits. The snapshot preserves agency titles, official links, type, dates and document identifiers. These are U.S. federal government metadata records; this project claims no copyright over them. Original code and fitted model are MIT; Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

At collection, up to 45 oldest documents per year (2021–2024) for each agency were selected using conditions[agencies][], conditions[publication_date][gte], conditions[publication_date][lte], per_page=45, and order=oldest. The agency slugs are the Department of Energy, EPA, FAA, USFWS and NOAA listed in the Python constants. Response fields were document_number, publication_date, title, agencies, type and html_url. No individual agency correspondence or case files are collected. The snapshot includes SHA-256 of the 20 original API response bodies by filename. Its uncompressed SHA-256 is 7f72c8f09b1e2b25ec70be454487c184e184d63225e103d4df6b0befb6a86ead.

To reproject saved API responses run:

    python registerscout.py project captured-pages/*.json > reprojection.json
    gzip -dc data/public-snapshot.json.gz > snapshot.json
    cmp reprojection.json snapshot.json
    python registerscout.py train snapshot.json replay
    diff -r verified-run replay

Republishing corrections can change future API responses; the included frozen capture supports byte-identical retraining without upstream access.
