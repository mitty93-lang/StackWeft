# DotGlyph conditional sprite generator v0.1.0

**Use.** Render 16×16 grayscale digit variants for prototypes, illustration or pixel art. A seed samples within the per-digit empirical latent ranges. Output is a self-contained SVG with an accessible title and no active content.

**Complete weights.** Per-digit mean plus six principal component vectors and their marginal training quantiles, published as quantized integers. The model was fit on 1,279 genuine Semeion scanned digits. The 314 held-out exact-image-disjoint samples are the smallest per-class fifth by pixel hash. There are no writer IDs, so this is not a writer-disjoint test.

**Evidence.** Rank-six projection and reconstruction yielded held-out per-pixel MSE 0.10795393 versus 0.17132382 from the class mean alone. Reconstruction measures compression of held-out originals given their labels; it does not measure visual realism of random renders. The four fixed sprites in this release did not exactly match any same-label archived binary tile after thresholding. No claim is made about all possible seeds.

[Complete weights](../../releases/dotglyph/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/dotglyph/v0.1.0/verified-run/evaluation.json) · [Training data and license](../../releases/dotglyph/v0.1.0/PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
