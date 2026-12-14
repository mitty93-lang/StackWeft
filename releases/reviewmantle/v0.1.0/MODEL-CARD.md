# ReviewMantle model card

**Purpose.** Make an auditable dossier for review of numeric model outputs, with measured context, reason-coded explicit reviewer dispositions, and exact replay. SW-13-04 Expert output review and SW-07-02 trained models. [Microsoft Foundry human evaluation](https://learn.microsoft.com/en-us/azure/ai-foundry/observability/how-to/human-evaluation?view=foundry) documents structured reviewer feedback on model outputs. ReviewMantle maps that narrow review function to local numeric records; no hosted integration, external reviewer or approval is claimed.

**Model and measured data.** Predict a monthly atmospheric CO₂ value based on the preceding year’s same month and annual changes in the three immediately preceding months. The current/target observation is excluded from model inputs; it is shown only as evidence in the dossier. Seasonal and non-seasonal regression forms were chosen on 120 development months after training on 221 examples. Complete [model weights](verified-run/weights.json) and [evaluation](verified-run/evaluation.json) included. The 90th-percentile fit absolute residual (0.5610 ppm) is a review threshold, not a formal prediction interval.

**Historical held-out results.** 192 exact distinct target months in 2006–2021. MAE: 0.3497152538 ppm fitted, 0.35625 recent annual growth, 1.1853645833 latest month persistence, and 2.2769270833 same month previous year. The small improvement over the strongest measured comparator does not establish a material advantage outside this period/station; adjacent months share inputs. No learned trend or extracted example represents NOAA endorsement, an official NOAA forecast, or expert sign-off.

**Reproduce.** Fetch the byte-pinned original from [provenance](PROVENANCE.md) then `python reviewmantle.py train original.txt replay`. Six exact outputs regenerate. Original code and fitted model MIT, source observation credit NOAA GML and original noted contributors. [Guide](README.md), [attribution](NOTICE).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
