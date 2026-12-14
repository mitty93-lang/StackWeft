# TraceBench v0.1.0

**Turn saved robot measurement traces into a review queue.** A field maintenance technician or lab analyst can load batches of recorded force and torque, review labels suggested from historic examples, and export the cases a person chooses to investigate. The software never connects to a machine, performs a physical action, or decides whether equipment is ready to run.

## Try the included real traces

Extract the ZIP and run these commands from that folder with Python 3.11 or later. No account or packages required.

```sh
python tracebench.py review verified-run/example.json --out review.json
python tracebench.py queue verified-run/example.json review.json verified-run/example-dispositions.json maintenance-queue.json
python -m unittest discover -v
```

The example has one measured trace from each published phase. To review your own data, use the example shape: an ID, phase and exactly 15 ordered samples of six integer channels (`Fx,Fy,Fz,Tx,Ty,Tz`). The recorded sequence and units must be comparable to the published source. Use a separate disposition file with case IDs mapped to `inspect_recording`, `recheck_instrumentation` or `defer`. The queue stores only accepted dispositions, keeps other IDs marked unrouted and rejects changed review output. A candidate label is for review; no label means there was insufficient model evidence, not that the machine is safe.

## What was verified

On 109 separate, nonduplicate archived windows, the model's unrestricted top label matched **80/109** versus **54/109** for a final-sample centroid and **46/109** for a phase-majority baseline. The development-selected review rule surfaced 50 labels, of which 47 matched the archived labels. It left the other 59 unclassified. The archive does not provide robot IDs or acquisition groups, so these results do not establish transfer to new robots, standardized physical thresholds, or plant-ready fault diagnosis.

[Model card](MODEL-CARD.md) · [Data provenance](PROVENANCE.md) · [Complete fitted model](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT software; CC BY 4.0 measurements credited in [NOTICE](NOTICE).
