# Source and full replay

Ciarelli, Patrick, and Elias Oliveira (2009), [CNAE-9](https://doi.org/10.24432/C51G7P), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The publisher provides 1,080 observed document vectors and nine class IDs as 856 anonymized frequency columns. The included examples copy the measured counts into sparse pairs without adding raw descriptions or company identities. The original software and fitted count model are released under MIT; numerical fixtures preserve upstream CC BY 4.0 and source credit.

    curl -fL 'https://archive.ics.uci.edu/static/public/233/cnae+9.zip' -o cnae.zip
    python sparseloom.py benchmark cnae.zip replay
    diff -r verified-run replay

Source SHA-256: 458957518ec4339e0fc456837a96d44419ef81ae61425a6cdf2451112f18fbaa. The sparse support group hash deterministically selects an approximately 60/20/20 fit, development and test split. The development-only selection compares fixed candidate methods with identical partitions. Weights contain the complete count representation; no corpus is fetched during inference. The full corpus is fetched independently, not included in the package.
