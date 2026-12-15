# SparseLoom CNAE-9 model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The complete learned architecture is multinomial Naive Bayes with Laplace smoothing, selected on development-only comparisons among Bernoulli, complement and multinomial sparse count variants. It categorizes published anonymized numeric business-description vectors into nine historical CNAE-9 benchmark codes. It does not classify raw Portuguese text; it needs the existing 856-column representation. A benchmark code is not regulatory classification, company identity or a business decision.

The locked held-out model classified **225/237 correctly**, compared with **23/237** for the largest training class. Fit used 651 records, validation used 192. Every vector with the same binary feature support stays in one partition, and cross-label conflicts in a support group are excluded (zero in this corpus). The geographic, entity and vocabulary generality of this historical benchmark are not established; there are no available company IDs for verifying distinct companies across partitions.

The weights contain sparse observed token counts and class totals needed to make predictions locally. Train independently from the exact CC BY 4.0 UCI archive with the instructions in [Provenance](https://github.com/mitty93-lang/StackWeft/blob/bc0b216ac9618f62ec94dddc59af0a0e3f846059/releases/sparseloom/v0.1.0/PROVENANCE.md). The packaged generic training example is a tiny interface demonstration, not the source of these benchmark weights.

[Complete source](https://github.com/mitty93-lang/StackWeft/tree/bc0b216ac9618f62ec94dddc59af0a0e3f846059/releases/sparseloom/v0.1.0) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/bc0b216ac9618f62ec94dddc59af0a0e3f846059/releases/sparseloom/StackWeft-sparseloom-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/bc0b216ac9618f62ec94dddc59af0a0e3f846059/releases/sparseloom/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/bc0b216ac9618f62ec94dddc59af0a0e3f846059/releases/sparseloom/v0.1.0/verified-run/evaluation.json)
