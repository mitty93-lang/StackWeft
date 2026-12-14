# Source records

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- [Wikimedia Analytics Clickstream](https://dumps.wikimedia.org/other/clickstream/readme.html), CC0. Official [row format and filtering](https://meta.wikimedia.org/wiki/Research:Wikipedia_clickstream). Each row records an aggregate origin, destination, row type and count. Under-threshold link counts are rejected; non-link rows and self-links are omitted.
- [January 2025 Malay data](https://dumps.wikimedia.org/other/clickstream/2025-01/clickstream-mswiki-2025-01.tsv.gz), SHA-256 `d2885ad06c76324d1dcb85a302acdcc26489b5e9a0dc7b053730e3c55decb364`.
- [February 2025 Malay data](https://dumps.wikimedia.org/other/clickstream/2025-02/clickstream-mswiki-2025-02.tsv.gz), SHA-256 `6a0d482dc24ecc2dfb2f5e7619652382c485276c1a5166436933683b2caaf2aa`.
- [March 2025 Malay data](https://dumps.wikimedia.org/other/clickstream/2025-03/clickstream-mswiki-2025-03.tsv.gz), SHA-256 `c4f1b68bec7e08d6928f23bb0ea7308ef5c0eba2f9c71be222bcfa2ef3782864`.
- Engineering context: [Google’s recommendation re-ranking overview](https://developers.google.com/machine-learning/recommendation/dnn/re-ranking) describes candidate ordering. This implementation instead uses a small, interpretable count-based approach for one public link corpus, and does not use external services.
