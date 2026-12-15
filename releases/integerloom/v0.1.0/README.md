# IntegerLoom v0.1.0

Run a trained dense classifier on CPU with ordinary Python and data-only weights. IntegerLoom validates tensor shapes, checks that any admitted input fits a signed 64-bit accumulation bound, and returns class scores and margins without a numerical runtime.

## Start here

Requires Python 3.10 or newer. From the extracted ZIP:

```sh
python integerloom.py predict verified-run/weights.json verified-run/fixture.json
python -m unittest -v
```

The fixture has three historical held-out chemical measurements. Each JSON row must have exactly the model's declared features, represented by integers or decimal strings with at most six decimal places and absolute value at most 2,000. The JSON envelope declares distinct features and classes, input scale 1,000,000, a coefficient row and offset for each class, and the dataset digest. Add `--pin <known-weights-sha256>` to pin the exact weights. Scores are integer dot products plus offsets; ties use the first declared class. Margins are score differences, not probabilities. Rejected batches produce no standard output.

This qualifies one fully connected fixed-point scoring subset of SW-01-04 CPU runtimes, with [Google XNNPACK](https://github.com/google/XNNPACK) (SWO-0527) as a commercial feature reference. It is not API-compatible with XNNPACK and has no throughput or acceleration claim.
