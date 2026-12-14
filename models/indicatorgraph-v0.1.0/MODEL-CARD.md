# IndicatorGraph model card

The task is to suggest official topic labels from an English indicator title. A TF–IDF profile per topic is learned from indicator names and their official multi-label graph edges. Topic profiles never read indicator values or code as input. The code prefix only determines which split owns a family. Development selects word-only or mixed word/character features; the selected word-only model is refitted on train and development then checked once on the test split.

| Method | First suggested topic matches any official topic | At least one match among first three |
| --- | ---: | ---: |
| Learned word profiles | 183/351 | 252/351 |
| Topic names' keyword overlap | 90/351 | 181/351 |
| Training topic popularity | 17/351 | 135/351 |

The holdout comprises 351 already-labelled indicators from 47 entire code-prefix families. Nine titles received no suggestions. Top-three is an any-match measure, not the percentage of all official labels recovered, and this is one source catalog. Related indicator titles can occur in different prefixes. The 134 nodes without official topic links remain explicitly unassigned; predictions are not claimed as verified World Bank labels and do not alter the snapshot.

[Complete model](../../releases/indicatorgraph/v0.1.0/verified-run/weights.json) · [Exact evaluation](../../releases/indicatorgraph/v0.1.0/verified-run/evaluation.json) · [Authentic source](../../releases/indicatorgraph/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and learned profiles MIT with World Bank CC BY 4.0 source attribution.
