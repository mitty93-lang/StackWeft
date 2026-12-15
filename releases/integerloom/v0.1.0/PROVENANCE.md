# Data and reproduction

[Wine](https://archive.ics.uci.edu/dataset/109/wine), Aeberhard, S. & Forina, M. (1992), UCI Machine Learning Repository, [DOI 10.24432/C5PC7J](https://doi.org/10.24432/C5PC7J), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The historical source records genuine chemical measurements of three cultivars in an Italian region. Three unaltered numeric measurement rows appear in the renamed feature schema of the example; full upstream records are fetched separately. Original software and fitted weights use MIT; retain the upstream license and credit on fixture measurements.

```sh
curl -fL https://archive.ics.uci.edu/static/public/109/wine.zip -o wine.zip
python integerloom.py train wine.zip 2bae62c4481220623579d4c4fb36b55652b6b75e06e49fa1981b8198362dfdab replay
diff -r verified-run replay
```

The code validates the source digest and all 178 unique complete measurement vectors. Within each class, it sorts by SHA-256 of the canonical fixed-point input tuple; the first floor(class population/4) become holdout. Only training rows fit the centroids and feature scales. The export uses exact rational arithmetic, a 10^12 score quantum and half-even rounding; no parameter selection uses holdout.
