# Digit Prototypes 8-bit · v0.1.0

**Open weights · CPU inference · 8 × 8 input · 95.7% on the pinned UCI test set**

**Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

| Item | Verified result |
|---|---|
| Method | Eight learned prototypes for each of ten digits |
| Data | Real handwritten measurements, UCI Optdigits, CC BY 4.0 |
| Split | 3,062 training, 761 validation, 1,797 held-out test |
| Initial validation | 692/761 with one prototype per digit |
| Final validation | 735/761 with quantized prototypes |
| Held-out test | 1,720/1,797, versus 1,609/1,797 for the baseline |
| Weights | All 80 64-dimensional uint8 prototypes, 5,120 raw bytes |
| Inference | Python 3.10+, standard library only |
| Training | CPU; NumPy 2.3.5; validation seed 811 |

Use 64 integer pixel values in UCI order, each from 0 to 16. Predictions are integers from 0 to 9. This benchmark does not measure arbitrary photographs, handwriting styles outside the source population, or another image resolution.

[Weight file](verified-run/weights.json) · [Evaluation and split hashes](verified-run/evaluation.json) · [Run locally](README.md) · [Upstream data attribution](DATA-NOTICE.md)
