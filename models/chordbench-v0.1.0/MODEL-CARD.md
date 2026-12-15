# ChordBench historical harmony model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Complete fitted transition counts over authentic published Bach chorale harmony labels. Adjacent repeated labels collapse into a single event. Numeric chorale-root families never cross partitions. The deterministic held-out partition contains 5 chorales and 272 chord changes. Top-1 hit 79/272, top-5 hit 170/272 and the fixed training-majority prediction hit 36/272. Fit used 2,760 chord changes. One held-out predecessor had not appeared in training; the model abstains in that case. Scores are observed conditional frequencies, not evidence of quality or stylistic equivalence.

[Exact ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/65c9d406caa3b786e83257fac9aa8c83e3abc77c/releases/chordbench/StackWeft-chordbench-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/65c9d406caa3b786e83257fac9aa8c83e3abc77c/releases/chordbench/v0.1.0/verified-run/weights.json)
