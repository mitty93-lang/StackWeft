# ShelfThread title-to-shelf model

Suggests up to three broad Library of Congress classes from English bibliographic titles alone. The original release trains a multinomial model with single words and adjacent word pairs; the complete count and denominator tables are included. Six broad shelves are supported: philosophy and related fields, world history, social sciences, language and literature, science, and technology. The model abstains when vocabulary has no overlap.

| Frozen author/title-family holdout, 4,283 records | First guess | First three | Macro first-choice accuracy |
|---|---:|---:|---:|
| Selected model | 3,030 | 3,885 | 55.86% |
| 1,800-term word-only model | 2,971 | 3,849 | 51.36% |
| Most common training shelf | 2,185 | — | 16.67% |

The holdout was kept out of selection. Connected groups share an exact author-name string or normalized title; all records in a group go to the same split. The split is 37,324 initial fit, 2,293 development, and 4,283 holdout over 43,900 eligible official catalogue entries. The final models refit on 39,617 records. The selected model covers 4,218 holdout records and abstains on 65; reported top-k counts include abstentions as misses. Shared or alternate author names and titles cannot prove fully disjoint real-world people or editions. Selected class counts and coverage are in the evaluation. Do not use this model to assign an official call number, for non-English classification, or to replace a cataloguer.

**Mapped capability:** [Microsoft OneNote tag search](https://support.microsoft.com/en-us/onenote/onenote-help-and-learning/search-for-tagged-notes-in-onenote) provides note-tag find and summary. ShelfThread implements local user tags, title suggestions and filtered retrieval, not a OneNote integration.

[Weights](../../releases/shelfthread/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/shelfthread/v0.1.0/verified-run/evaluation.json) · [Data provenance](../../releases/shelfthread/v0.1.0/PROVENANCE.md) · [Guide](../../releases/shelfthread/v0.1.0/README.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
