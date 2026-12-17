# TransitBench selective disposition v0.1.2

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Purpose: route historical Kepler screening rows to a proposed archived label or a human review queue. This opt-in classifier combines the shipped depth-five tree with fitted monotonic calibration bins and independently frozen class thresholds. Complete data-only weights are evidence/tree-weights.json, verified-run/weights.json and evidence/triage-weights.json; calibration SHA-256: 84996e268a5985645c1c8c70c2f569e32ec56c054670a33713793ac2d3d4271f. The [operator quick start](TRIAGE.md) uses Python's standard library.

Training and calibration: the prior frozen tree used 4,747 fit rows. This release fit a calibration mapping and thresholds on 1,649 supported development rows, split by host star. The 1,578 supported held-out host rows were evaluated without refitting. It reached 531/568 archive-label agreement on proposed labels, held 1,010 for review, and proposed no candidate-like labels. These are retrospective labels, not an exoplanet discovery, operational observing decision, or physical probability. The original fit and evaluation remain intact and active defaults are unchanged.

[Machine-readable evaluation](evidence/triage-evaluation.json) · [Data and licensing](PROVENANCE.md) · [MIT](LICENSE)
