# ReportWeft v0.2.0 — Complete source-pinned report workbench

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Publish or hand off the citation-bearing Markdown independently from its source-replay evidence. This tool only creates a local JSON envelope on stdout; neither command publishes or contacts a provider. An envelope binds country, year range, the frozen original reference, the indicator and country metadata digests, and the exact report text hash. A verifier regenerates the full report using the context and sources you provide independently. Editing the report or rehashing altered input alone cannot make it match exact replay.

```
python -B report_envelope.py report indicator.json countries.json verified-run/weights.json 84e989885dce1dbe1285f5261381e56cf8a9d1bb2a942238e8668316e75c54ac KEN 2021 2023 > report.json
python -B report_envelope.py report indicator.json countries.json verified-run/weights.json 84e989885dce1dbe1285f5261381e56cf8a9d1bb2a942238e8668316e75c54ac KEN 2021 2023 --verify report.json
```

The exact original World Bank data versions and terms are described in [PROVENANCE.md](PROVENANCE.md). If today's data differs, use the frozen source version or keep verification held. The `example` mode verifies only the bundled subset; it does not attest that the full World Bank inputs were present. Run `python -B -m unittest -q` for those replay and pin tests. The Kenya and Vietnam full source replays were separately tested. No fitted weights or default method changed.


## Complete offline authoring and verification workflow

This version retains the original fitted reference, training/evaluation
workflow, exact single-report envelope and source evidence. It adds a
reviewable multi-country/year portfolio with each citation-bearing Markdown
report, exact JSON envelope and a deterministic manifest. The ZIP never
contains the full raw indicator or country metadata extracts.

Run the usable included fixture and reproduce the exact archive:

    python -B report_portfolio.py example new-report.zip
    python -B report_portfolio.py example new-report.zip --verify
    python -B -m unittest discover -v

For the original full-source mode, obtain the exact frozen source data
described in PROVENANCE.md, independently pin the request JSON, then run:

    python -B report_portfolio.py full indicator.json countries.json portfolio-request.example.json portfolio.zip --pin REQUEST_SHA256
    python -B report_portfolio.py full indicator.json countries.json portfolio-request.example.json portfolio.zip --pin REQUEST_SHA256 --verify

The supplied request lists Kenya and Vietnam. The independently recorded
request SHA-256 is listed in SHA256SUMS. A supplied request may contain
one to twenty unique country/year scopes (2005–2023). The full source and
frozen weight digests must match exactly. Verification regenerates each
report and the complete ZIP, and compares exact bytes, not a rehashed
changed report. The local output must not exist when building. No external
publication, policy recommendation, forecast or default model change.

The training command reproduced all four original model and evaluation
artifacts byte-for-byte on the original archived World Bank extracts.
The full-source two-country portfolio reproduced both earlier independently
pinned envelope hashes. All 11 shipped native/integration tests passed.
The included fixture is specifically a short source subset, not full-source
qualification. Later changed source snapshots are rejected rather than
silently refitting. Full source extracts are not redistributed in this ZIP.

This is an additive full product upgrade of
[ReportWeft v0.1.1](https://github.com/mitty93-lang/StackWeft/tree/fe5369f45586b9bee872ac8561dc8241f36d272a/releases/reportweft/v0.1.1),
not a new trained model registry entry. Historical MIT grant retained;
new first-party code LicenseRef-NULLIFY-Attribution-1.0 (included in full).
Source World Bank terms remain CC BY 4.0. Adam Joseph Rivers,
CEO & Founder, Synthicsoft Labs LLC. https://github.com/mitty93-lang/NULLIFY.

Rebuild with `python -B package_release.py ../ReportWeft-v0.2.0.zip`.
