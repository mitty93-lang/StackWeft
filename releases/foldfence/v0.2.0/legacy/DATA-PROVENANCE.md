# FoldFence data provenance

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The measured red-wine data come from [UCI Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality), P. Cortez, A. Cerdeira, F. Almeida, T. Matos, and J. Reis (2009), [doi:10.24432/C56S3T](https://doi.org/10.24432/C56S3T), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

`fixtures/wine-excerpt.csv` keeps the measured feature and target values from source data rows 1, 2, 5, and 19. The CSV quoting has been normalized and a demonstration `demo_fold` field added; this is metadata assigned for testing, not part of the dataset. Two measured rows matching all feature values are deliberately assigned different folds to exercise leakage quarantine. Choosing only the measured acidity column demonstrates how an insufficient key creates ambiguous label groups. Neither example changes the measured feature or target values.

[Original UCI archive](https://archive.ics.uci.edu/static/public/186/wine+quality.zip) SHA-256: `3ed56667f4b828242bd732d7d1dd7f2861e54432239d7fa63877014cbb0304d4`.
`winequality-red.csv` SHA-256: `4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e`.

The original tooling and documentation are MIT-licensed. The measured excerpts and value-bearing clean example preserve CC BY 4.0 and attribution. No model or prediction is bundled in this tool.
