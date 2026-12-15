# FrameReview v0.1.0

Review acoustic-feature batches offline. FrameReview compares the actual number of frames with a learned duration estimate and produces a digest-bound review record. The user, not the model, chooses whether to accept, return, or escalate. The disposition file is created only on explicit command and never overwritten.

    python framereview.py audit verified-run/weights.json verified-run/fixture.json > audit.json
    python framereview.py decide audit.json return disposition.json

Requires Python 3.10 or newer. Inputs contain 3–100 rows with 12 numerical acoustic coefficients per row. The model uses only change between the first and third frames. It does not ingest audio, identify a speaker, judge recording quality or infer anything about a voice. Scope: SW-05-03 expert feedback; local numerical review and explicit disposition rather than a workforce platform.
