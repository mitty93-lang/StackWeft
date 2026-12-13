# PatchQuant model card

**What it predicts:** one of seven texture regions (brickface, cement, foliage, grass, path, sky or window) from 16 numeric UCI patch measurements. It does not load images or generate segmentation masks. The complete classifier learns two prototypes per label from real outdoor-image measurements, after asinh, standardization and clipping. The number of prototypes is selected on development data only; ties prefer fewer. The float path uses Euclidean squared distance. Signed integer paths use uniform symmetric quantization (4, 6, or 8 bits), ties-to-even rounding and integer squared distance after float preprocessing. The 8-bit accumulator bound is 1,032,256 for 16 features, within signed 32 bits. JSON is an interchange format, not a packed memory footprint or speed benchmark.

| Method | Correct / 1,851 | Agreement with float |
|---|---:|---:|
| Original float | 1,334 | 1,851 |
| 8-bit | 1,337 | 1,843 |
| 6-bit | 1,334 | 1,795 |
| 4-bit | 1,259 | 1,456 |
| One centroid per class | 1,309 | Not evaluated |
| Training majority | 270 | Not evaluated |

Official UCI row partitions: 210 train, 2,100 test. Four duplicate or conflicting rows are excluded from the set of eligible fit/development rows. Within the remaining unique training feature groups, 164 train and 42 development rows are used to compare prototype counts; all 206 are then refitted. Any test row sharing the complete 16-feature vector with an original source-training row is excluded (249). Scores do not establish performance on unseen images: the source reports seven original outdoor images but does not provide image identifiers for a grouped holdout. Patches within an image are correlated; the unit counted is a retained test row. Neither the three-point held-out 8-bit gain nor equal top-line scores demonstrate general improvement or parity. The model does not validate aerial land-cover, novel imagery, or real-time device performance.

[Complete original model](../../releases/patchquant/v0.1.0/verified-run/weights.json) · [Compiled 8-bit model](../../releases/patchquant/v0.1.0/verified-run/int8.json) · [Per-class counts and split hash](../../releases/patchquant/v0.1.0/verified-run/evaluation.json) · [Data and license](../../releases/patchquant/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and fitted parameters MIT; third-party data attribution CC BY 4.0.
