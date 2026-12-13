# MetroHour Benchmark v0.1.0

**StackWeft · SW-13-02 Benchmark datasets · Evaluation, verification and assurance · Resource**

A compact, offline chronological benchmark for testing hourly traffic-volume forecasts. It contains **2,014 measured I-94 westbound hourly counts** from MN DOT Automatic Traffic Recorder station 301 within the public UCI Metro Interstate Traffic Volume data. Each record has two columns: source local clock time and reported vehicles during that hour. Use the three fixed CSV partitions to develop on earlier records and measure a model on future records without arbitrary random mixing. No dependency downloads are needed for use.

## Quick start

```sh
python metrolane.py verify
python metrolane.py baseline
python -m unittest -q
```

Python 3.10+. `verify` checks release-pinned CSV bytes, schema, chronological windows, uniqueness and counts; `baseline` verifies before scoring. Supply `--data` to either command for a copy of the versioned split. The pinned manifest and package checksums are separate checks.

## Fixed split

| Partition | Source local interval, start inclusive / end exclusive | Measured hours | Absent clock hours |
| --- | --- | ---: | ---: |
| Train | 2018-04-02 / 2018-05-28 | 1,343 | 1 |
| Validation | 2018-05-28 / 2018-06-11 | 335 | 1 |
| Test | 2018-06-11 / 2018-06-25 | 336 | 0 |

The publisher labels these source-local timestamps CST; this resource preserves clock labels without asserting a UTC conversion. No hour has been synthesized, relabeled, interpolated, or moved between partitions. Within a selected window, upstream rows with identical clock and target values collapse to one hour. Conflicting targets cause reconstruction to fail. The prepared resource omits source weather and holiday columns. This prevents accidentally treating post-event weather observations as known forecast inputs.

The reproducible train-only hour-of-week median baseline has **189.01 vehicles mean absolute error** on the test split and **267.04** on validation. The train global median gives **1,702.03** and **1,731.65** respectively. This is a single-station, twelve-week calendar benchmark, not an estimate of current or geographically general forecasting performance. For your own models, use only features known at forecast time.

## Source and reconstruction

John Hogue (2019), [Metro Interstate Traffic Volume](https://doi.org/10.24432/C5X60B), UCI Machine Learning Repository. [Dataset page and stated CC BY 4.0 terms](https://archive.ics.uci.edu/dataset/492/metro+interstate+traffic+volume). The repository describes hourly counts at MN DOT station 301. Original count values are preserved. The included data files are a selection and tabular adaptation under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), separate from the MIT software. No weather/holiday records or full upstream archive are shipped.

Download the [upstream ZIP](https://archive.ics.uci.edu/static/public/492/metro+interstate+traffic+volume.zip), then run:

```sh
python metrolane.py rebuild "metro+interstate+traffic+volume.zip" rebuilt-data
python metrolane.py baseline --data rebuilt-data
```

The archive SHA-256 is `b99aeabcbd6cc86f642da3a79d90883425798f58abd3b3302da2fa19dda73768`, and the original gzip member SHA-256 is `0b3679ac15173f79c6dc6c5ef8a0798d806fa5c5d7f05c84a5fa711bd1b05f07`. Stage requires an absent output directory. The reconstruction verifies the regenerated CSVs and manifest against this release; a modified upstream archive is intentionally rejected.

Original CLI and documentation: MIT. Adapted traffic rows: CC BY 4.0. **Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
