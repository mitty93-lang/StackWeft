# RegistryIntake v0.1.0

Build a local, reviewed list of connectors from a saved Model Context Protocol registry snapshot. Platform teams can compare each advertised connector version against their own approvals before including it in an internal search catalogue. A prior approval for a connector name does not extend to a newer version or a different delivery class.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft catalogue SW-10-05. This is an offline discovery and intake component. It does not install, run, connect to, certify, or test listed providers. Registry declarations are not security reviews or identity proofs. No model was fitted for this release.

## Try the bundled assets

From the extracted directory, run Python 3.10+:

```sh
python -B registryintake.py demo/snapshot.json --snapshot-sha256 43beacd691af41105c4d7d8084c202b3dee92c59067675d234ddce48cf40300f review demo/approval.json --approvals-sha256 14055a4853fe164060c90a3655ab465aa3396a7fe1e26eec3b959e4a32864055
python -B benchmark.py
python -B -m unittest discover -v
```

The report has a clean approved catalogue and separate hold reasons. Holds are normal for an inventory: investigate them rather than enabling the providers. An invalid or pin-mismatched input exits 2 without a usable catalogue. A valid report exits 0 even if it contains holds; consume the explicit catalogue array, not the exit code, for eligibility. `facts` imports official server metadata and exports only factual name, version, status, latest flag and delivery class. It never retains or acts on endpoints, descriptions, packages or instructions.

For an actual deployment review, provide the two independently supplied SHA-256 pins and review only the projected record you intend to approve. `demo/approval.json` illustrates the bounded schema. A `record_sha256` binds the compact sorted-key ASCII JSON projection and its single final newline. Be explicit about allowed delivery classes. This binds metadata facts; it does not bind executable bytes or prove that an implementation meets an internal policy. Only one saved page or a normalized combined projection is expected; absence from a partial page is not evidence of deprecation.

## Measured results

The official registry capture consisted of 100 current version records, including two explicitly inactive versions. An independent SQLite comparison matched all three latest-by-name results and the one exact version eligible under the review policy. The stricter decision held a newer version of a previously reviewed name and a version whose declared delivery class exceeded its approval. Eight isolated CLI tests cover successful review, altered or lost records, deprecation, conflicting latest flags, wrong input pins, extra fields and reproducible reports. See qualification files and [source notes](SOURCE.md).

Original software MIT. The evidence projection retains factual flags and version relationships. Names not used in the demonstration are replaced by consistent pseudonyms. It contains no endpoints, third-party text, code, or packages.
