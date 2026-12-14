# FolioMeasure v0.1.0

FolioMeasure validates the original openly licensed Avila feature dataset and classifies normalized manuscript-layout measurements offline. It is for instructors and digital collections staff who need a reproducible example of routing measured document groups into known classes. Supply the pinned UCI ZIP to check or retrain, or supply a ten-column normalized CSV and the complete exported weights to classify rows.

```sh
python foliomeasure.py predict verified-run/weights.json verified-run/example.csv
python foliomeasure.py inspect avila.zip
python foliomeasure.py train avila.zip new-output
python -m unittest -v test_foliomeasure
```

The first command returns the historical label W on the included real test example. It does not read images or OCR text. [Model card](MODEL-CARD.md) · [Data and licenses](PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
