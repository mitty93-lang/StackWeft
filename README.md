# StackWeft
Free and Open-Sorce AI Resources and Models by Synthicsoft Labs LLC

StackWeft maps AI products, tools, resources and services across the full industry. It also develops and evaluates open-source and open-weight model projects. The initial catalogue contains 30 domains, 180 category records and eight named source-verified offerings.

## First releases

- [AI industry catalogue](releases/catalogue/v0.1.0/README.md) · [ZIP](releases/catalogue/StackWeft-catalogue-v0.1.0.zip) · 7 tests passed
- [Model lab and baseline weights](releases/model-lab/v0.1.0/README.md) · [ZIP](releases/model-lab/StackWeft-model-lab-v0.1.0.zip) · 6 tests passed

The model lab publishes JSON weights, synthetic training and evaluation fixtures and the measured results. Its container profile is included; the training and tests ran locally, not in that container.

[Catalogue data](releases/catalogue/v0.1.0/catalogue-v0.1.0.json) · [Publication evidence](publication/initial-v0.1.0.json) · [License](LICENSE)

- [Real-Data Model Benchmark v0.1.0](releases/real-data-benchmark/v0.1.0/README.md) · [ZIP](releases/real-data-benchmark/StackWeft-real-data-benchmark-v0.1.0.zip) · 6 tests passed.

- [Industry Catalogue v0.1.1](releases/catalogue/v0.1.1/README.md) · [ZIP](releases/catalogue/StackWeft-catalogue-v0.1.1.zip) · 6 tests passed.

[Current catalogue: 30 domains, 181 categories, 24 named offerings](releases/catalogue/v0.1.1/catalogue-v0.1.1.json)

- [Real-Data Nearest Neighbors v0.1.0](releases/real-data-neighbors/v0.1.0/README.md) · [ZIP](releases/real-data-neighbors/StackWeft-real-data-neighbors-v0.1.0.zip) · 6 tests passed.

<!-- stackweft-model-library:start -->
## Model library

![StackWeft model library](assets/model-library.svg)

**Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

### AI Industry Text Classifier · v0.1.0

**Historical synthetic baseline** · Multinomial naive Bayes · **9/9** held out (synthetic fixture)

Reproduce the first local training exercise. [Model card](models/ai-industry-text-nb-v0.1.0/MODEL-CARD.md) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/60a95925bd25c44ed73ec3aa7a98ff6f4f8edebe/releases/model-lab/v0.1.0/verified-run/weights.json) · [Package](https://github.com/mitty93-lang/StackWeft/blob/60a95925bd25c44ed73ec3aa7a98ff6f4f8edebe/releases/model-lab/StackWeft-model-lab-v0.1.0.zip)

### Wine Gaussian Naive Bayes · v0.1.0

**Selected real-data baseline** · Gaussian naive Bayes · **33/34** held out

Classify measurements using the benchmark’s three cultivar labels. [Model card](models/wine-gaussian-nb-v0.1.0/MODEL-CARD.md) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/v0.1.0/verified-run/weights.json) · [Package](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/StackWeft-real-data-benchmark-v0.1.0.zip)

### Wine Nearest Centroid · v0.1.0

**Real-data comparison variant** · Standardized nearest centroid · **33/34** held out

Compare class-centroid distances against the selected benchmark model. [Model card](models/wine-nearest-centroid-v0.1.0/MODEL-CARD.md) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/v0.1.0/verified-run/weights.json) · [Package](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/StackWeft-real-data-benchmark-v0.1.0.zip)

### Wine Nearest Neighbors · v0.1.0

**Experiment · not promoted** · Standardized Euclidean nearest neighbors, k=1 · **30/34** held out

Compare a neighbor-based classifier against the frozen Gaussian baseline. [Model card](models/wine-nearest-neighbors-v0.1.0/MODEL-CARD.md) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/1848979155100c9a9507effde49acbd27909b023/releases/real-data-neighbors/v0.1.0/verified-run/weights.json) · [Package](https://github.com/mitty93-lang/StackWeft/blob/1848979155100c9a9507effde49acbd27909b023/releases/real-data-neighbors/StackWeft-real-data-neighbors-v0.1.0.zip)

[Machine-readable model registry](models/index.json) · [Model release requirements](project/model-release-standard.md)
<!-- stackweft-model-library:end -->
