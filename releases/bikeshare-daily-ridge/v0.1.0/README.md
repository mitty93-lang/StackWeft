# Bikeshare Daily Ridge · v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

A trained day-ahead rental model for the historical UCI Capital Bikeshare benchmark. Complete weights, source, and data provenance are included. **The trained model was not promoted:** on the final 122 observations its MAE was 990.19 rentals, versus 916.40 for yesterday's count.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python inference.py verified-run/weights.json verified-run/example.json --persistence
python -m unittest -q
OPENBLAS_NUM_THREADS=1 python train.py verified-run
```

The first command runs the experiment, the second runs the recommended persistence baseline. Input consists of a target date and the preceding seven actual totals in order from oldest to newest. Each test prediction uses counts observed before its target. This is rolling one-step evaluation, not multi-day forecasting. No realized weather or same-day count enters the model. The package tests historical single-network performance, not current demand. Python 3.10+ inference is dependency-free; training used NumPy 2.3.5.

[Data attribution](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Test evidence](TEST-RESULTS.txt)
