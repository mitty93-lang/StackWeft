# WindowTally v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Compare request-order, padding and batch-count tradeoffs before choosing a BatchSpindle reorder window. Supply BatchSpindle JSONL records containing job ID, model, input token count and output reservation. The report gives batch counts, input padding and Pareto-efficient settings across the three minimized dimensions. Window size describes the planner's reorder bound. It is not a latency measurement.

    python window_tally.py example.jsonl --tokens 20 --windows 1 2 4
    python -m unittest -v
    python package.py OUTPUT.zip

The four synthetic jobs produce four batches with zero padding at window 1, two batches with 18 padded tokens at window 2, and two batches with zero padding at window 4. No model or service is contacted. This release adds a comparison workflow to the MIT-licensed BatchSpindle planner from source commit 08ad9e6d61ae68c89bb0775a7f6c36fb393fe2f5. It covers a limited workflow in SW-09-03.

[Triton dynamic batching documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html) describes live scheduler batching and queue-delay controls. WindowTally compares saved workload plans with a job-count window.
