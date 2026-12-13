# StackWeft release envelope

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

Use this offline helper to bundle the published StackWeft v0.1.29 catalogue and CycleMark releases and keep a verifiable local record of which request produced which bundle. A request has one fixed operation, one release version and a request ID. A separate acknowledgment matches the pending receipt to the exact request and ZIP. It does not identify or authenticate a person, publish a ZIP, make network requests, or connect to a shared runtime. Other release versions require a separately verified pin and are not accepted by this version.

## Quick start

Use Python 3.10 or newer. Download the exact [catalogue and RateLedger ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/cfcc1dec760797d4a624f8b2253f61df72d9a01f/releases/catalogue/StackWeft-catalogue-v0.1.29.zip) and [CycleMark ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/34add6777ce325780bcc1a6fed8a45133104a693/releases/cyclemark/StackWeft-cyclemark-v0.1.0.zip). Place both ZIPs beside the two Python files and the example JSON files. Do not extract those input ZIPs.

Run these in a POSIX shell or Windows Command Prompt (`cmd.exe`) so binary redirection preserves the ZIP. Use the pending receipt only if the first command exits successfully.

```sh
python stackweft_bundle_envelope.py assemble request.example.json StackWeft-catalogue-v0.1.29.zip StackWeft-cyclemark-v0.1.0.zip --emit-bundle > StackWeft-v0.1.29-local.zip 2> pending.json
python stackweft_bundle_envelope.py acknowledge request.example.json pending.json acknowledgment.example.json StackWeft-v0.1.29-local.zip > acknowledged.json
```

The first command creates the 75,784-byte repeatable archive and a receipt with `pending_acknowledgment`. The second verifies the ZIP and request, then writes a separate `acknowledged_locally` receipt. Keep the pending receipt with the bundle; the tool never modifies or removes its inputs. Without `--emit-bundle`, `assemble` prints just the pending receipt to standard output. Both commands return exit code 1 on rejected input.

For a different request ID, copy [request.example.json](request.example.json), then copy `request_id`, `request_sha256` and `pending_receipt_sha256` from the new pending receipt into an acknowledgment JSON with the schema shown in [acknowledgment.example.json](acknowledgment.example.json). JSON object key order does not change its receipt hash. The local bundle is distinct from the published preservation mirror.

[Verification and exact checksums](VERIFICATION.md).
