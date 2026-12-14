# Original public data and transformations

Stolfi, D. (2017). Parking Birmingham. UCI Machine Learning Repository, [DOI 10.24432/C51K5Z](https://doi.org/10.24432/C51K5Z). [UCI source card](https://archive.ics.uci.edu/dataset/482/parking+birmingham) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Actual October–December 2016 data consist of car-park system identifiers, capacities, aggregate occupied spaces and source timestamps. The package republishes only a short worked CSV slice from the already-public licensed data; a user's own raw logs and private verification receipt stay local unless separately shared.

Exact archive: https://archive.ics.uci.edu/static/public/482/parking%2Bbirmingham.zip

SHA-256: `af7d1b1b5bb85aa6cbf0e5212d06e76470a7fbe6c42c86ea01bf4c36d3a56ad8`.

The ZIP contains only the pinned `dataset.csv`. We counted 35,717 CSV rows, excluded 5,441 invalid capacity/occupied ratios or fields, and collapsed 191 repeated facility timestamps. There were no conflicting timestamp/facility keys. The remaining input is bucketed to nearest half-hour in the supplied clock. At most one/latest reading per facility and half-hour contributes. The numerical learner uses average facility ratios from the intersection present in previous, current and next snapshots (at least five), with fit/development/test separated by calendar days. In inference, the future facility set isn't available; the weekly forecast reference uses the previous/current intersection. Unlike the holdout, that live estimate cannot guarantee that the sample of facilities will be the same at the next reading.

Creator: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
