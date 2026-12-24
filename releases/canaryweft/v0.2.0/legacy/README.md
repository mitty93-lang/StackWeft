# StackWeft Catalogue v0.1.24 | CanaryWeft

## About
StackWeft is a searchable AI-market reference for builders, analysts and buyers. The catalogue now records 526 first-party sourced offerings across 30 domains and 181 categories. This release adds one offering per domain across products, resources, services and tools. Public source, exact category IDs and linked provider evidence let readers reproduce the inventory and build their own exports.

CanaryWeft covers **SW-13-06 Regression and canary evaluation**. It helps model owners decide whether new predictions should pass a release check: compare both models on identical measured cases and reject a regression in any segment, even when aggregate results improve.

## Quick start
Extract the current [catalogue ZIP](https://github.com/mitty93-lang/StackWeft/tree/main/releases/catalogue). Use Python 3.10 or later; no package installation is required.

```sh
python stackweft.py --summary
python regression_gate.py paired-holdout.csv --max-mae-increase 0 --min-cases 30
python -m unittest discover -q
```

CanaryWeft reports 1,968 measured cases and passes all three temperature bands on the supplied example. See `paired-result.json` for the complete result. The CSV comes from CoilGauge's published evaluation, with measured outcomes from [the UCI Combined Cycle Power Plant dataset](https://doi.org/10.24432/C5002N), CC BY 4.0, by Pınar Tüfekci and Heysem Kaya. StackWeft added estimates, case IDs and temperature bands.

## Use on your own release
Supply a UTF-8 CSV with `case_id,segment,observed,baseline,candidate` in that order. Join predictions to measured outcomes before exporting; each case ID must appear exactly once. Use a shared output unit. The gate reports paired baseline and candidate mean absolute errors, the delta and worse case counts, overall and by segment. It returns 0 only when the full input and every segment meet both the minimum sample size and the allowed error increase; 1 indicates a regression or too few cases, and 2 indicates invalid input. It does not infer statistical significance or whether a missing segment should have been tested; define required segments when compiling the evaluation dataset.

See `cross-domain-round15.json` for this release's offering records. Use `python stackweft.py --help` to find catalogue export, evidence and search commands. Source is MIT; source data and third-party materials keep their own terms.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
