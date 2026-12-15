# RegisterScout agency suggestion model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The local model suggests one of five issuing agencies from a Federal Register title. The complete parameters are training document totals and selected unigram/bigram occurrence counts per agency. The suggestion requires a known training feature and never hides or reorders search results. It does not infer legal status, official position, or whether an agency has jurisdiction.

**Heldout:** 118/141 archived 2024 titles versus 37/141 always predicting the largest training class. Fitting used 372 unique title families from 2021–2022. Development used 159 distinct 2023 title families and selected 240 features from three prespecified limits. Repeated normalized title families were excluded from later partitions; documents tagged with several sampled agencies were excluded from training and evaluation but remain searchable. Results reflect a sample of five unusually well-distinguished agencies and an early-year selection, not open-world coverage.

    python registerscout.py predict verified-run/weights.json verified-run/fixture.json
    python registerscout.py train data/public-snapshot.json.gz replay
    diff -r verified-run replay

[Data and exact reproduction](PROVENANCE.md)
