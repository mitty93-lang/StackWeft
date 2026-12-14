# QueueWeave v0.1.0

**Review support topics and export a checked assignment list.** QueueWeave helps support operations teams find which queue should review a local batch of short tickets. It suggests up to three of 16 everyday service queues, leaves unclear tickets for manual review, and records only the assignments a reviewer makes. It does not send messages, connect to an institution, authenticate users, answer questions, or take account actions.

## Run it

Use Python 3.11 or later. From the extracted ZIP:

```sh
python queueweave.py review verified-run/example.json --out review.json
python queueweave.py assign verified-run/example.json review.json verified-run/example-choices.json --out assignments.json
python -m unittest discover -v
```

The example uses numeric features of original held-out queries, not ticket text. For local review, supply a JSON `tickets` list in which each entry has an opaque `id` and a short `text` field. No text is echoed. Drop identifying or financial details before importing; simple pattern checks block some common sensitive patterns but do not anonymize anything. The exported queue list checks the review against the input and model, only records selected assignments and won't overwrite an earlier file.

## What was verified

On 577 official-test queries after duplicate and overlap removal, the model’s top choice matched **518**, versus **513** for word-only and **40** for the largest queue. Word-only was slightly better in the top-three comparison, **569** versus **566**. The development-selected review gate surfaced suggestions on 422 held-out cases, with 415 first choices matching the source. The other 155 stayed manual. Results cover only the stated 16 public English benchmark categories; they are not a live service guarantee or financial guidance.

[Model card](MODEL-CARD.md) · [Provenance](PROVENANCE.md) · [Weights](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Code MIT. Original CC BY 4.0 corpus credited in [NOTICE](NOTICE).
