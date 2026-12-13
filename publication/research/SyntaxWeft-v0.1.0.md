# SyntaxWeft v0.1.0

**Adam Joseph Rivers · SynthicSoft Labs LLC**  
Research software report · 13 December 2026

## What it does

SyntaxWeft audits CoNLL-U sentence annotations and assigns English part-of-speech tags. The tagger runs locally on a CPU. This report documents a narrow tagging benchmark for the exact published version, not a general language-model comparison.

## Method and results

The tagger uses counts derived from word, affix, shape, and neighboring-word features, plus tag transitions. Viterbi decoding selects a tag sequence for the sentence. Training, scale selection, and testing used the official Universal Dependencies English Web Treebank splits from release r2.17. Test data was held out from fitting and scale selection.

| Held-out test · 2,077 sentences | Correct / 25,094 | Accuracy | Macro F1 |
| --- | ---: | ---: | ---: |
| SyntaxWeft | 22,560 | 89.90% | 0.8371 |
| Lexical-majority baseline | 20,591 | 82.06% | 0.7520 |

SyntaxWeft improved held-out accuracy by 7.84 percentage points on this split. The structural audit found no issues in the three pinned splits. The results do not establish cross-domain or multilingual accuracy.

## Reproduce and verify

1. Download the [exact release ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/7b3c64bdfc930d756177c29daf3eb61414f31026/releases/syntaxweft/StackWeft-syntaxweft-v0.1.0.zip) (163,363 bytes).
2. Verify SHA-256: `a6c89f3f25eec67c068fae6ba6514cf259664e8e0ac42887b59b0c23e78b4283`.
3. Follow the [model card and reproduction instructions](https://github.com/mitty93-lang/StackWeft/blob/da55881cca826b5e8182757ea8e61ddafffe06ab/models/syntaxweft-v0.1.0/MODEL-CARD.md). Run `python train.py ./replay` to retrieve the pinned splits, check their hashes, and repeat the evaluation. Compare the weights and evaluation with the packaged outputs.

All nine tests passed from the public ZIP, all 16 file checksums matched, and [GitHub Actions passed](https://github.com/mitty93-lang/StackWeft/actions/runs/49116710546). The package contains original source, complete weights, sample inputs, and evaluation outputs.

## Attribution, rights, and citation

Creator: Adam Joseph Rivers, CEO and Founder, SynthicSoft Labs LLC. Original code is MIT licensed. English-EWT training data, the adapted example, and the published weights carry CC BY-SA 4.0 terms as documented in the release. Preserve the upstream dataset credits.

Suggested citation: Rivers, Adam Joseph. (2026). *SyntaxWeft v0.1.0: English Part-of-Speech Tagging and CoNLL-U Audit* [Research software]. SynthicSoft Labs LLC. Cite the exact release commit and checksum above.

[Public report in the SynthicSoft Release Archive](https://synthicsoft-release-dashboard.trustworthyhydrangea3.chatgpt.site/research/syntaxweft-v0.1.0.html)

This is a research software report, not a peer-reviewed paper.
