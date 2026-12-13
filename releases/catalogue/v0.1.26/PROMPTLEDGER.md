# PromptLedger v0.1.0

**About.** Developers and release managers can keep versioned local text contracts, review changes before deployment, and reproduce the exact rendered text without running a model. This implementation covers the StackWeft prompt versioning category SW-10-02. It does not evaluate prompt behavior, classify prompt injection or send text to an external system.

**Quick start.** Requires Python 3.8+. No installation, credentials or network required.

```sh
python promptledger.py validate v2.json
python promptledger.py compare v1.json v2.json --fail-on-breaking
python promptledger.py render v2.json values.json --expect-sha256 bdbb89712111a1f78e68d6530dbbc00b477c001c7521b89089b7e0bf87dae116
python -m unittest discover -v
```

Comparison marks the added optional length slot as additive and changed body as needing review. Rendering produces a JSON envelope carrying the exact contract digest and the plain output: a reading note title, a plain style, and a short length.

## Contract format

A UTF-8 JSON object with exactly `schema` (integer 1), `id` (lowercase slug), `version` (three numeric components), `body` (text) and `variables` (object). In a body, `{{slot_name}}` inserts a declared string. Each variable is either `{"required":true}` or `{"required":false,"default":"..."}`. Slot names are ASCII identifiers starting with a letter. Literal replacement is non-recursive, uses no expression language, and does not access attributes, files or environment variables. Double braces are reserved delimiters. Caller values are a separate JSON object of named strings; unexpected values are rejected.

`validate` binds the contract to SHA-256 over a stable compact JSON serialization (sorted keys, UTF-8, no extra whitespace). This tool-specific fingerprint is not a signature. An independent trusted digest lets `render` fail closed on unexpected revisions. Keep secrets and sensitive text out of contracts and CLI examples. The rendered text is **data**: static substitution does not make it trustworthy as instructions to another system.

`compare` requires the same ID and an increasing version. Removing a previously accepted variable or newly requiring an input is structurally breaking. Adding an optional input or removing a requirement is additive. Changes to text or existing optional defaults need behavior review even when the input contracts remain compatible. This simplified numeric version syntax does not implement all of SemVer. Exit codes: 0 valid result, 2 malformed input/invalid hash, 3 structural breaking change if `--fail-on-breaking` was requested. Input files max 256 KiB, body and string values max 64,000 characters, output max 512,000 characters, declarations max 128.

**Creator:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT. Independent implementation; design reference: [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html) for the relationship between version updates and API expectations.
