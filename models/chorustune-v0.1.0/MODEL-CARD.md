# ChorusTune model card

**Intended use:** test a recording-level acoustic calibration before deployment. The model summarizes 22 normalized MFCC features with a mean and standard deviation per feature. Fitting uses 27 whole recordings and one centroid per family. Nine explicitly labeled calibration recordings supply separate centroids. The interpolation ratio is selected on eight development recordings and the selected candidate is evaluated against its unchanged parent on 15 held-out recordings. The 59 eligible recordings are disjoint; one one-syllable source recording does not qualify for the summary contract.

| Method | Correct whole recordings | Macro recall |
| --- | ---: | ---: |
| Parent model | 9/15 | 0.55357 |
| Calibrated candidate | 9/15 | 0.34524 |
| Most common training family | 7/15 | Not used for promotion |

The candidate does not pass the gate: higher macro recall with no decline in whole-record accuracy on the same nonoverlapping review cohort. Both sets of complete weights are released. The parent is the recommended reference, not a field-hardened classifier. The holdout contains one recording for each of two families; the results cannot establish general field performance or a useful error estimate for rare taxa.

[Calibrated weights](../../releases/chorustune/v0.1.0/verified-run/weights.json) · [Parent weights](../../releases/chorustune/v0.1.0/verified-run/base-weights.json) · [Exact qualification receipt](../../releases/chorustune/v0.1.0/verified-run/qualification-result.json) · [Original measurements](../../releases/chorustune/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and fitted summary model MIT; attributed sample and derivative measurement summaries CC BY 4.0.
