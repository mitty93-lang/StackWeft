# OriginGraph v0.1.0

OriginGraph checks whether a downloaded StackWeft release belongs to the scheduled run and immutable Git artifact its receipt names. A file checksum alone checks the ZIP bytes. It does not tell you whether the accompanying receipt was changed or whether a receipt binds the wrong scheduled slot. Use this offline tool when importing releases into a local evidence archive or reviewing a disputed release record.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Catalogue SW-14-05, scoped to exact local file provenance for StackWeft regular releases. No model was trained. No service is started, no network contacted, no downloaded archives extracted, and no reviewed code executed.

## Verify a release

Requires Python 3.10+ and its standard library. An authentic LicenseWeft archive and receipt are included. Run this from the extracted OriginGraph directory:

```sh
python -B origingraph.py demo/ledger.json --anchor-sha256 5505fbccdf0012819b5fb217e8eb73c196e37cb94619a9837e4db29e0af89e28 demo
python -B -m unittest discover -v
```

For a real verification, receive the ledger SHA-256 through an independently trusted channel. Computing the starting hash from a possibly replaced ledger does not authenticate it. Each ledger record binds a project slug to a scheduled UTC slot, its artifact commit, the expected archive SHA-256, and the expected receipt SHA-256. Provide `<slug>.zip` and `paired-cycle-<YYYYMMDD>T<HHMM>Z.json` local files under the evidence directory. Records must have distinct scheduled slots; supported StackWeft minutes are :05 and :35.

Exit 0 means all releases matched the supplied anchors and checked receipt semantics; 1 means at least one held; 2 rejects an invalid or mismatched anchor. The JSON report explains each hold, shows both baseline and anchored verdicts, and emits PROV-inspired entities, activity metadata and derivation edges only after each item passes. A passing proof represents commitments relative to the supplied anchor; it is not a cryptographic signature, maintainer identity or CI attestation, standards-conformance certification, or proof that archive contents are safe. The base commit is the receipt's declared parent, not a remotely checked Git edge. Use a local evidence directory that other processes cannot modify during review.

## Qualification

Seven immutable public archive/receipt pairs from 20:05 through 23:05 UTC on 2026-12-15 were downloaded anonymously and independently checked against SHA-256. Genuine input: both verifiers accepted 7/7. Applying one controlled timestamp substitution per authentic receipt while leaving its archive byte-identical: archive-only accepted 7/7, anchored provenance accepted 0/7. Re-anchoring a deliberately incorrect receipt in the isolated test still fails on semantic slot or relationship checks. The bundled historical ledger and benchmark runner reproduce the comparative results; the seven bulk files are downloaded separately, not bundled. `SOURCE.md` defines the exact immutable fetch template. These mutation controls are validation cases, not reported historic events.

Origins: [W3C PROV Data Model](https://www.w3.org/TR/prov-dm/) supplied vocabulary; the report uses a bounded subset of that vocabulary and does not claim general PROV processing. Original code is MIT. The redistributed original LicenseWeft archive preserves its notices and licensing inside the unchanged bytes; see SOURCE.md.
