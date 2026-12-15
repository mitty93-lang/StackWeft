# TideFrames v0.1.0

Turn one day of verified NOAA sea-level observations into a portable animation. Open the included SVG for a labeled time-lapse or share its compact 24-frame GIF preview. The chart can overlay a separately fitted historic harmonic estimate. No network access, browser scripts, accounts or external encoder are needed to generate either file.

    python tideframes.py render data/noaa-hourly.json.gz 2023-04-15 replay.svg --weights verified-run/weights.json
    python tideframes.py gif data/noaa-hourly.json.gz 2023-04-15 replay.gif --weights verified-run/weights.json

Run with Python 3.10 or newer. Omit the weights argument for observations alone; enter --seconds to change playback from 1 to 120 seconds. The generated SVG is labeled and retains both series even when animation is disabled. GIF is a small graphic preview without text labels; use SVG and the data for the units and dates. Existing output is never overwritten. The package rejects missing dates, unverified or incomplete source measurements, mismatched model/snapshot digests and unsupported ranges.

The example uses archived Honolulu conditions on April 15, 2023 UTC, not a forecast for navigation or current decisions. [Model card](MODEL-CARD.md) · [Data and exact rebuild](PROVENANCE.md)

StackWeft SW-19-03 Video and animation creation, isolated measured-data storyboard rendering subset. [Runway Gen-4](https://runwayml.com/research/introducing-runway-gen-4) SWO-0051 is an adjacent market example; TideFrames renders data-based presentation animation, not generative video or Runway API compatibility.
