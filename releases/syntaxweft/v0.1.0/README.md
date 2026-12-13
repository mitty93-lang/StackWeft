# SyntaxWeft v0.1.0

SyntaxWeft checks English linguistic training files for structural errors and suggests a grammar label for each token in an English sentence. Use it before feeding a treebank into a training job, when reviewing an annotation export, or when teaching how a small sequence model works. The rules and weights are included, so you can see how the result was produced and run it without sending text to a service.

## Run it locally

With Python 3.11 or newer, extract the ZIP and run:

```sh
python syntaxweft.py audit verified-run/example.conllu
python syntaxweft.py tag verified-run/example.json
python -m unittest discover -v
```

The first command returns one sentence, eight word tokens and no issues. For your own CoNLL-U file, findings show the line and a stable error code; the command exits 2 when it finds structural errors or cannot read the file. The audit checks basic row structure and trees, including IDs, multiword ranges, empty-node placement, missing heads, root count and cycles. It is **not** a complete replacement for the official UD validator and does not validate all enhanced dependency or morphology rules.

The second command accepts `{"tokens":[...]}` and returns one UPOS tag per supplied token. It does not split natural-language text into tokens or understand entire documents. Treat suggestions as draft annotations. No account, extra Python dependencies or network access is needed for tag/audit.

## Qualification

Complete weights and model evidence are in [verified-run](verified-run/). See the [model card](MODEL-CARD.md), [data provenance](PROVENANCE.md), and [NOTICE](NOTICE). Score on the official EWT test split: 22,560/25,094 tokens correctly tagged (89.90%), versus 20,591/25,094 (82.06%) for the lexical-majority baseline. Original release code: MIT. Trained weights and adapted real examples: CC BY-SA 4.0.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
