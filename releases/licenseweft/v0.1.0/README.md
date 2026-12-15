# LicenseWeft v0.1.0

LicenseWeft gives a software release reviewer an exact answer to a narrow question: does each package's published SPDX declaration contain a branch covered by our written policy? It keeps AND requirements together, compares OR branches separately, and treats a license with an exception as one exact policy atom. Missing declarations remain on HOLD. The result is a review ticket with complete evidence, not a determination of legal rights or obligations.

This release covers the offline declared-metadata policy subset of StackWeft SW-15-04, Legal and licensing services. Unlike rights intake and citation browsing, it works against exact package-version registrations and formal boolean alternatives; it does not infer licences from prose or certify the complete distribution.

## Use the authentic example

Extract the ZIP and use Python 3.10+ with no added runtime dependencies.

    python -B demo.py constrained
    python -B demo.py broadened
    python -B -m unittest discover -v

The examples cover 16 real PyPI package versions. The constrained policy marks 9 eligible under the supplied list and holds 7. An illustrative broadened policy allows four additional precise identifiers, allowing 11 and holding the five releases without an SPDX declaration. The original metadata stayed identical. For cryptography 46.0.3, the approved BSD-3-Clause branch is available even though the example disallows Apache-2.0. For NumPy 2.4.0, all five conjunctive terms must be approved together. These policies are demonstrations, not a company policy or a legal judgment about either package.

For authorized project evidence, pass a manifest of exact package versions and a reviewed policy, plus separate expected SHA-256 pins:

    python -B licenseweft.py manifest.json policy.json --manifest-sha256 EXPECTED_MANIFEST_SHA --policy-sha256 EXPECTED_POLICY_SHA

Review branch results for each package. A matched branch is ELIGIBLE under the supplied list only. Missing, unknown, custom unreviewed, or wholly blocked alternatives are HOLD. Exit 0 means every package matched that list. Exit 3 means at least one requires review. Exit 2 rejects invalid manifest, policy or digest. Independently establish provenance of the declarations, choose a legal interpretation with appropriate guidance, and inspect other notices and file-level terms separately. The tool does not verify package contents, fetch packages or authorize distribution. Operator-provided pins prove identity against known bytes, not authorship.

## Reproducibility and sources

- [SPDX 2.3 Annex D](https://spdx.github.io/spdx-spec/v2.3/SPDX-license-expressions/) describes expression syntax and precedence. LicenseWeft uses a pinned, identifier-only adaptation of [SPDX license-list-data v3.29.0](https://github.com/spdx/license-list-data/tree/v3.29.0/json) and credits SPDX and its contributors. The two original source files and their exact digests are specified in derive.py. That command recreates the compact identifier tables from the full originals. No licence texts or unrelated descriptive data are bundled.
- [PyPI's JSON API](https://docs.pypi.org/api/json/) supplies version-specific publisher metadata. The fixture contains only package names, versions, source URLs, corresponding response hashes and declaration strings (or null), not uploaded distributions or full metadata. Sixteen pre-acquired exact responses independently reproduced every named declaration with **python -B evidence.py snapshots**. Snapshot files are named after their package, e.g. pip.json. Because index metadata can change, a fresh response that differs must remain a distinct new evidence set.
- The independent PyPA packaging canonicalizer accepted all 11 explicit original declarations. Separate tests cover precedence, WITH preservation, unsupported terms, exact evidence hashes, and formula expansion limits. No automatic equivalence of legacy and current license IDs or between WITH exceptions and their base licence is assumed.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original source MIT. Upstream identifier and declaration credit retained. No model training or registry addition.
