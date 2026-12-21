# Rivers–KAIROS Conversation Practice

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

An offline humor and timing **practice kit**, not a trained model. Each practice pass rehearses a decision playbook: respect a stop first; deliver corrected or literal facts before any joke; hold humor in uncertainty and high stakes; play one short beat only when low-stakes play is invited. There is no model API, training corpus, model weight, architecture change or runtime integration.

## Run

From this directory, with Python 3.10 or later:

    python -B practice.py matrix.json --validate-only
    python -B practice.py matrix.json
    python -B -m unittest -v

The output shows eligible practice/held-out counts, quarantined IDs and reasons, and fixed-rule comparisons. Four original practice cases are excluded from scoring. Twelve synthetic held-out cases, with distinct source groups and paraphrase families, compare always-joke, always-direct and intent-first. The fixture is authored around these rules: match rates measure agreement with frozen labels, not real conversational humor or generalization.

## Cases and attribution

`matrix.json` includes only original synthetic exercises. Each case declares provenance, grouping, situation, beat, rights, context boundary, action label and short reason. The validator rejects duplicate IDs and split leakage; conservative text checks are not a complete privacy detector. Missing or unapproved rights are quarantined. External works are metadata-only and raw excerpts, private chats, transcripts, voice and third-party media must not be ingested or redistributed by this runner.

`SOURCE-RIGHTS.json` records Project Gutenberg locators for Mark Twain and Oscar Wilde as conceptual practice references and P. G. Wodehouse as a separate literary holdout reference. NASA Apollo 11 is a separate operational reference with its original-mission-transcript rights boundary. The external sources inform documented patterns only; they are not the 12 synthetic evaluated cases. The manifest carries original notes and source links, not copied source dialogue.

See the exact [Synthicsoft attribution license](LICENSE-SYNTHICSOFT-ATTRIBUTION).
