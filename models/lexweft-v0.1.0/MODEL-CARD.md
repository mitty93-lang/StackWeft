# LexWeft · model card

**In plain language.** LexWeft makes a compact numerical fingerprint from
short English technical passages. Enter a question or a passage, and it returns
48 numbers. Compare vectors by cosine similarity to rank related passages,
or use the included hybrid search tool to combine text matches with the model.
For example, embed "Sort a list using a key" or search the packaged Python FAQ
for the existing sorting guidance.

**v0.1.0 · Complete open weights · Local inference**

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## User-facing capability map

Published reference: [OpenAI text-embedding-3-small vector embedding guide](https://developers.openai.com/api/docs/guides/embeddings).

| Published reference behavior | LexWeft v0.1.0 evidence |
|---|---|
| Convert text to a vector | Local CLI exports the entire 48-dimensional normalized vector; full learned parameters and IDF factors are included. |
| Compare vector relatedness for search | Dense-only retrieval using cosine scores; all 89 benchmark query rankings are tested. |
| Use a text embedding in a retrieval application | Offline hybrid ranker blends dense and BM25 channels and reports ranked local source references for inspection. |
| Multilingual breadth, general-domain quality, hosted API, configurable vector dimensions | Outside this model’s capability. No comparative OpenAI benchmark was run. |

The reference names a product capability, not an upstream checkpoint, training
teacher, API dependency, affiliation, or frontier-quality claim.

## Training and evaluation

The standalone model uses 1,670-term sublinear TF-IDF and a 48-dimensional
truncated-SVD projection, fitted on 290 licensed CPython prose passages.
The full projection is exported as quantized little-endian INT16 with
normalized output, with no pickles or runtime dependencies. The hybrid dense
weight (0.5) and projection width were selected from six settings on 49 distinct
FAQ queries. Validation MRR improved from .70028 (first 24-dimensional/.15
setting) to .71652. Neither held-out FAQ file entered training or selection.

| Retrieval method | Top 1 | Top 5 | MRR |
|---|---:|---:|---:|
| Dense only | 22/89 | 52/89 | .39991 |
| BM25 only | 59/89 | 75/89 | .74704 |
| Hybrid | 58/89 | 76/89 | .74525 |

On this test, the hybrid mode found one more correct answer in the first five;
BM25 led in first-place hits and MRR. The embedding is English technical and
vocabulary limited. It represents sense through learned co-occurrence and does
not answer questions, quote its sources as assertions, or infer citations.
An out-of-vocabulary query can yield a zero vector or an empty dense result.

## Files

[Tool guide](../../releases/lexweft/v0.1.0/README.md) · [Full weights](../../releases/lexweft/v0.1.0/verified-run/weights.json) ·
[Evaluation](../../releases/lexweft/v0.1.0/verified-run/evaluation.json) · [Data provenance](../../releases/lexweft/v0.1.0/DATA-PROVENANCE.md)
