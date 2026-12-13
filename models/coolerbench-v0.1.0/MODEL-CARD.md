# CoolerBench · Hydraulic laboratory cooler-condition labels · v0.1.0

**Task.** Predict a known configured cooler condition (3%, 20% or 100% in the source lab nomenclature) from four already recorded temperature traces. The values are test condition labels, not an independently measured percent efficiency or a warning about field equipment.

**Models.** The default is nearest value to the three learned class centroids of average TS2. The experimental shrinkage quadratic discriminant uses 14 features: means, ranges and within-cycle changes from TS1–TS4, plus two mean differences. Complete centroids, transformations and classifier parameters appear in [weights.json](../../releases/coolerbench/v0.1.0/verified-run/weights.json). Other component states were used solely to keep physical-profile groups disjoint; derived cooling power/efficiency, power, flow and pressure never enter either model.

| Fixed test: 12 unseen valve/pump/accumulator combinations | Correct | Accuracy |
| --- | ---: | ---: |
| Mean-TS2 baseline and default | 360 / 360 | 100% |
| Experimental multichannel model before review gating | 360 / 360 | 100% |
| Experimental accepted after gating | 359 / 359 accepted | 100% among accepted |

One source hydraulic rig, 819 fitting cycles / 27 groups, 270 development cycles / 9 groups and 360 test cycles / 12 groups. The original dataset has 2,205 cycles; 756 flagged transitional were excluded. No exact trace duplicates crossed splits. A deterministic hash of the *non-cooler* component configuration isolates the groups, rather than independently sampling adjacent cycles. The development choice was frozen before test comparison. This is not a temporal, multi-rig, on-site or change-in-load test; the source rig's stable temperature differences make the particular task easy. See [evaluation](../../releases/coolerbench/v0.1.0/verified-run/evaluation.json) for confusion matrices and provenance hashes.

**Capability reference.** [Microsoft Fabric predictive maintenance architecture](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/architectures/predictive-maintenance) describes using equipment telemetry to inform maintenance. CoolerBench is an offline bench example with fixed components and no live alarms or control, not a deployment of that system.

**Reproduce.** `python train.py ./replay` downloads the exact ~76.6 MB UCI archive and verifies the five input digests. It fits only from the specified measured channels and stable annotated records. [Source details](../../releases/coolerbench/v0.1.0/PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software MIT; adapted measurements and model artifacts CC BY 4.0.
