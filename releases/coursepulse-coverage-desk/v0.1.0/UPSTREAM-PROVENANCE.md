# Data and exact training

Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2015). [Open University Learning Analytics dataset](https://doi.org/10.24432/C5KK69), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [authors' methods paper](https://doi.org/10.1038/sdata.2017.171) describes the collection. The packaged 56-row example consists only of summed historical clicks by course presentation and day. Names are published course codes, not personal identifiers. Neither original per-student rows nor identities are bundled.

1. [Download the pinned UCI ZIP](https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip), 46,748,244 bytes, SHA-256 `f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4`.
2. Run `python coursepulse.py train /path/to/source.zip --out reproduced`. The trainer verifies the archive and hashes its `studentVle.csv` member (SHA-256 `52668253d876c5becbcb72185977152700cecab2942aca807fecc3dd54b937f0`) while streaming only the aggregate course/day counters. Raw student and resource IDs are not parsed as features, retained in memory collections, joined to other tables, or saved.
3. Compare `reproduced/weights.json` and `reproduced/evaluation.json` against `verified-run/`. Public inference takes already-aggregated CSV and never needs the large original archive.

The generator sums measured clicks per observed day 0 through 209, combines contiguous groups of seven days, and never fills missing days with zeros. Earliest target is week 2. The latest target is week 29. The aggregate export has no enrollment, demographics, assessments or participant features. Tests mutate real examples only to exercise validators.
