# StackWeft Room Occupancy Tree v0.1.0

Reproduce an aggregate occupied/unoccupied benchmark using four light readings, CO₂ and CO₂ slope. This model does not identify people or accept images, audio or motion signals. It uses a single-room experiment and is not a production occupancy or safety sensor.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -q
curl -fL 'https://archive.ics.uci.edu/static/public/864/room+occupancy+estimation.zip' -o occupancy.zip
python -m pip install -r requirements-training.txt
python train.py occupancy.zip --output replay
```

Both the tree and the single-light baseline got 517/698 held-out rows right and detected 110/291 occupied rows. The three-way chronological split keeps all January records out of training and validation. The result does not support replacing the baseline. The package contains the complete five-node tree, binary32 feature handling, training, inference and evidence. Inference requires Python 3.10+ standard library.

[Data and rights](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
