# Original white-sample laboratory data

Cortez, P., Cerdeira, A., Almeida, F., Matos, T., & Reis, J. (2009). Wine Quality. UCI Machine Learning Repository. [DOI 10.24432/C56S3T](https://doi.org/10.24432/C56S3T); [original data card](https://archive.ics.uci.edu/dataset/186/wine+quality) and dataset terms [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Exact archive: https://archive.ics.uci.edu/static/public/186/wine%2Bquality.zip

Expected SHA-256: `3ed56667f4b828242bd732d7d1dd7f2861e54432239d7fa63877014cbb0304d4`.

The original ZIP includes two analytical tables; we parse only `winequality-white.csv` (4,898 measured rows). Numerical density is the target. The input variables, retaining official column names and units, are residual sugar, alcohol, fixed acidity, chlorides, and total sulfur dioxide. Product names, commercial pricing, sensory quality output, and the separate red-sample table are not used. The worked evaluation republishes a reformatted subset of the already licensed numerical field values and measured density; the complete source ZIP is not bundled.

Groups of identical five-feature tuples were combined when outputs matched and omitted when outcomes conflicted, removing 942 rows. Numeric-vector identity is the grouping key in a deterministic 60/20/20 hash split (2,426/767/763 observed rows), not case-by-case random mixing of duplicate measurements. The archive does not identify production batches or independent laboratory instruments, so the split cannot establish transfer to those settings.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
