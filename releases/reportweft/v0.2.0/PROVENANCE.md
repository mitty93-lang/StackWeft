The World Bank, Tracking SDG 7: The Energy Progress Report, [Access to electricity (% of population), EG.ELC.ACCS.ZS](https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS). Indicator source CC BY 4.0. Includes originating SDG7 partner credit as listed by the World Bank. World Bank country metadata is used to exclude regional/other aggregates and obtain the display name. The example includes a short attributed subset, not the complete original extracts.

    curl -fL 'https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS?format=json&date=2005:2023&per_page=10000' -o indicator.json
    curl -fL 'https://api.worldbank.org/v2/country?format=json&per_page=400' -o countries.json
    python reportweft.py train indicator.json countries.json replay
    # Compare weights.json, evaluation.json, example.json, example-report.md individually.

Accessed 2026-12-14. Indicator SHA-256 bd5afef65487085bb3e572619960bdea466af79f54a0b959233aa428ca6b5e2e. Country metadata SHA-256 c9acf3932785191a649cbc04c3056af4cf64a236e5c3b49d49be25ddb0440bce. Historical values or metadata in later API responses can change. Original software and fitted outputs retain MIT. New v0.2.0 first-party code uses LicenseRef-NULLIFY-Attribution-1.0.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
