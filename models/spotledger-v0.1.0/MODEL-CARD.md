# SpotLedger v0.1.0 model card

**Use.** Teach ML probability calibration and ranking from historical space-weather observations. The target is whether at least one C-class flare was recorded during the following 24-hour source window. This is an archival educational model, not a current forecast, alert, or operational decision tool.

**Weights.** Complete categorical class counts, denominators and validation-selected evidence weight. The ten source features consist of the pre-window morphology, activity, evolution, prior 24-hour activity and associated coding descriptors. The model uses Laplace-smoothed categorical evidence with a validation-selected tempering coefficient of 0.5.

**Split and benchmark.** 677 train, 201 validation, and 188 held-out records from the corrected 1978 UCI archive; groups of identical ten-feature vectors are protected from split leakage. Entity and day identifiers were unavailable, so region/day-disjoint or temporal generalization is not established. The only tuned parameter was selected using validation, never the held-out labels.

**Results.** Held-out Brier score 0.15760915 versus 0.19248202 using prior activity alone and 0.19316442 using constant train prevalence. At fixed review budget 47, the complete model found 24 of 45 recorded positives, versus 12 and 10. Score and ranking were independently recomputed with decimal arithmetic. Bucket-level statistics are in the reproduced report.

[Complete weights](../../releases/spotledger/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/spotledger/v0.1.0/verified-run/evaluation.json) · [Provenance](../../releases/spotledger/v0.1.0/PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
