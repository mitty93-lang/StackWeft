# ReportWeft v0.1.1 — Portable exact report verification

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Publish or hand off the citation-bearing Markdown independently from its source-replay evidence. This tool only creates a local JSON envelope on stdout; neither command publishes or contacts a provider. An envelope binds country, year range, the frozen original reference, the indicator and country metadata digests, and the exact report text hash. A verifier regenerates the full report using the context and sources you provide independently. Editing the report or rehashing altered input alone cannot make it match exact replay.

```
python -B report_envelope.py report indicator.json countries.json verified-run/weights.json 84e989885dce1dbe1285f5261381e56cf8a9d1bb2a942238e8668316e75c54ac KEN 2021 2023 > report.json
python -B report_envelope.py report indicator.json countries.json verified-run/weights.json 84e989885dce1dbe1285f5261381e56cf8a9d1bb2a942238e8668316e75c54ac KEN 2021 2023 --verify report.json
```

The exact original World Bank data versions and terms are described in [PROVENANCE.md](PROVENANCE.md). If today's data differs, use the frozen source version or keep verification held. The `example` mode verifies only the bundled subset; it does not attest that the full World Bank inputs were present. Run `python -B -m unittest -q` for those replay and pin tests. The Kenya and Vietnam full source replays were separately tested. No fitted weights or default method changed.
