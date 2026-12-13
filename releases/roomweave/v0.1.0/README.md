# RoomWeave v0.1.0

RoomWeave checks saved survey measurements and suggests which of four known rooms each measurement came from. Use it to check a labelled indoor sensor survey for duplicate readings and conflicting labels, or to evaluate how well seven anonymous signal-strength columns distinguish the rooms in a published research dataset.

## Quick start

Extract the ZIP, open the folder and use Python 3.11 or newer:

```sh
python roomweave.py audit verified-run/example.csv
python roomweave.py label verified-run/example.csv
python roomweave.py label verified-run/example.csv --baseline
python -m unittest discover -v
```

Audit summarizes each channel's range and median, unique versus duplicate vectors, room counts, and any equal vectors with conflicting room labels. The label command writes one JSON line per input row, including the suggested room, whether the review rule accepted it, and any reasons to inspect it. A low score-share or a value outside the supported training range leaves the accepted room blank. Score-share is a comparison among the model's own classes rather than a calibrated probability.

CSV columns are `signal_1` to `signal_7` in the measured order, followed optionally by `room` (a reference label from 1 to 4). Seven measured values are required; no missing-channel replacement is performed.

RoomWeave runs offline and does not scan Wi-Fi, look up locations, identify access points or follow devices. Its trained room numbers correspond only to the four rooms in the original dataset, not your building. See the [model card](MODEL-CARD.md) and [provenance](PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
