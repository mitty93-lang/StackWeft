# StrokeAtlas v0.1.0

**Inspect a recorded movement path with both a picture and a text description.** StrokeAtlas is for instructors and researchers reviewing archived two-dimensional hand-movement exercises. It draws the ordered path, labels the start and end without relying on color, and shows the geometry in text. It makes candidate movement-class suggestions when the fitted model has enough evidence. It takes coordinates from a file, not live video.

## Start with real recorded examples

Extract the ZIP and use Python 3.11 or later. Nothing needs installing.

```sh
python strokeatlas.py review verified-run/example.json --output review.json
python strokeatlas.py report verified-run/example.json --output review.html
python -m unittest discover -v
```

Open the generated `review.html` locally. It has no scripts, requests, fonts or external dependencies. JSON includes each path's start, end, bounds and length, the input/model hashes, and candidate archive class numbers. The HTML includes text labels and a shape-coded start/end. For your own comparable path, use 45 ordered pairs of normalized coordinates from zero to one. The tool rejects malformed input and avoids overwriting earlier files.

## What was verified

On 80 distinct held-out trajectories, the selected model got the first class right on **65**, compared with **61** for raw coordinates and **26** for the endpoint only. Raw coordinates had the stronger top-three result, **78** versus **73**. The review gate proposed labels on 55 paths, with 51 first-label matches; the other 25 remained unclassified. These are limited archive measurements from four original performers. This is not Libras translation, sign recognition from video, or an accessibility certification.

[Model card](MODEL-CARD.md) · [Measured data source](PROVENANCE.md) · [Complete model](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Code MIT. Recorded data CC BY 4.0, credited in [NOTICE](NOTICE).
