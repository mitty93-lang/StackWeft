# LexBridge model card

LexBridge suggests previously human-translated German interface labels for an English UI source. It does not generate translations. It uses weighted character trigrams and token overlap to retrieve candidates from 1,903 unique normalized English/German training pairs. Document-frequency weights are fitted from training only. Eight development modules select the score mix and a minimum fuzzy-match score. Eight separate modules provide 945 held-out source messages. Naturally recurring UI wording is allowed because reuse is the task.

| Method | Rows shown for review | German reference among top 3 | German reference first |
| --- | ---: | ---: | ---: |
| Unfiltered token overlap | 945 | 225 | 198 |
| Unfiltered weighted character scorer | 945 | 226 | 199 |
| Selected review filter | 355 | 223 | 197 |

The filtered route displays 590 fewer rows than the unfiltered token baseline, at the expense of two top-three reference matches. This is a precision/workload tradeoff, not higher accuracy overall. A normalized exact-English first match returned the benchmark's reference on 192 rows. The filter's 46 fuzzy-only rows returned the reference in the top three five times; reviewers should verify context carefully. Reference equality is normalized German exact match, not bilingual human judgment. Different valid translations can be counted wrong. No result supports automatically accepting even a same-source match.

The corpus comes from 34 original paired Mozilla Fluent files (68 source files). The model is a first-iteration interface-label aid, not a general translator. It abstains on complex Fluent syntax and writes no translations without explicit keyed approval. No downstream staging or localization service is contacted.

[Weights](../../releases/lexbridge/v0.1.0/verified-run/weights.json) · [Exact evaluation](../../releases/lexbridge/v0.1.0/verified-run/evaluation.json) · [Source and MPL terms](../../releases/lexbridge/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and ranking parameters MIT. Mozilla-authored messages and corresponding source retain MPL 2.0.
