# LocaleLens · Language consistency in localization exports · v0.1.0

**Task.** Choose among Spanish, French and Portuguese for a sufficiently long text string. The localization audit compares that guess with a declared locale and marks rows that need review. LocaleLens does not translate text, differentiate regional varieties or detect every language.

**Model.** Character bigrams, trigrams and four-grams are normalized and mapped to stable hashed feature IDs. The model uses 2,100 smoothed relative document-frequency features, estimates held-out labels with the complete [weights](../../releases/localelens/v0.1.0/verified-run/weights.json), and chooses the review cutoff on the development split. Score-share expresses score separation, not a calibrated probability. The baseline is a fixed common-function-word matcher across the same three choices.

| Official filtered holdout | Correct | Accuracy |
| --- | ---: | ---: |
| LocaleLens | 1,998 / 2,019 | 98.96% |
| Function-word baseline | 1,846 / 2,019 | 91.43% |

The development-chosen score-share cutoff of .48 accepted all 2,019 eligible test rows, including the 21 errors. It did not improve accuracy on this held-out set. The audit also reports unsupported locales, short strings and potential mismatches.

**Data and evaluation.** Training, development and reserved test follow the GSD treebanks' official first-party splits. Text is normalized for exact deduplication; ambiguous normalized sentences across label classes and copies of reserved normalized sentences in earlier splits are removed. Repeated normalized rows within a split count once. Cases with fewer than 16 letters are outside the reported held-out benchmark. This is a dataset-held-out test, not proof of translation quality, unseen languages, new domains, organization-specific strings or differences between Brazilian and European Portuguese. Exact split counts, digests and confusion matrices are in [evaluation.json](../../releases/localelens/v0.1.0/verified-run/evaluation.json).

**Capability reference.** [DeepL text translation](https://developers.deepl.com/api-reference/translate/request-translation) documents a detected source language field when processing text. LocaleLens implements narrow offline language inspection and does not use the service. The measured baseline is local, not a DeepL comparison.

**Reproduce.** Run `python train.py ./replay` to fetch the exact nine pinned sources and verify each SHA-256 before training. [Provenance and rights](../../releases/localelens/v0.1.0/PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code MIT; derived weights and adapted examples CC BY-SA 4.0.
