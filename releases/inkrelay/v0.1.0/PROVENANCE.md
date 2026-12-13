# Measured data and reproduction

Prat, F., Castro, M., Llorens, D., Marzal, A., & Vilar, J. (2008). [UJI Pen Characters (Version 2)](https://doi.org/10.24432/C5FG8S). UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Recordings are stylus tablet traces from 60 writers. InkRelay uses the 26 isolated lowercase ASCII letters and the official writer partition. The sample contains three genuine held-out glyph traces with writer codes removed and reshaped to plain JSON. Anonymous writer codes appear in upstream training input only to define disjoint splits, not in weights or example. There are no synthetic training or test samples.

1. Download the [pinned UCI source ZIP](https://archive.ics.uci.edu/static/public/177/uji+pen+characters+version+2.zip) (2,304,811 bytes, SHA-256 `0881b522911b99d9922820289441b50fd3d307f71cd7f9cc70e86872424a5f90`).
2. If desired, inspect the member `ujipenchars2.txt` SHA-256 `cc56f72f8477e763dd06a44746ba05a679e9232468aac93b3a7aad46a0300d61`. The trainer automatically verifies both byte pins: `python inkrelay.py train /path/to/source.zip --out reproduced`.
3. Compare weights and evaluation in `reproduced/` against the files in `verified-run/`. The archive includes complete character prototypes as canonical JSON and standard-library code to regenerate them.

Normalization centers and scales the bounding box and samples within real pen-down paths along cumulative arc length; no straight connections are inserted across pen lifts. Features use an ordered path and occupancy grid. Tests alter authentic examples only to check validators. The baseline learns one occupancy centroid per letter.
