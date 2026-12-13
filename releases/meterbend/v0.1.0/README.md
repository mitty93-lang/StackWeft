# MeterBend v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

Find unusual CPU readings in an exported monitoring log and create a short list to review. MeterBend reads one timestamped CSV, compares each point with earlier readings, and marks points that stand out. It runs offline, reads no live system and sends no alerts. Use it for retrospective CPU chart review; a flag is not a diagnosed incident.

## Quick start

Extract the ZIP. In its folder, run with Python 3.11+ and no extra inference packages:

```sh
python meterbend.py verified-run/example.csv
python meterbend.py verified-run/example.csv --method baseline --review-only --format csv
python -m unittest discover -v
```

The included excerpt yields **44 scored readings** after warm-up. The CSV export shows only rows flagged by the simple baseline. Omit `--review-only` to retain every scored row. The default experimental learned model is selectable with `--method model`. Compare both before treating a flag as useful; the baseline had better point-by-point accuracy in qualification.

## Input and output

Each row has `timestamp,value`; timestamps must use `YYYY-MM-DD HH:MM:SS`, in strict order, with CPU utilization as a number from 0 to 100. Convert timezone upstream and do not mix local clock conventions in a file. The tool needs 12 prior readings plus 24 earlier scores before reporting a point. Gaps longer than 15 minutes reset that history. A configurable cloud connection is neither needed nor supported.

Output `score` is the fraction of earlier local scores that were lower, not a probability. The fixed review rule prevents adjacent bursts from producing alerts at every row. [Model card](MODEL-CARD.md) · [Data notice](DATA-NOTICE.md).
