# HTRU2 data provenance

R. J. Lyon, HTRU2, version 1, [DOI 10.6084/m9.figshare.3080389.v1](https://doi.org/10.6084/m9.figshare.3080389.v1), distributed by the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/372/htru2) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 2026-12-12. The dataset describes pulsar candidates from the High Time Resolution Universe (South) survey. The training archive is retrieved separately from UCI. One held-out feature row is redistributed as JSON with its original numeric values and no label. MIT applies to StackWeft software and trained coefficients, not upstream data.

Archive: `ba442c076dd22a8952700f26e38499fc1806037dcf7bea0e125e6bfba393f379`; `HTRU_2.csv`: `b13b4d8929e96ecd196e464c1c8a454c3ac2ffa631015f6388957531a9923f59`. The reader parses finite binary64 numbers, groups by the exact feature vector, retains one row per consistent group, and rejects conflicting labels by excluding the group. No duplicate or conflicted vectors occurred. Dataset-wide SHA-256 bucket assignment uses only feature values; disjoint splits are fingerprinted before final testing. No records from other surveys were added.

StackWeft project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
