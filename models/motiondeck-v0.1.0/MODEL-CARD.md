# MotionDeck model card

**Task:** retrospective classification of five instructed activities from a right lower-arm sensor: walking, stairs, cycling, jogging and running. **Inputs:** summaries of three-axis acceleration and three-axis angular motion, including magnitude, dispersion and periodic energy measured in 100 samples at 50 Hz. **Output:** suggested activity and runner-up with an uncalibrated review cue. Other activities are outside the model’s five-class vocabulary.

## Participant-disjoint benchmark

Fit on six people (900 windows), choose the recipe on two disjoint development people (300), refit on those eight (1,200), and test on the final two previously unseen people (300). Both candidate and comparators use exact same held-out windows. Wearable sample windows are nonoverlapping, restricted to a contiguous label segment, with no exact duplicate feature vector crossing fit/development into test. Test windows within a person are correlated, so this is two independent held-out people, not 300 independent people.

| Method | Correct / 300 | Macro F1 |
| --- | ---: | ---: |
| MotionDeck selected spectral centroid | 286 | 0.95318478 |
| Accelerometer-magnitude centroid | 246 | 0.80243489 |
| Training majority class | 60 | 0.06666667 |

This is retrospective and limited to one labeled research study, one sensor placement and a narrow set of instructed movements. It does not establish fitness, health, unprompted movement, different sensors, or real-time interaction performance. Numerical scores are not verification of wearer intent. No biosignal identities or other body sensors were fitted or packaged.

[Data license and exact training](../../releases/motiondeck/v0.1.0/PROVENANCE.md) · [Complete trained model](../../releases/motiondeck/v0.1.0/verified-run/weights.json) · [Evaluation with per-class counts](../../releases/motiondeck/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and learned parameters MIT; measured source and derived excerpt retain CC BY 4.0 attribution.
