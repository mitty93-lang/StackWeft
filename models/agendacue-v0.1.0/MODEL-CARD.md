# AgendaCue meeting request classifier v0.1.0

**Creator:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

**Model.** Independent Bernoulli classifier with Laplace smoothing and complete JSON coefficients over a small fixed vocabulary of English function words, coarse length, and question-mark features. It cannot memorize arbitrary meeting wording in weight names. Its target is an AMI dialogue act annotated as eliciting information, a suggestion, assessment or understanding. It does not detect action-item completion, infer agreement, or diagnose whether a note is actually unresolved.

**Evaluation.** Official manual annotations distributed by the AMI Consortium, CC BY 4.0. Scenario-family IDs exclude all suffixes a–d jointly. SHA-256 family partition places 22 families (66,519 labeled utterances) in fit, four (15,496) in validation, nine (27,662) in final holdout. The threshold is selected on validation only by F1 over fixed quarter-point increments; no part of the holdout is fitted. Counts, split digests, labels, fit and threshold are reproducible. Repeated human participants across different family IDs were not audited.

| Held-out method | F1 | Precision | Recall | True positives | False positives |
| --- | ---: | ---: | ---: | ---: | ---: |
| Any question mark (default) | 0.7305 | 0.7561 | 0.7065 | 1,336 | 431 |
| Fitted selector (opt-in) | 0.7286 | 0.7268 | 0.7303 | 1,381 | 519 |
| Fitted selector, question marks stripped at evaluation | 0.2668 | 0.6879 | 0.1655 | 313 | 142 |
| Always omit | 0 | 0 | 0 | 0 | 0 |

On annotated data the fitted selector found 45 more true requests at the cost of 88 extra false positives. Punctuation-only remains the default by F1. The punctuation-removal ablation is a stress check, not a benchmark on independently produced speech recognition. The archived English scenario meetings do not establish generalization to any organization, languages, policies, or noisier transcripts. Restrict use to human review.

Use `python agendacue.py queue verified-run/example.csv --policy model` after extraction. See [payload documentation](../../releases/agendacue/v0.1.0/README.md), [source provenance](../../releases/agendacue/v0.1.0/PROVENANCE.md), [evaluation](../../releases/agendacue/v0.1.0/verified-run/evaluation.json) and [complete weights](../../releases/agendacue/v0.1.0/verified-run/weights.json).
