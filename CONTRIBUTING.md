# Contributing to StackWeft

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

## Catalogue

Retain stable category and offering IDs. Add named offerings with their provider, official source and observation date. Treat market records as descriptions, distinct from validated product claims or working StackWeft software. Preserve old versioned catalogues.

## Models

Follow the [model release standard](project/model-release-standard.md). Use openly licensed real data, record its source and hash, and keep evaluation records out of training. Publish the complete model and a reproducible result with a card and a subsection in the model library. Do not commit secrets, unnecessary personal data, or source material without redistribution rights.

## Release checks

1. Create a new versioned source directory and record an exact `SHA256SUMS` manifest.
2. Build the ZIP with `python tools/package_release.py SOURCE OUTPUT.zip`. Repeat the build and compare bytes.
3. Register the ZIP and its SHA-256 in [publication/index.json](publication/index.json).
4. Run `python tools/verify_repository.py --deep` in a clean checkout. It reruns release tests and reproduces held-out scores with committed weights.
5. Publish by a normal fast-forward. Verify the source, ZIP, and public commit. Retain earlier artifacts.
