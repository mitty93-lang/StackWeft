# StackWeft Model Lab: baseline 0.1.0

Train a local text classifier from scratch, export inspectable JSON weights, and evaluate on a held-out split. The first task labels fixture text as compute, data, or applications. The evaluator compares the classifier against a majority-class baseline and records hashes, configuration, and a confusion matrix.

## Run

```
python lab.py train.jsonl eval.jsonl run-output
python -m unittest -v
```

The command creates a new output directory. It does not overwrite an existing run. The bundled text fixtures were authored as synthetic examples for this release; they contain no third-party model weights or real user data. Scores describe the bundled exercise only.

## Isolated deployment profile

The Containerfile runs the sample as a non-root user. For an isolated execution on an existing Docker host, build the image, then run with network disabled and a read-only root filesystem. Use an output directory writable by UID 65532. Pin the image digest for production reproducibility and keep inputs and outputs in separate mounts.

```
docker build -t stackweft-model-lab:0.1.0 -f Containerfile .
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --pids-limit 32 --memory 256m --cpus 1 -v /absolute/output:/out stackweft-model-lab:0.1.0
```

The included Python run and tests were executed. The container profile was not executed in the current environment. Keep each later iteration's base model, revision, dataset source and redistribution terms, dependencies, seeds, hardware, evaluation results and weights hash in its release receipt.
