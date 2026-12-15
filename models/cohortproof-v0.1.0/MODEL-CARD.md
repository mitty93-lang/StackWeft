# CohortProof historical portfolio model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

This fitted historical logistic comparison estimates aggregate next-month missed-payment risk on I-Cheng Yeh's archived 2005 Taiwan corpus. It supports model-risk evaluation only. It does not make or justify lending or account decisions. The workflow never outputs individual scores or decisions and requires the exact public original corpus for replay.

## Held-out results

The source supplies 30,000 unique anonymized row keys in one historical window. Salted deterministic hashing assigned 19,566 records to fitting, 4,479 to development selection and 5,955 strictly to holdout (1,355 observed defaults). The holdout separates account records, not years, lenders or regions. Feature selection was a predeclared whitelist of bill/payment aggregates and repayment delays; no credit limit, gender, age, education, marital status or account key was used as a scoring feature. The comparison uses the same exact holdout for the candidate, a one-feature latest-delay logistic fit and the fit-set prevalence.

- Overall Brier score: 0.143294677 candidate, 0.150966542 latest-delay baseline and 0.175811722 prevalence baseline. Lower is better. Relative improvement against the stronger simple baseline is 5.08%; paired 1,000-resample 95% interval for absolute improvement is [0.005195647, 0.009984967], under an exchangeable-rows assumption.
- Overall ROC AUC: 0.758989251 candidate vs 0.688756056 latest-delay baseline, 0.5 prevalence.
- No recent delay: 5,310 held-out records, Brier 0.131642589 vs 0.140525208. Recent delay: 645 held-out records, candidate was worse, 0.239221164 vs 0.236925435. This subgroup regression is retained and is a reason not to generalize the portfolio improvement.
- Mean candidate held-out probability 0.222968261 vs observed rate 0.227539882. A matching mean does not establish calibration for all ranges or cohorts. Complete per-cohort results are in out/evaluation.json.

This is retrospective evidence; it does not establish temporal validity, external issuer performance, suitability for real lending, or fairness. Do not use this artifact to score any applicant, set credit terms, or infer protected characteristics.

Source: Yeh, I. (2009), [Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived model weights and aggregate evidence retain CC BY 4.0 data credit; original code MIT. Original data not redistributed.

[Source](https://github.com/mitty93-lang/StackWeft/tree/2707ca4bba6a099d8623dc392e87d06900af426a/releases/cohortproof/v0.1.0) · [ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/2707ca4bba6a099d8623dc392e87d06900af426a/releases/cohortproof/StackWeft-cohortproof-v0.1.0.zip) · [Complete model and comparator weights](https://raw.githubusercontent.com/mitty93-lang/StackWeft/2707ca4bba6a099d8623dc392e87d06900af426a/releases/cohortproof/v0.1.0/out/weights.json) · [Aggregate evaluation](https://raw.githubusercontent.com/mitty93-lang/StackWeft/2707ca4bba6a099d8623dc392e87d06900af426a/releases/cohortproof/v0.1.0/out/evaluation.json).
