# Data and reproduction

Krilova, N., Kastalskiy, I., Kazantsev, V., Makarov, V., & Lobov, S. (2018). [EMG Data for Gestures](https://doi.org/10.24432/C5ZP5C), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Recorded static gesture windows were measured with an eight-channel MYO bracelet on 36 participants. The bundled six-row example contains only calculated window summaries and original class references, no raw measurements, file dates or participant IDs. Subject codes are used temporarily to separate fit and holdout people; the release exports their group hashes only.

1. [Download the pinned UCI archive](https://archive.ics.uci.edu/static/public/481/emg+data+for+gestures.zip), 17,699,840 bytes, SHA-256 `e82247b6478e5a1c5ad621c1f2cc1bb878547c51f01f4e6226abb2a4819ce4ee`.
2. Run `python gesturebench.py train /path/to/source.zip --out reproduced`. Archive integrity and the 36 subject / 72 session structure are checked before fitting.
3. Compare generated `weights.json` and `evaluation.json` with the matching files in `verified-run/`. The dataset contains genuine recordings only, including physically measured derived summaries; tests alter sample inputs to exercise bad-data handling, not to train.

Historically labeled source segments are not the same as live interpretation: the name for a pattern is a survey label, not authorization to perform a gesture or transmit a signal.
