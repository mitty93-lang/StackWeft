# PostScope model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

**Intended use:** Reproduce and audit historical aggregate campaign comparisons. Compare a small candidate model and a no-feature historical median on the same posts, then check both against measured outcomes. Not a recommendation engine for paid or organic scheduling, personalized targeting, advertising spend, or present-day performance.

**Model:** Complete ridge coefficients fitted on log(1+Total Interactions), intercept, supported group counts, development error-band width and historical median. Candidate features were format, category, weekday code, six-hour block and a format/category interaction. The model does not ingest post text, post-publication variables, people, exact audience sizes or paid status.

**Evidence:** 500 aggregate post records, chronological by archived month. January–August 309 fit; September–October 96 development to select the model family and an empirical absolute-error reference; November–December 95 final held-out, 87 retained by the fixed train support of at least six same-format/category observations. The development-only choice was ridge penalty four. Held-out model MAE 122.88505747, versus 120.73563218 for the global median and 120.36781609 for a simple format-only alternative. The model improved development MAE but not later test; no superiority claim is warranted. Quantile bands use development residuals and are neither formal intervals nor platform forecasts. All data describe one anonymous page in 2014 and do not identify causal post or promotion effects.

**Replay:** Download the [pinned source](../../releases/postscope/v0.1.0/PROVENANCE.md), train with `python postscope.py train upstream.zip replay`, then compare all six [verified files](../../releases/postscope/v0.1.0/verified-run/). See [exact coefficients](../../releases/postscope/v0.1.0/verified-run/weights.json), [measured evaluation](../../releases/postscope/v0.1.0/verified-run/evaluation.json), and [data notice](../../releases/postscope/v0.1.0/NOTICE).
