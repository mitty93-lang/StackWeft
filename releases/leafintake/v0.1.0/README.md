# LeafIntake v0.1.0

LeafIntake gives a dataset steward a local handoff between incoming measurements and an export approved for downstream use. It checks declared provenance and the record shape, raises a review task when a trained classifier disagrees with the original label or sees an outlying measurement, and exports only explicitly accepted rows. The review file binds to the exact staged bytes. No source label is silently replaced.

This is a concrete local steward-review and release workflow for StackWeft SW-04-06, one of the governance capabilities represented by [Amazon DataZone SWO-0200](https://docs.aws.amazon.com/datazone/latest/userguide/what-is-datazone.html). It does not contact Amazon, enforce organizational access or authenticate reviewer identity. The release file is written locally; nothing is sent or published by the CLI.

## Run the example

Python 3.10+, no dependencies:

    python leafintake.py stage verified-run/example.json verified-run/weights.json stage.json
    python leafintake.py publish stage.json verified-run/example-review.json reviewed.json
    python leafintake.py train data/leaf.csv rebuilt
    python -m unittest discover -v

The example preserves three measured records and withholds two flagged records. For another batch in this open-data workflow, inspect its staged JSON, record an accept/exclude decision for each record, add notes to exceptions, and set the review file's `stage_sha256` to the SHA-256 of that exact file. An incomplete or stale declaration is rejected without producing an output. Existing destinations are never replaced.

[Model card](MODEL-CARD.md) · [Attribution and source](PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
