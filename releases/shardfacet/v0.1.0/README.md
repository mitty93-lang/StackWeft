# ShardFacet v0.1.0

Fit a simple centroid classifier across independent local data shards. Each worker produces count-and-sum statistics. The merge checks disjoint contribution IDs before producing reusable weights. It neither starts workers nor contacts a remote machine.

    python shardfacet.py summarize verified-run/shard-a.json > a.json
    python shardfacet.py summarize verified-run/shard-b.json > b.json
    python shardfacet.py merge a.json b.json > local-weights.json
    python shardfacet.py predict verified-run/weights.json verified-run/fixture.json

Python 3.10 or newer. Repeat a shard in the merge to see the overlap refusal. Inputs are arrays of records with an ID, class label and 64 nonnegative integer fixed-point feature counts or measurements. The model returns up to five cosine-ranked labels; it is a descriptor benchmark rather than a field identification service. StackWeft SW-06-04 distributed training, narrow sufficient-statistics merging only.
