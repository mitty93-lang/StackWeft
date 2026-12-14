# DotGlyph v0.1.0

DotGlyph creates compact, reproducible handwritten-number sprite sheets for game prototypes, posters and design mockups. Enter digits and a seed; the trained renderer exports a static grayscale SVG with one 16×16 tile per character. It preserves leading zeros, does not require an account, and uses no system font to draw glyphs.

This release implements a focused image-generation capability in StackWeft SW-19-01, the catalogue category that includes generative image products such as [Adobe Firefly SWO-0049](https://www.adobe.com/products/firefly.html). DotGlyph generates digit sprites, not unrestricted prompts or photorealistic images.

## Quick start

Python 3.10+ can render the complete shipped weights without installing anything:

    python dotglyph.py render verified-run/weights.json 0427 912 sprites.svg
    python -m unittest discover -v

Open `sprites.svg` in a browser or vector editor. Use a different seed for variations. Accepted prompts contain one through 32 ASCII digits. Output paths are create-only. For training use Python 3.12 with NumPy 2.3.5:

    python -m pip install --only-binary=:all: -r requirements-training.txt
    OPENBLAS_NUM_THREADS=1 python dotglyph.py train data/semeion.data.gz rebuilt

The model card explains training and what the reconstruction measurements establish.

[Model card](MODEL-CARD.md) · [Source and attribution](PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
