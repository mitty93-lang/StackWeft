# OpeningStencil · Offline opening continuation model · v0.1.0

**What it models.** Historical popularity of exact standard-chess opening sequences through the first six plies. Counts come from real Lichess games. The model folds in train-only suffix and ply popularity when ranking already observed continuations. It cannot evaluate tactics, merge transpositions, inspect legal moves, or predict who wins.

**Weights and baseline.** The package includes complete [opening count tables](../../releases/openingstencil/v0.1.0/verified-run/weights.json). The baseline orders the same observed continuations by popularity after the final input move at that ply, falling back to ply-wide popularity. The baseline and main model both produce no suggestions where the exact prefix did not have a retained table. Table coverage is finite, and displayed counts total the retained choices only.

| Chronological test, plies 4–6 | Top-1 on 40,362 covered | Top-1 across all 61,560 targets | Top-3 on covered |
| --- | ---: | ---: | ---: |
| OpeningStencil | 19,574 (48.50%) | 31.80% | 79.59% |
| Suffix popularity | 14,300 (35.43%) | 23.23% | 69.72% |

20,520 test games contributed three targets each. Both methods cover 65.57% of targets; unsupported prefixes count as misses in the all-target column. Fit: 79,871 games. Development: 19,452 games. The historical period, evaluation sizes per ply and results are in [evaluation.json](../../releases/openingstencil/v0.1.0/verified-run/evaluation.json). Accuracy measures prediction of the played move, not chess strength.

**Split.** Official January 2013 Lichess export. UTC dates January 1–21 fit the counts; January 22–26 select smoothing; January 27–31 are held out. Identical complete games by mainline move digest are deduplicated in favor of later partitions. Identical *opening prefixes* can naturally occur in all partitions because predicting a subsequent actual move after a previously observed prefix is the task. No player identities, ratings, URLs, outcomes or engine data are in the model or released practice set. Players may recur across dates; this is not an unseen-player benchmark.

**Related capability.** [Lichess Opening Explorer](https://github.com/lichess-org/lila-openingexplorer) indexes observed chess positions and continuations. OpeningStencil is a narrow offline model over short SAN prefixes; the only evaluated comparison here is its local suffix baseline.

**Reproduce.** `python -m pip install -r requirements-train.txt`, then `python train.py ./replay`. The trainer fetches the pinned zstd archive and verifies the SHA-256 before fitting. The offline use commands need no third-party packages. [Data source and rights](../../releases/openingstencil/v0.1.0/PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
