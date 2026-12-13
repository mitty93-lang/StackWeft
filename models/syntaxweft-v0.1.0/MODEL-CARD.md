# SyntaxWeft · English token labels · v0.1.0

**What it does.** Given a pre-tokenized English sentence, return a machine-readable Universal Dependencies part-of-speech tag for each token. For instance, output can mark a word as a noun, verb or adjective. The grammar labels are specific to UPOS and are not a substitute for a trained language annotator.

**Architecture.** This is a from-scratch, CPU-only sequence model. It combines hashed word, affix, shape, and adjacent-word counts with label transitions, then chooses the highest-scoring whole-sentence label sequence using Viterbi. Features store 64-bit keyed-by-family digests rather than verbatim vocabulary; hashing here is a representation, not an anonymity guarantee. Counts, scales and full label order are portable in `verified-run/weights.json.gz`; no initialization weights, remote inference or proprietary dependencies.

| Official test split · 2,077 sentences | Correct / 25,094 | Accuracy | Macro F1 |
| --- | ---: | ---: | ---: |
| SyntaxWeft | 22,560 | 89.90% | 0.8371 |
| Lexical majority | 20,591 | 82.06% | 0.7520 |

Train: 204,577 tokens. Development: 25,147. Test is the published EWT split held out from fitting and scale selection. Four scale settings were compared on development accuracy; the complete test confusion matrices, validation scores and upstream digests are available in [verified-run/evaluation.json](../../releases/syntaxweft/v0.1.0/verified-run/evaluation.json). The baseline uses the same capped lexical table with global majority for words outside the table. These results are not cross-domain or multilingual evidence.

**Capability reference.** OpenAI [GPT-6.3 Astra Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) demonstrates language-model extraction into JSON constrained by a requested schema. SyntaxWeft offers a fixed and much narrower structured-output contract: label an English input token according to a closed grammar vocabulary. The measured comparison above is against the named local lexical baseline, not GPT and not frontier parity.

**Appropriate use.** Review annotations, research transparent sequence models and teach grammar tagging. Review suggestions for dialects, code-switching, new domains and unfamiliar tokens. SyntaxWeft is not a translator, dependency parser, general assistant or unreviewed decision engine.

**Reproduce.** Use `python train.py ./replay`. It retrieves the three pinned upstream splits only, checks their SHA-256 digests, runs structural validation and repeats the official split evaluation. Compare decompressed weights and the JSON result files to [verified-run](../../releases/syntaxweft/v0.1.0/verified-run/).

Creator: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code MIT; EWT training data, adapted example, and released weights CC BY-SA 4.0. See [provenance](../../releases/syntaxweft/v0.1.0/PROVENANCE.md).
