# Dataset attribution

Dimitrios Kotzias, Misha Denil, Nando de Freitas, and Padhraic Smyth (2015), *Sentiment Labelled Sentences*, UCI Machine Learning Repository, [DOI 10.24432/C57604](https://doi.org/10.24432/C57604), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The dataset accompanies their KDD 2015 paper *From Group to Individual Labels Using Deep Features*. The original reviews come from Amazon, IMDb, and Yelp. [UCI ZIP](https://archive.ics.uci.edu/static/public/331/sentiment+labelled+sentences.zip), retrieved December 12, 2026, SHA-256 afc26626d710899948693e1a61405dce197f57ffa719fa1130d346b4cc095343.

Changes: decode Yelp as Windows-1252, Amazon and IMDb as UTF-8. Preserve physical newline record boundaries. Unicode-normalize and case-fold, remove URLs and email addresses, retain ASCII alphabetic tokens, and discard blank/duplicate texts and cross-domain or conflicting texts. No account IDs are added. The resulting TSV files and the example remain attributed to the dataset. StackWeft code and weights are MIT.

StackWeft: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
