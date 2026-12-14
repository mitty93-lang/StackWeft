# TraceSpindle model card

**Intended function.** A local, reproducible trace for small model run review. SW-12-02 Tracing and logging and SW-07-02 trained models. [OpenTelemetry traces](https://opentelemetry.io/docs/concepts/signals/traces/) documents the named-stage and event evidence concepts. [Google Cloud Model Monitoring](https://docs.cloud.google.com/vertex-ai/docs/model-monitoring/overview) documents reviewing model inputs over time. TraceSpindle adopts those narrow local review functions without emitting OTLP, deploying a monitor, or claiming cloud integration.

**Model.** Four-feature, class-balanced regularized logistic fit (temperature, humidity, light and CO₂), plus a separate light threshold fit on the same training part. 6,129 fit and 2,014 development observations; regularization chosen on development balanced accuracy. [Complete weights](verified-run/weights.json) and [evaluation](verified-run/evaluation.json) included. The reference class and fitted score remain distinct and the raw margin is not a calibrated probability.

**Published test files.** Test1: 2,546/2,659 correct, 96.61% balanced accuracy, vs light 2,602/2,659 and 98.25%. Test2: 8,519/9,752 correct, 91.89% balanced accuracy, vs light 9,688/9,752 and 99.37%. Training-majority balanced accuracy was 50% in both. The same-room baseline is superior on both observed tests. Days, sensor placement, climate and room occupants are not external validation. The example intentionally omits absolute capture times. This release is not a live occupancy detector, an employment tool, an individual tracking tool or a device-control component.

**Reproducibility and rights.** Download the byte-pinned UCI source in [PROVENANCE.md](PROVENANCE.md) and run `python tracespindle.py train original.zip replay`. All five outputs are included. Original CLI MIT; original data, transformed examples and fitted weights CC BY 4.0 with the original contributor credited. See [guide](README.md) and [credits](NOTICE).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
