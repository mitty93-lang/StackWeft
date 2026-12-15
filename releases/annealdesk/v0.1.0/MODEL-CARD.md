# AnnealDesk v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

AnnealDesk reviews historical steel annealing archive records and suggests the recorded categorical label. Use it to find records for human review, not to certify steel, set process conditions, or infer mechanical properties. It returns a comparative log-score margin, not a calibrated probability. Unknown input categories are marked for review; rows lacking metadata are withheld.

The complete reproducible model is a Laplace-smoothed categorical naïve Bayes classifier fitted on 798 official training rows. It skips unavailable fields marked `?`, treats other literal categories as recorded, and excludes carbon, hardness and strength columns before fitting. Four records with full-feature duplicates in train or preceding test were omitted from the official 100-record test. The remaining 96 produced 91 correct / 77.5% macro recall versus 74 correct / 25% macro recall for always predicting training-majority class 3. Class U scored 1/5. Exact deduplication does not establish plant- or batch-independent testing. No test metrics informed training or parameter selection.

Data: [UCI Annealing](https://archive.ics.uci.edu/dataset/3/annealing), CC BY 4.0. The archive data and names documents are bundled intact; the example removes labels from three actual test records. MIT software; CC BY 4.0 original data and derived counts.
