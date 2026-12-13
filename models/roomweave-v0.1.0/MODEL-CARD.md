# RoomWeave · Four-room signal classification · v0.1.0

**Model and use.** Per-room Gaussian quadratic discriminant on seven anonymous signal-strength readings, with standardized inputs and class-covariance shrinkage (0.10 selected). The entire fit is included in [verified-run/weights.json](../../releases/roomweave/v0.1.0/verified-run/weights.json). The CLI supports data-quality review and suggests labels for the rooms represented in the known source setup.

| Original-order holdout, 100 readings per room | Correct | Accuracy |
| --- | ---: | ---: |
| RoomWeave covariance classifier | 395/400 | 98.75% |
| Standardized nearest centroid | 376/400 | 94.00% |
| RoomWeave after review rule | 382/386 accepted | 98.96% among accepted |

Data source: authentic UCI Wireless Indoor Localization (2017), Rajen Bhatt, CC BY 4.0. Per room, the first 300 recorded rows were training, the next 100 selected shrinkage, and the last 100 were held out. Duplicate vectors were checked across groups and none overlapped. Rooms and acquisition environment are shared across the parts. No timestamps or device/session IDs are supplied, so results are not an independent test on a different building or device. The fixed review threshold 0.85 (class score-share) and range-check are reported separately from raw accuracy. Confusion matrices and split digests are in [verified-run/evaluation.json](../../releases/roomweave/v0.1.0/verified-run/evaluation.json).

**Related capability.** Google Maps Platform's [Geolocation API](https://developers.google.com/maps/documentation/geolocation/overview) uses Wi-Fi signal information to estimate location. RoomWeave instead works offline and predicts only a nominal label among four previously seen rooms from seven numeric inputs. The measured comparison is to the local nearest-centroid baseline, not the Google service.

**Reproduce.** Run `python train.py ./replay` to fetch and verify the pinned CC BY 4.0 source archive, fit on the fixed blocks, and regenerate weights and evaluation. Read [provenance](../../releases/roomweave/v0.1.0/PROVENANCE.md) for source details.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original source is MIT; trained weights and adapted example measurements are CC BY 4.0.
