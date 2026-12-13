# GarmentCue model card

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Scope

GarmentCue tags normalized product images with one of ten apparel categories. This is a narrow instance of [image-input object recognition as documented for ChatGPT](https://help.openai.com/en/articles/8400551-chatgpt-image-inputs-faq), not a benchmark claim against that product. The batch tool implements a first pass for **SW-18-04 Catalog enrichment**; the complete original model is **SW-07-02 Task-specific models**.

The model learns from real labelled Zalando article images. Its training view is small grayscale thumbnails of one isolated object, so field accuracy on backgrounds, models, stacked clothes or modern stock photos was not measured. Similar categories such as shirts and pullovers remain prone to confusion. The review threshold is a tunable score margin, not a guarantee.

## Evaluation

The official Fashion-MNIST split contains 60,000 training and 10,000 test images. A seed-fixed 55,000/5,000 selection split from the training partition chose regularization before the final refit on all 60,000 training images. The official test split was used after selection. GarmentCue classified **8,450/10,000 (84.50%)** correctly, compared with **6,984/10,000 (69.84%)** for nearest centroid on the same normalized descriptors and **1,000/10,000 (10%)** for a constant-class baseline. See the [evaluation record](../../releases/garmentcue/v0.1.0/verified-run/evaluation.json) for the confusion matrix, exact source digests and validation grid.

## Complete model and reproduction

Download the [pinned Zalando files](https://github.com/zalandoresearch/fashion-mnist/tree/b2617bb6d3ffa2e429640350f613e3291e10b141/data/fashion) into `fashion`. Install `requirements.txt`, and run `python train.py fashion replay`. Code and complete ridge weights with 294 pooled luminance and gradient descriptors are included, along with the [weights](../../releases/garmentcue/v0.1.0/verified-run/weights.json) and an [example image](../../releases/garmentcue/v0.1.0/verified-run/example.png). Single-thread training with NumPy 2.3.5 and Pillow 13.0.0 reproduced all five run files byte-for-byte. Keep the [Zalando MIT notice](../../releases/garmentcue/v0.1.0/LICENSE-FASHION-MNIST), the source program's MIT license and the attribution.

[Immutable weights](https://github.com/mitty93-lang/StackWeft/blob/84793a54172e86a0468c3b0ac27c75edd2c4cacf/releases/garmentcue/v0.1.0/verified-run/weights.json) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/84793a54172e86a0468c3b0ac27c75edd2c4cacf/releases/garmentcue/StackWeft-garmentcue-v0.1.0.zip)
