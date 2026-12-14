# TraceBench model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

**Intended use:** Offline review of historical force/torque windows around known robot execution events in the five published measurement phases. Exact phases: approach to grasp, part transfer, part position after transfer failure, approach to release, and movement with a part. No live connection, commands, machine control, root-cause decision, restart approval, or operational safety assurance.

**Learned profile:** Portable JSON with per-phase feature standardization, complete standardized fitted examples grouped by label, and an explicitly documented review threshold. The dev-selected model ranks labels by the closest available three exemplars per class, averaged squared distance, using means and standard deviations of the six measured channels. Terminal-sample centroids, shape features, and centroid versus exemplar families were compared on the development cohort; test data did not select model family or routing threshold. Labels were emitted only where margin was at least 0.35 and distance no more than 1.8 on the fitted feature scale. These scores are not probabilities.

**Evaluation:** 463 archived measured records. Within phase, remove exact duplicates; one remaining conflicting group is excluded. Deterministic stratification by phase and label, with whole raw windows retained: 262 fit, 86 development, 109 held out. Matched ground truth: selected 80/109 and macro recall 0.63665; terminal-sample centroid 54/109 and macro recall 0.45497; phase majority 46/109 and macro recall 0.23810. Review rule labels 50 of 109, correct 47, and omits 59 uncertain cases. Archive ordering and unknown collection batches prevent cross-device or session-generalization claims. A normal label within this data is not a safety or condition assessment.

**Replay:** Download the exact [source provenance](PROVENANCE.md). Run `python tracebench.py train dataset.zip replay`; compare all six files to [verified-run](verified-run/). Complete [weights](verified-run/weights.json), [results](verified-run/evaluation.json), and a genuine example are included.
