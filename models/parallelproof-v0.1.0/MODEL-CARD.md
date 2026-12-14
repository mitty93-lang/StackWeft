# ParallelProof language QA model

One complete character-trigram model distinguishes six fixed Latin-script labels on the scoped FLORES data. It is not a multilingual translator or a proof that a segment belongs in a position; checksum alignment is separate. Locale predictions can confuse Bosnian and Croatian, especially where authentic expressions overlap.

Whole aligned IDs separated initial fit (4782 rows) and development (1200 rows) within official dev. The selected character-trigram model refits on 5982 dev rows, then evaluates on official devtest after excluding 0 aligned ID groups with any normalized exact segment duplicated in dev. No devtest labels select weights. Because both source partitions share a corpus, this is a local labeled QA benchmark and not comparable to models evaluated on untouched FLORES after unrelated training.

| Held-out 6072 segment records | Correct |
|---|---:|
| Selected character trigram | 5290 |
| Character presence baseline | 4499 |
| One fixed locale | 1012 |

FLORES-200 SWO-0374 matched parallel text structure for six scoped languages. [Provenance](../../releases/parallelproof/v0.1.0/PROVENANCE.md) · [Weights](../../releases/parallelproof/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/parallelproof/v0.1.0/verified-run/evaluation.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
