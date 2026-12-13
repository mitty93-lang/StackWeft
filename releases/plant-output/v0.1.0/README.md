# CoilGauge v0.1.0

## About

CoilGauge estimates full-load electrical output in megawatts from four measured inputs: ambient temperature, exhaust vacuum, ambient pressure and relative humidity. It is a compact baseline for energy analysts and model evaluators who want to check nonlinear regression against a familiar linear model. The public release includes complete readable JSON weights, local inference and a reproducible comparison on measured data, so analysts can independently check the result and adapt the code to other authorized benchmark data.

## Quick start

Download and extract the [StackWeft release](https://github.com/mitty93-lang/StackWeft/tree/main/releases/plant-output). In the extracted directory, use Python 3.10 or later. Inference needs only the standard library.

```sh
python inference.py verified-run/example.json
python -m unittest -v
```

The first command prints an `estimated_MW` field. See `verified-run/example-result.json` for the expected estimate and observed value on that test row.

To recreate the weights, install `requirements-training.txt`, download the exact [UCI CSV](https://archive.ics.uci.edu/static/public/294/data.csv), and run `OPENBLAS_NUM_THREADS=1 python train.py data.csv reproduced`. See the [model card](MODEL-CARD.md) for evaluation and supported use and the [data notice](DATA-NOTICE.md) for provenance and terms.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
