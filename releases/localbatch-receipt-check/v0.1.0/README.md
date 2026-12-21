# LocalBatch portable receipt check

Private SW-09-07 candidate. Checks a stock LocalBatch v0.1.0 JSON result without opening the original scoring workspace, importing its code, loading model weights, or using network access.

```
python -I verify_receipt.py --result saved-result.json --batch original-batch.json \
  --manifest approved-model/registry-manifest.json --pin INDEPENDENT_MANIFEST_SHA256 \
  --job JOB_ID --model MODEL_NAME --version MODEL_VERSION
```

Supply the original batch, expected job/model/version, and model manifest SHA-256 through an independent trusted source. Exit 0 means the published receipt schema is consistent with those values and the returned result. Exit 2 means failed admission or inconsistent evidence. The check does not establish identity, sign a receipt, check the package's weight bytes, or rerun inference.

In an isolated replay, all 11 genuine stock receipts passed, including queued-before-promotion, comparison, and rolled-back versions for both supported models. All 44 altered-result, row-count, missing-adapter, and incorrect-status controls failed.

Credit: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. No repository or release change.

## Run the packaged checks

Run `python -B -m unittest discover -v` from this folder. The tests exercise
the command-line interface with genuine saved LocalBatch results for both
supported adapters, plus altered copies. No models or network are needed.
The exact upstream inputs, provenance, MIT notice, and UCI CC BY 4.0 credits
are preserved in `fixtures/`. The LocalBatch source archive is pinned to
commit `0b06375483d33ca2ddc90c5273ac53a1ac9b8eda` with SHA-256
`46137aea703d61b9dd52244f8c490d736730a5a42aa3eec6b9e0e4d6a5418ed0`.

Paths in the preserved upstream provenance refer to the original LocalBatch archive.
`fixtures/UPSTREAM-LICENSE` preserves its MIT notice.
