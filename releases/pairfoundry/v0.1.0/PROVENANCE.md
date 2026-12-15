# Source rights and reproduction

Shini Renjith (2018), *Travel Reviews*, UCI Machine Learning Repository, DOI https://doi.org/10.24432/C56K6W, [official archive and description](https://archive.ics.uci.edu/dataset/484/travel+reviews). The UCI file contains aggregate numerical ratings prepared from TripAdvisor reviews for 10 destination categories. Its published license is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The archive contained only the numeric CSV, with no separately attached license restriction. No review text, login information, public identities, or row IDs from this source are included in the software package.

Input [exact official download](https://archive.ics.uci.edu/static/public/484/travel+reviews.zip), SHA-256 `85117f968e8efe83ffe2c63e8dcbbba0bda86f8580f51e0c41e7c2b7bac52336`. Numeric profiles are mapped to exact thousandths, deduplicated, sorted and deterministically split. One held-out numeric profile was renamed and formatted as the worked CSV example; its exported comparison JSONL is a derived example. Both inherit CC BY 4.0 attribution. Original program and fitted coefficients MIT.

From the extracted release path:
```sh
python pairfoundry.py fit travel+reviews.zip rebuilt
python pairfoundry.py pairs rebuilt/example.csv > rebuilt/pairs-example.jsonl
```
Compare all six files in `rebuilt` byte-for-byte with `verified-run`. All fitting and scoring can run offline from the downloaded file. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
