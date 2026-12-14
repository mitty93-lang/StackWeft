# SuiteMill model card

**Function.** Local model test management with a pinned manifest, grouped acceptance thresholds, exact evidence and CI-friendly status. Catalogue SW-13-05 Test management platforms and SW-07-02 trained model. [Google Cloud model evaluation](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/eval-overview) provides a managed evaluation reference. SuiteMill implements a narrow offline test-run/review function with numeric expected values and does not use or claim equivalence to the service.

**Fitted model.** Five reported chemical input values, one measured output (density, not perceived quality). Deterministic ridge fit with candidate linear and interaction bases and four positive regularization strengths, selected only on validation error. [Complete weights](../../releases/suitemill/v0.1.0/verified-run/weights.json) include the learned five-feature model and two separately fitted one-feature references. [Exact evaluation](../../releases/suitemill/v0.1.0/verified-run/evaluation.json) records the evidence. Original source and correspondence are in [provenance](../../releases/suitemill/v0.1.0/PROVENANCE.md).

**Same-case holdout.** On 763 exact-vector-group-separated real laboratory observations, MAE was 0.000534816726 fitted, versus 0.001318754991 sugar-only and 0.001383886144 alcohol-only. Sugar groups below 4, 4 to 10, and above 10 were fixed for the example. Their case tolerances passed 306/320, 277/290, and 148/153. Test policy thresholds are subjective demonstrators chosen before the run, not lab standards. No unseen batch, instrumentation or external dataset validation is inferred.

**Replay.** Fetch the byte-pinned archive in [provenance](../../releases/suitemill/v0.1.0/PROVENANCE.md) and run `python suitemill.py train original.zip replay`. The seven exact outputs are included. The original code is MIT; laboratory source, transformed examples and fitted weights retain CC BY 4.0 attribution. Read the [guide](../../releases/suitemill/v0.1.0/README.md) and [credits](../../releases/suitemill/v0.1.0/NOTICE).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
