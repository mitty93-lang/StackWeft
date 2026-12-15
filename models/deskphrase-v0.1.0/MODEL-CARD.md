# DeskPhrase intent model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The complete local Bernoulli unigram/bigram model proposes date, time, timer or unsupported. Its weights contain the selected training vocabulary, class counts and class-specific binary token counts. The reported margin is a relative score, not a probability.

On 1,270 held-out human-authored CLINC utterances it classified 1,221 correctly (94.09% macro accuracy); always unsupported scored 1,180 correct, 25% macro. Correct per class: 28/30 date, 27/30 time, 29/30 timer and 1,137/1,180 unsupported. The model proposed a supported label for 43 unsupported phrases. The separate deterministic action guard accepted 0 of 1,180 unsupported and only 11 of 90 nominally supported phrases (3 date, 1 time, 7 timer). Other places, dates and complex scheduling are outside the grammar. This benchmark shows the tradeoff; it does not certify every possible phrase.

Fitting uses 999 deduplicated real training utterances with selected neighboring intents and dedicated human-authored OOS records collapsed to unsupported. Development selects a 0.5 score margin by macro accuracy. Official test does not choose model parameters. The published partitions are processed in train, development and test order to remove repeated normalized strings from later partitions. [Data and replay](https://github.com/mitty93-lang/StackWeft/blob/f2ff60c96e18f4dc642185db2bb5140758546584/releases/deskphrase/v0.1.0/PROVENANCE.md).

[Complete source](https://github.com/mitty93-lang/StackWeft/tree/f2ff60c96e18f4dc642185db2bb5140758546584/releases/deskphrase/v0.1.0) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/f2ff60c96e18f4dc642185db2bb5140758546584/releases/deskphrase/StackWeft-deskphrase-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/f2ff60c96e18f4dc642185db2bb5140758546584/releases/deskphrase/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/f2ff60c96e18f4dc642185db2bb5140758546584/releases/deskphrase/v0.1.0/verified-run/evaluation.json)
