# LexWeft v0.1.0

**In plain language.** If you keep a directory of guides, answers, or notes,
LexWeft helps you find the passage that addresses a question. Give the tool a
question and a local file of passages with source labels. It returns ranked
excerpts and shows where each came from. Use the included Python FAQ to try
a question about sorting before pointing it at your own collection. The
included model turns text into 48 numbers you can compare: developers can
embed two passages without uploading them or relying on a paid API.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About and installation

LexWeft implements the software capability **SW-11-02 Hybrid retrieval**.
It combines BM25 keyword scoring with a small learned embedding for evidence-
linked search. The release includes the complete model, trainer, licensed
source corpus, benchmark, and reproducible ZIP. Inference uses only the Python
3.10+ standard library. The tool never fetches the citation field or sends a
query anywhere.

```sh
python lexweft.py search "How do I sort a list of dictionaries?" --top 3
python lexweft.py embed "Sort a list using a key"
python lexweft.py batch data/queries-test.json --top 2
python -m unittest -q
```

The first result links to Python's guidance on sorting by a key. Some queries
benefit from keyword-only ranking; use `--method lexical` or `--method dense`
to compare rankings. Batch mode creates the index once per run.

## Bring a local collection

Pass `--corpus path/to/file.jsonl` to search or batch. Each UTF-8 line is a JSON
object with a unique `id`, a `source` string (path, document label or URL) and a
`text` passage. Gzip JSONL is accepted. The collection is capped at 1,500 rows,
4 MB unpacked, and 15,000 characters per passage. Batch accepts up to 300
query strings or objects with a `query` field. Each result includes the source
value, a 240-character excerpt, and separate lexical and dense scores. These
scores rank passages and are not probabilities. Keep an independently trusted
source label if citations matter.

## Evaluation and reproduction

See the [model card](MODEL-CARD.md) for the frontier reference, capability map,
benchmark and measured limits. See [data provenance](DATA-PROVENANCE.md) for
the exact corpus and reuse terms. The [evaluation JSON](verified-run/evaluation.json)
records six validation settings and all three official test comparisons.
To retrain, use the pinned training dependencies in a separate environment and
run `python train.py re-created`. Qualification used Python 3.12.16 with one
BLAS/OpenMP thread. Both complete weights and held-out evidence reproduced
byte-for-byte in that configuration.
