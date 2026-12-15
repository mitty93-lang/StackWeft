# ShardFacet shape-descriptor model

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The complete trained model holds one 64-dimensional integer sum and count per class. Cosine similarity compares observations with class centroid direction. On the 100 Plant Species Leaves dataset, training used 1,200 observed descriptors; 400 distinct rows were held out (every fourth specimen-row within each class). The corpus does not expose independent collection origins for all rows; geographic independence is not claimed. Top-1 classified 184/400 and top-5 contained 290/400 true labels, versus 4/400 for one fixed training-majority class. The four-shard merge exactly reproduces the single-pass fit. No image processing or field decisions are included.

[Exact ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/f0c3d5b983d38af1dc3f193a2da31ca8e05a8065/releases/shardfacet/StackWeft-shardfacet-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/f0c3d5b983d38af1dc3f193a2da31ca8e05a8065/releases/shardfacet/v0.1.0/verified-run/weights.json)
