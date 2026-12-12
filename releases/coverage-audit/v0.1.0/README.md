# StackWeft Catalogue Coverage Audit v0.1.0

Catalogue objective: SW-27-06, Public market research.

Use the offline CLI to count categories linked to named offerings, find unmapped category IDs by domain, and compare two catalogue snapshots by stable record ID. Use the report to prioritize catalogue research. A gap indicates that the supplied snapshot has no linked offering for that category. The counts do not measure market share, software availability, or the number of providers in the industry.

Requires Python 3.10 or newer. No dependencies, network access, credentials, or training.

```
python coverage_audit.py snapshots/catalogue-v0.1.1.json --baseline snapshots/catalogue-v0.1.0.json
python -m unittest -v
```

The v0.1.1 snapshot records 24 named offerings across 21 of 181 categories and 13 of 30 domains. The other 160 categories lack a named-offering link in this snapshot. Compared with v0.1.0, the catalogue gained 16 offerings, 11 mapped categories, and 5 mapped domains. See [the JSON receipt](coverage-receipt.json) for counts and IDs.

## Provenance

The bundled snapshots are exact copies of the project's MIT-licensed catalogue. The original sources cited in the snapshots retain their own terms; the ZIP includes no copied third-party pages.

- [Catalogue v0.1.0](https://github.com/mitty93-lang/StackWeft/blob/60a95925bd25c44ed73ec3aa7a98ff6f4f8edebe/releases/catalogue/v0.1.0/catalogue-v0.1.0.json) | SHA-256: 84595abc271cae6971954d697227d22ee44fa7b477225872bf6b896a76d02ad3
- [Catalogue v0.1.1](https://github.com/mitty93-lang/StackWeft/blob/17144c7946c484f4927cd701669f7829d62ea95b/releases/catalogue/v0.1.1/catalogue-v0.1.1.json) | SHA-256: 2d4d314d94efba37454df0a1354440a5a253fb02e4e35f59b267d8d389a1c007

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
