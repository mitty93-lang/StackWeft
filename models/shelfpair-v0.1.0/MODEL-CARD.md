# ShelfPair · Offline basket recommendations · v0.1.0

**What it does.** ShelfPair ranks missing stock codes from the rest of a preexisting basket. It finds purchase associations in past gift-shop invoices and gives supporting basket counts so people can inspect where suggestions came from.

**What was trained.** A from-scratch compact count model for 128 common stock codes, including item supports and full pair support table with held-out-tuned smoothing. No customer numbers, invoices, raw purchase histories or purchased quantities are retained in weights. The model picks the strongest qualifying pair signal from the proposed basket and combines smoothed association with global frequency. Weights: [verified-run/weights.json](../../releases/shelfpair/v0.1.0/verified-run/weights.json).

**Observed on held-out customers.**

| Fixed test subset | Hits among first five | Hit rate | Mean reciprocal rank at five |
| --- | ---: | ---: | ---: |
| ShelfPair | 728 / 1,836 | 39.65% | .25514 |
| Global popularity | 179 / 1,836 | 9.75% | .05364 |

The input is [UCI Online Retail](https://doi.org/10.24432/C5BW33), authored by Daqing Chen: actual UK non-store retail invoices, 2010–2011, CC BY 4.0. Split by hashed upstream customer ID into 3,034 training, 660 development, and 641 test customers, with no customer overlap. Stock code cap and counts are set from training only. The development set selected the highest MRR@5 setting from four candidates; the test split was evaluated after configuration was fixed. The test has 2,715 baskets; 1,836 contained at least two chosen stock codes, and one was deterministically masked per eligible basket. This is historical missing-item retrieval, not evidence of a sales lift or how the model performs on future dates or new products. Automatic purchase or stock decisions are outside this workflow.

**Capability reference.** OpenAI [text-embedding-3-large](https://developers.openai.com/api/docs/guides/embeddings) documents recommendations using a relatedness score. ShelfPair implements a narrow product recommendation with observed basket counts, not text embeddings. The only measured comparison above is the local held-out popularity baseline.

**Reproduce.** `python train.py ./replay` retrieves one digest-pinned workbook with training/test data. Verify the reproduced JSON against [evaluation and examples](../../releases/shelfpair/v0.1.0/verified-run/), and see [PROVENANCE.md](../../releases/shelfpair/v0.1.0/PROVENANCE.md). Original code and docs MIT, derived weights and real examples CC BY 4.0.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
