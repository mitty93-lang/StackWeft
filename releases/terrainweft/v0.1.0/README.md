# TerrainWeft v0.1.0

Local multispectral batch inspection and classification for the **SW-25-04 Remote sensing** catalogue objective.

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## About

TerrainWeft reads Landsat Statlog-format measurements, checks the row schema,
labels each center pixel and produces a review queue for narrowly split tree votes.
With reference classes, it reports the full confusion matrix as well as aggregate
accuracy and macro F1. The tool serves geospatial education and reproducible
remote-sensing benchmarks. Open code, full weights and public measurements make
the benchmark auditable without a hosted mapping account.

## Run locally

Python 3.10+ is enough for inference. Extract the release ZIP and run:

```sh
python terrain.py data/example.txt
python terrain.py data/sat.tst.gz --labeled --predictions classified.csv
python -m unittest -q
```

Each line has 36 unsigned integers (0–255); pass `--labeled` only when every line
also contains the reference class code as its last value. Channels are four
published bands per cell, with cells in top-left to bottom-right order. Inputs
can be whitespace-delimited plain text or gzip. The implementation streams
batches up to 500,000 rows; it rejects malformed input and preserves any existing
output file. The optional CSV gives one-based row number, prediction, vote count,
vote margin and the review marker. The JSON report gives per-band ranges, class
counts and, with labels, actual-versus-predicted statistics. Default review
threshold is a vote margin below 3, not a calibrated probability.

This release classifies rows prepared in the Statlog layout; it does not ingest
GeoTIFF, recover coordinates, or assess a new sensor/scene. Match the original
four-band order before bringing your own compatible rows.

## Reproduce training

Install the optional versions in `requirements-training.txt` into a separate
Python environment, then run:

```sh
python train.py terrainweft-retrained
```

Compare the output bytes with `verified-run/weights.json` and
`verified-run/evaluation.json`. Training checks the published split fingerprints
first. See [model card](MODEL-CARD.md), [data provenance](DATA-PROVENANCE.md),
and [evaluation record](verified-run/evaluation.json).
