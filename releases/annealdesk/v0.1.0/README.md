# AnnealDesk v0.1.0

Prioritize saved historical annealing dataset records for review. Run locally on an original 38-field CSV (archive schema with the recorded class removed). Output supplies suggested archive class, unfamiliar-field count, and log-score separation. No device connection, process recommendation, or certification.

```sh
python annealdesk.py review verified-run/example.csv
python annealdesk.py train reproduced
python -m unittest -v
```

Python 3.11+ standard library. The shipped model includes full vocabulary and counts; refitting from the bundled authentic UCI files reproduces weights and evaluation. See [model card](MODEL-CARD.md), [provenance](PROVENANCE.md), and [original field descriptions](anneal.names).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
