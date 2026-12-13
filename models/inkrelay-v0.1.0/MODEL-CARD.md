# InkRelay model card

**Input:** normalized pen-down x/y paths for one isolated ASCII lowercase Latin letter, including multiple strokes. **Output:** one proposed letter and two alternatives with a relative-distance review cue. This is text-first, offline assistance for recorded trajectories, not a production assistive device, page OCR, writer identification, photograph recognition, automatic word segmentation, a screen reader, or a workflow validated with assistive-technology users.

## Writer-disjoint benchmark

The 3,120 recorded lowercase samples come from 60 writers. The official 40-writer training partition was divided into 32 fit writers (1,664 letters) and eight development writers (416 letters) by a deterministic external hash of the source's anonymous writer code. The separate, original 20 test writers supplied 1,040 letters. No normalized feature vectors crossed from used training data into the holdout. Choose the prototype count and distance weights against development only, then refit on the 2,080 samples from the official training partition.

| Method | Top 1 | Top 3 |
| --- | ---: | ---: |
| InkRelay (three prototypes per letter with time-ordered path and occupancy) | 809 / 1,040 | 950 / 1,040 |
| Occupancy-only nearest centroid | 605 / 1,040 | 833 / 1,040 |

Error is still material: 231 of 1,040 top-one predictions were wrong. Preview flags use a fixed relative score-gap threshold, not a probability or a validated correctness guarantee. Real new writing devices, line orientation, glyphs outside lowercase ASCII and group-specific performance were not tested. Example IDs are generic and not used as input features.

[Provenance and exact retraining](../../releases/inkrelay/v0.1.0/PROVENANCE.md) · [Complete learned prototypes](../../releases/inkrelay/v0.1.0/verified-run/weights.json) · [Full result including per-letter counts](../../releases/inkrelay/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software and aggregate trained prototypes MIT; source traces and three-sample example CC BY 4.0.
