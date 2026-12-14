# PaperLoom model card

**Use.** Review-oriented multi-label text categorization for a research catalogue. StackWeft SW-26-06 Open science tools and repositories and SW-07-02 Trained models. [Google Gemini Embedding](https://developers.googleblog.com/en/gemini-embedding-available-gemini-api/) documents text classification as a frontier-model capability. PaperLoom provides a task-specific offline classifier for a 14-tag research taxonomy. It does not use or benchmark against Gemini and makes no parity claim.

**Method.** Complete [JSON weights](../../releases/paperloom/v0.1.0/verified-run/weights.json) contain log-likelihood coefficients fitted to binary word presence in training papers. Candidate title-only, title/abstract word, and word-plus-word-pair features were compared on development. Selection maximized true labels in the first three, then first choice. Counts are per-paper and per-label; scores are not probabilities. Final export needs an explicit decision for every record.

**Evaluation.** UCI AAAI-14 data: 234 fit, 72 development (70 eligible), 90 holdout (86 with qualifying categories), 154 supported holdout tags. Most papers may have multiple groups. The released model recovered 96/154 in the first three, title-only 69/154, popularity 42/154. First choice hit counts 48/86, 32/86, 24/86. Word pairs were 94/154 and 52/86. The development-selected score rule surfaced 86/86 eligible holdout records, of which 48 first choices matched; it is not a reliability guarantee or a reason to bypass review. Unsupported source labels are excluded from the scoring denominator. See the complete [evaluation](../../releases/paperloom/v0.1.0/verified-run/evaluation.json).

**Boundaries.** Papers are from one English-language conference edition; papers can share authors across splits. Some records have several valid absent labels and the archive can be incomplete. The classifier does not determine whether research is novel, valid or independently verified. It supplies taxonomy suggestions, never scholarly citation claims.

**Reproduce.** Download the byte-pinned UCI archive in [provenance](../../releases/paperloom/v0.1.0/PROVENANCE.md). Run `python paperloom.py train primary.zip replay`. Six outputs reproduce from the pinned data. Tooling MIT; source, derivative examples and weights CC BY 4.0. [User guide](../../releases/paperloom/v0.1.0/README.md) and [credits](../../releases/paperloom/v0.1.0/NOTICE).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
