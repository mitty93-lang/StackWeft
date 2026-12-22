# StackWeft LocalBatch Native Replay Check v0.1.0
SW-09-07. Recompute a saved deployment batch using its approved, pinned local model and compare its output to the saved receipt. The workflow does not require the original registry or network access.

From the extracted directory:

    python3 -B -m unittest discover -q
    python3 -B replay/verify_integration.py
    python3 -B replay/verify_discrepancy.py
    python3 -I -B replay/replay_check.py --help

Supply --result, --batch, --pack, --job, --model, --version, and --pin. Obtain the expected model manifest SHA-256 independently. Exit 0 means the receipt and native output match; exit 1 means the receipt is consistent and the output differs; exit 2 means evidence or expected context was rejected. Results establish consistency, not execution identity.

Bundled support files are unchanged from LocalBatch deployment 0b06375483d33ca2ddc90c5273ac53a1ac9b8eda and Receipt Check 413dcca296aef0e06b2e54d1cc83596585656333. See packaged provenance, rights and model notices. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Use the report saved by LocalBatch as --result and its original JSON batch as --batch. The pack directory contains registry-manifest.json and the original model files. The --pin must be the SHA-256 of that manifest from your trusted deployment record. The job, model and version come from the job you intended to replay. Keep the original inputs and report for review.

A matched result confirms that rerunning the pinned local model reproduces the recorded output. A discrepancy means that the saved receipt passed its consistency checks while the new inference differs. Inspect both outputs before replacing any saved result. This package does not modify the original registry.
