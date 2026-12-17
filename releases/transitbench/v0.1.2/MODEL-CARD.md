# TransitBench model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

**Intended use:** Offline scientific computing education and batch audits of original Q1–Q17 Kepler DR25 transit-fit summaries. Candidate-like/false-positive-like means agreement with a learned reproduction of historical automated vetting; it is not a physical-confirmation decision. No live control, scheduling or discovery claim.

**Model and baselines:** Portable logistic coefficients and seven input standardizations. The inputs are orbital period, transit depth, transit duration, fitted radius, model signal-to-noise, stellar effective temperature, and surface gravity. Candidate penalty strengths and decision thresholds are chosen on development data, including thresholds for radius-only and SNR-only comparators. Case IDs and disposition flags are never features. Model scores are not calibrated planetary probabilities. Missing, nonpositive supported-quantity values and out-of-range records are kept out of scored exports.

**Evaluation:** 8,054 authentic source rows, 59 missing fit values and two nonpositive values excluded. Hash split keeps each `kepid` entirely in one cohort: 4,747 fit rows/4,064 hosts, 1,656 development rows/1,414 hosts, 1,590 test rows/1,392 hosts. Of the test rows, 1,578 were within fitted input ranges. Against source `koi_pdisposition` labels on those same rows: model 1,208/1,578 correct and 76.7947% balanced agreement; radius-only 1,159 and 74.07288%; SNR-only 784 and 51.225627%; majority 763 and 50.0%. Balanced agreement averages the two per-label recall rates. Some predictors are fit by the same original pipeline whose decisions this benchmark approximates; those are not an independent new instrument or ground truth. Scope is one archive, one mission, and the stated range.

**Replay:** Follow [the exact public query](PROVENANCE.md), then run `python transitbench.py train dr25.csv replay`. Compare all six [verified outputs](verified-run/), including [weights](verified-run/weights.json) and [evaluation](verified-run/evaluation.json). The complete raw table is not included.

## Private v0.1.1 bounded tree comparison

The auxiliary candidate is a single data-only decision tree. Depth
choices 2–5 and score thresholds from 0.10 to 0.90 were compared on
the same earlier development hosts; leaf minimum 40 and balanced class
weights were held fixed. Depth 5 and threshold 0.50 were chosen before
scoring the reused frozen held-out host cohort. Identical seven original
features and fitted support were used for all methods. Native portable
inference exactly reproduced all 1,578 scored tree values from the
training runtime within 1e-13.

| Later comparison on matched held-out rows | Correct | Balanced agreement |
|---|---:|---:|
| Auxiliary tree | 1,328 / 1,578 | 84.332269% |
| Published logistic | 1,208 / 1,578 | 76.794700% |
| Published fitted-radius comparator | 1,159 / 1,578 | 74.072880% |

The tree alone correctly agreed on 206 records; the logistic alone on
86. These are matched archival pipeline labels, not true confirmed planets.
The model-development split is the same as v0.1.0; the evaluation is
not a new archive, independent instrument or new confirmation study.
The existing default is unchanged.

## Current opt-in model

See [the new selective disposition model card](MODEL-CARD-TRIAGE.md). Earlier tree evidence below remains unchanged.
