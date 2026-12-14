# StockWindow v0.1.0

Review a four-week stock shortage without connecting to an inventory system. Supply the previous twelve weekly unit counts, current stock, expected arrivals, and your own buffer. The offline tool estimates demand and reports the additional quantity to review. It never places orders.

```sh
python stockwindow.py review verified-run/weights.json verified-run/example.json
OPENBLAS_NUM_THREADS=1 python stockwindow.py train weekly-input.zip rebuilt-model
python -m unittest -q test_stockwindow
```

The included genuine example reports 42.754667 units of forecast demand and 25 units for review with its example inventory settings. See the [model card](MODEL-CARD.md) and [data provenance](PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
