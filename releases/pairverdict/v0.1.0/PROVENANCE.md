# Measured source and exact held-out comparison

Semeion Handwritten Digit (1998), UCI Machine Learning Repository, [DOI 10.24432/C5SC8V](https://doi.org/10.24432/C5SC8V), [UCI source card](https://archive.ics.uci.edu/dataset/178/semeion+handwritten+digit), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original archive credits Tactile Srl (Brescia, Italy) as creator and describes its donation to the Semeion Research Center of Sciences of Communication in 1994. The 1,593 scanned and thresholded 16×16 handwritten digit sketches come from around 80 people.

Exact archive: https://archive.ics.uci.edu/static/public/178/semeion%2Bhandwritten%2Bdigit.zip

SHA-256: `6fb091394714cddda5751d4e1c2781ab094e7cf15de07917fb40e581f19efc75`. Only `semeion.data` is parsed. Training code packs the 256 observed binary pixels into 64 hex characters and retains the recorded one-hot digit target as an integer. No new drawings, inferred author identities or simulated samples are used. Included KNN reference records are transformed public drawings, not opaque coefficients or newly collected private information.

The original file does not provide writer IDs. Grouping before splitting uses exact feature-vector identity, with category-stratified, deterministic per-record order; no exact duplicate groups were present. 951 fit, 319 development and 323 holdout records. The evaluation does not establish writer disjointness, knowledge of source user identities, or independent sampling across participants.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
