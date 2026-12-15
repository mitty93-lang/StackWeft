# Data and exact reproduction

Supported by National Energy SO Open Data. Source: [NESO Historic Generation Mix and Carbon Intensity](https://www.neso.energy/data-portal/historic-generation-mix), [National Energy SO Open Data Licence v1.0](https://www.neso.energy/data-portal/neso-open-licence). Original code and the fitted model are MIT; the licensed data and fixture projections retain the NESO attribution. The publisher documents retrospective cleansing and decomposition for missing and irregular data. This release treats the archived field as the publisher's intensity estimate, not direct real-time measurement of marginal emissions.

Grid scope is Great Britain. The projection contains published half-hour DATETIME and CARBON_INTENSITY only, sampled from November 1, 2022 to March 31, 2023 inclusive. All 151 dates match 48 successive timestamps and numeric aggregate values; no invented rows, grid topology, equipment identifiers or personal records. The dates are interpreted in UTC for the archived dataset. The source endpoint is mutable; the included frozen projection is the supported exact replay input. The complete source CSV is captured locally but not redistributed.

    curl -fL 'https://api.neso.energy/dataset/88313ae5-94e4-4ddc-a790-593554d8c6b9/resource/f93d1835-75bc-43e5-84ad-12472b180a98/download/df_fuel_ckan.csv' -o generation.csv
    python gramsshift.py project generation.csv > replay-snapshot.json
    gzip -dc data/neso-snapshot.json.gz > bundle-snapshot.json
    cmp replay-snapshot.json bundle-snapshot.json
    python gramsshift.py train data/neso-snapshot.json.gz replay
    diff -r verified-run replay

Original CSV SHA-256: 6699af69330f25e6fa95bbe193499eb0866698b0cfacd0aea41c6ff27468e1b3. Uncompressed projected JSON SHA-256: f4a51d381aefab2a40f3d66c38e46029ae0b3522c753a005f0a860cb79cd82d4.
