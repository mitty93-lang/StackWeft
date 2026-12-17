# TransitBench v0.1.4 — Resume local human review

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.

Resume an exact existing v0.1.3 review plan without altering archived labels or dispatching anything. Keep the original plan, then prepare `request.json` with exactly `plan` and `ack`. The acknowledgment contains `plan` (the pinned original plan SHA-256), `purpose` (`manual_progress_only`), `completed` (IDs you personally marked reviewed from the selected list), and `window` (UTC start and exclusive expiry as YYYY-MM-DDThh:mm:ssZ). Retain both digests independently. Digests cover each JSON object in UTF-8 with ASCII escaping, keys sorted, no inter-field spaces, and one trailing LF. Run:

```
python -B resume.py --plan-sha256 PLAN_SHA --ack-sha256 ACK_SHA < request.json
python -B -m unittest -q
```

Normal mode checks current local UTC; `--as-of` is historical only and returns counts, not a current worklist. Deferred records cannot be marked complete on this plan. The fixture is the originally published archived Kepler batch at capacity two. Acknowledgments are synthetic tests, not scientific labels or identity authentication. No weights, raws or model changes.
