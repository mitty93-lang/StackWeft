# ContextParcel historical aggregate reference

Fits a median annual relative change by previous-count magnitude; retained coefficients are complete portable weights. Configure --trained to use the fitted reference; the default is an earlier-validation-selected simple trend. The earlier development period selected the trend before the untouched 2015–2019 holdout.

| 11,038 held-out aggregate name-years | Mean absolute count error |
|---|---:|
| Simple trend (default) | 98.0920457 |
| Fitted growth bins (--trained) | 99.1005091 |
| Last recorded count | 105.6368907 |

Fit: 20,656 cases through 2011. Development: 6,544 cases 2012–2014. The fitted reference incorporates non-holdout data only after selection. Eligibility requires three observed consecutive years with at least 200 preceding-year recorded names. Counts are suppressed by SSA for small source cells. Never interpret results as census totals or predictions about people.

Scope SW-11-06, [Bedrock Knowledge Bases Retrieve](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-how-retrieval.html) SWO-0027 evidence and source reference packing subset only. No hosted index, semantic search, response generation, or exact Bedrock integration.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
