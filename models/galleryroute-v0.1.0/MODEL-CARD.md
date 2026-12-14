# GalleryRoute model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

**Intended use:** Assist local documentation triage by retrieving one of six original scikit-learn 1.6.1 example-section labels. The user reviews results and explicitly assigns known sections. No claim of maintainership, authority over categories for other documentation, automatic editing, or content licensing judgments.

**Profile:** Complete open JSON with inverse-document-frequency token weights, sparse fitted category profiles and the development-selected score separation gate. Filename and path are not provided as model inputs. Only tokens from the normalized title and up to 380 prose tokens enter the full profile; the comparator uses title tokens only. Text is parsed as an AST docstring without executing public code.

**Evaluation:** Started with 278 original example files, 275 usable prose documents; exact normalized duplicate title groups were excluded and only six well-sampled sections retained. Whole files were deterministically split section-by-section into 83 fit, 24 development, and 33 holdout. Test full-prose first/top-three hit counts 27/31; title-only 18/26; majority first 9. Development-selected margin 0.025 plus at least two known terms retained 25 test rows, of which 22 matched the source first label. Cohort is a historical, single-repository snapshot, and close conceptual siblings may remain across the split. There are no calibrated probabilities or across-project claims.

Fetch the exact [upstream source](../../releases/galleryroute/v0.1.0/PROVENANCE.md) and run `python galleryroute.py train gallery.zip replay`. Compare all six [verified artifacts](../../releases/galleryroute/v0.1.0/verified-run/), including [full weights](../../releases/galleryroute/v0.1.0/verified-run/weights.json) and [evaluation](../../releases/galleryroute/v0.1.0/verified-run/evaluation.json).
