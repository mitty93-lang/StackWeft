# PortStencil CPython release-origin model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

**Task.** Predict the older of two archived CPython source releases, not whether a file runs under every version or needs migration. Archive tags v2.7.18 and v3.10.19 supply the labels. Fit a complete Bernoulli naive Bayes model on fixed binary features from lexing, the Python 3.12 AST parse check, and conservative syntax markers. No raw token vocabulary, comments containing user text, or executable weights are exported.

**Holdout.** Match paths common to both releases under `Lib/`, exclude interpreter test, tutorial/demo, and specified separately licensed or packaging subtrees, and derive a stable hash group from each module/package family. Both release variants of a path and any paths in its package family belong to the same fold. Fit 760 files from 113 disjoint families, test 78 files from 34 different families. The classification threshold is fixed at zero.

| Held-out method | Correct out of 78 |
| --- | ---: |
| Fitted release-origin model | 68 (87.18%) |
| Python 3.12 AST parser alone | 67 (85.90%) |
| Legacy syntax markers alone | 65 (83.33%) |
| Majority / fixed older prediction | 39 (50%) |

The model wins by one file over the stronger simple comparator. Group sizes differ, the corpus is small, and performance is not a claim about external projects or runtime compatibility. Use the deterministic scanner for findings; predictions are for research and explicitly isolated from scanning and gate status.

[Complete weights](../../releases/portstencil/v0.1.0/verified-run/weights.json) · [Measured results](../../releases/portstencil/v0.1.0/verified-run/evaluation.json) · [Data and reproduction](../../releases/portstencil/v0.1.0/PROVENANCE.md).
