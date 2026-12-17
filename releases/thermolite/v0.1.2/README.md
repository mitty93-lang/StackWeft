# ThermoLite v0.1.2 — Archived excursion review

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Use the same fixed ThermoLite model and empirical bands to review clusters of signed one-hour forecast misses. No new model, weights, registry entry, default, or device action. This is retrospective evidence from one home, not a validation for deployment.

1. Obtain the original SML2010 ZIP from the [UCI dataset page](https://doi.org/10.24432/C5RS3S), preserving the exact archive bytes. Required SHA-256: `c270da7bca968dba4c117c3580b56d49a5031afea5cbf483951aa21f174545fa`. Dataset copyright and CC BY 4.0 rights remain with the dataset authors; the raw archive is not bundled.
2. Run `python -B excursions.py /path/to/sml.zip`. Output is JSON. It reproduces the original calibration, uses the later file only for evaluation and checks all 2,400 signed outcomes independently against the generated bands.
3. Run `python -B -m unittest -q` for non-imputation and wrong-archive checks.

The expected report covers 1,200 eligible outcomes for each method. Model: 118 misses in 27 sampled excursions, longest 12 samples. Drift: 104 misses in 29 excursions, longest 10 samples. Fewer episodes is not better coverage. Excursions only attach exact observed 15-minute neighbors; the two 30-minute gaps are not filled. Counts describe sampled outcomes, not continuous excursion durations. See RESULT.json and original ThermoLite v0.1.1 provenance.
