# GarmentCue v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

Turn a batch of plain-background clothing product images into a spreadsheet of suggested categories. Use GarmentCue for first-pass tagging of normalized product photos, or to check how a complete offline image model was trained. The model distinguishes ten apparel and accessory classes. It does not infer brand, size, condition, price or material, and it is not a general fashion-photo classifier.

## Quick start

Extract the ZIP, enter the extracted folder and use Python 3.11+:

```sh
python -m pip install -r requirements.txt
python garmentcue.py verified-run/example.png
python garmentcue.py verified-run/example.png verified-run/example.png --format csv
python -m unittest discover -v
```

The included product image returns **ankle boot**. For a spreadsheet-ready batch, pass as many as 64 one-item grayscale or RGB PNG/JPEG/PGM files. Select `--background light` only for dark garments on a light background; the preprocessing inverts those inputs. It resizes and pads each image to 28×28 grayscale. Close scores trigger a review flag because category guesses can be wrong. The score gap is not a confidence probability. Use the model in the same plain-background setting as its training material. No network, API key or hosted inference after dependencies are installed.

[Model card](MODEL-CARD.md) · [Data rights and source license](DATA-NOTICE.md) · [Verification](TEST-RESULTS.txt).
