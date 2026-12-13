# StackWeft catalogue v0.1.28 and EdgeWeight

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

StackWeft maps 646 named AI-industry offerings across 30 domains and 181 categories. This release adds one sourced record per domain. [EdgeWeight](EDGEWEIGHT.md) implements compact int8 storage for local affine-model weights and checks numerical change against the original model. Model teams can measure whether a smaller file meets a specific drift budget without deploying the model or uploading it.

The [coverage ledger](implementation-coverage.json) lists the first-party increments verified against source and the remaining exact catalogue IDs. A market listing or a tested increment does not close an entire category. This release also publishes CriticalWeft, MetroHour Benchmark and FoldFence as separate sibling packages.

## Quick start

Python 3.10+, standard library only. Start with the original measured fixtures in the archive.

```sh
python stackweft.py --category SW-09-02 --offerings --format json
python edge_weight.py pack drive-affine.json > packed.json
python edge_weight.py qualify drive-affine.json packed.json drive-samples.json --max-error 2 --min-agreement 1 --max-ratio .4
python -m unittest discover -v
```

The catalogue query lists GPTQModel and other quantization offerings. The qualification command reports complete-file size and numeric agreement. The included 11,000-sample replay recorded 98.61% top-output agreement and used 13.57% of the canonical float JSON bytes; it is a storage and score comparison, not a device speed or accuracy guarantee. [EdgeWeight usage and data terms](EDGEWEIGHT.md) · [This release's primary sources](cross-domain-round19.json).
