# AgendaCue v0.1.0
An offline review queue for meeting transcripts. Give it a timed CSV and it returns the original passages worth checking for requests or questions. It retains the speaker, timestamp and quoted text so an editor can jump back to the source. It never records audio, contacts a service, or asserts that anything remains unanswered.

## Run
Python 3.10+ standard library, no accounts or packages:
```sh
python agendacue.py queue verified-run/example.csv
python agendacue.py queue verified-run/example.csv --policy model
python -m unittest -v
```

Supply UTF-8 CSV with unique `id`, `speaker`, `start`, `end`, and `text` columns. Start and end are seconds from the recording start (0–86400). Each row is a short existing utterance. Use standard CSV quoting for commas and quotation marks. The output is JSON with the count of rows, selected review policy and candidate rows ranked by model margin, then timestamp and ID. A margin is not a probability. A bad row rejects the whole file with exit code 2 and no JSON. Protect this local output as you would the original transcript.

Use the default punctuation selector for routinely punctuated transcripts: it scored 0.7305 F1 on held-out meetings versus 0.7286 for the fitted selector. Choose the fitted selector when you want more recall and can review additional false positives. With question marks removed from the same record text the trained selector reached only 0.2668 F1; this is not a replacement for good punctuation or editorial review.

This is the local question-triage part of SW-16-02 Meeting assistants. It does not transcribe audio, infer ownership, summarize a meeting or decide whether a question was answered. Compare [Microsoft Teams intelligent recap](https://support.microsoft.com/en-us/office/recap-in-microsoft-teams-c2e3a0fe-504f-4b2c-bf85-504938f110ef) as a product-family example of revisiting transcript evidence; AgendaCue implements the narrower review-queue workflow, not equivalent coverage.

[Model card](MODEL-CARD.md) · [Provenance and reproducibility](PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and weights MIT. Bundled transformed AMI example utterances CC BY 4.0; see provenance.
