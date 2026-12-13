# StackWeft catalogue v0.1.26 and PromptLedger


**About.** Compare named offerings across 30 AI domains. This candidate preserves 556 previous entries, adds 30 provider-sourced records, and adds PromptLedger for SW-10-02. The CLI validates versioned text contracts, highlights structural changes, and renders local text without a model call. The matching real-data model is RaisinMorph.

**Quick start.** Python 3.10+, no external packages.

```sh
python stackweft.py --category SW-10-02 --offerings --format json
python promptledger.py compare v1.json v2.json --fail-on-breaking
python promptledger.py render v2.json values.json
python -m unittest discover -v
```

The category query returns its existing LangSmith entry and new Prompt Flow variants entry. The prompt comparison returns an additive optional length slot and a text change that still needs review. The catalogue records 586 offerings and 181 categories. Coverage of a provider offering is evidence, not an implementation by StackWeft. Prior releases stay intact.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. See [versioned usage](PROMPTLEDGER.md) and [reconciliation evidence](RECONCILIATION.md).
