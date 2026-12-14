# SilhouetteDesk v0.1.0

SilhouetteDesk reviews batches of previously measured object outlines. It labels each item with one of four historical test classes and highlights feature values beyond the training range or near a competing class. Use it to exercise an offline batch-review workflow before connecting one to a real inspection system.

```sh
python silhouettedesk.py audit verified-run/example.json
python -m unittest discover -v
```

Each input array item has a unique `item`, 18 integer `features` in [UCI measurement order](https://archive.ics.uci.edu/dataset/149/statlog+vehicle+silhouettes), and an optional `reference`. Reference labels do not affect predictions. The tool does not read photographs, control cameras, or classify full-size vehicles. Its archived experiments used four physical scale models captured with a laboratory lightbox.

[Model card](MODEL-CARD.md) · [Full trained export](verified-run/weights.json) · [Reproduce from source](PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
