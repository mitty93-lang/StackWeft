# Catalogue evidence and handoff

## Baseline observed

The independently retrieved public `main` ref was `e6a157094948e12c1ed9f9fd74345d717f1ed519`. That immutable commit's README and project configuration agree on `releases/catalogue/v0.1.25/catalogue-v0.1.25.json`. Baseline contains 30 domains, 181 categories and 556 named offerings. The newest release advertised is BatchSpindle and MailSift (catalogue v0.1.25). Recent prior releases listed include PlantOutput and Letterform Voice. Actual bytes were retrieved from `raw.githubusercontent.com` pinned to this full commit.

| Baseline file | SHA-256 |
|---|---|
| README.md | `b6d1d356654e653129216c31bec00171f45683867b63b15f87911988952b1c2f` |
| project/config.json | `0f12ca376e5e9aeac1845e5372d6d3657dfa992774311bd7ead5ed9d1092e696` |
| catalogue JSON v0.1.25 | `0b7627f5b849dad4317efdbe4ac0d54494dc4d59d20b4b8a23995a7f8199c910` |
| publication/index.json | `f287581b29cf94729b37c688239ffea0cd81f6076f6e835391a8785a12ab8de4` |

SW-10-02 is **Prompt versioning**, in Developer platforms and integration, classified as a tool, with `implementation_state: not_started`. The catalogue has one related external record, SWO-0071 LangSmith Prompt Management. That external listing is not existing first-party code or proof that this candidate may be released. PromptLedger v0.1.0 is the original functional increment in this version; historical terms remain unchanged.

## Reconcile next authorized release

1. Resolve public main to an immutable commit again. Compare its README, project config, catalogue JSON, release index, model registry and newest release receipt. If any private candidates or newer public releases claim this category, review purpose and input overlap before allocating publication slot.
2. Check exact IDs, names, provider identity and URLs against live holdings. Confirm every new category reference exists and every cited source supports its specific offering. Check URL redirects and canonical identity rather than duplicating an existing offering with a new path. Preserve previous offerings, catalogue identities, current model registry entries and historical immutable artifacts.
3. Update the intended versioned manifest, receipts and pointers together only when authorized. Recompute SHA-256 for the archive and package members. Re-run the tested package in clean extraction; for a paired StackWeft release also verify its complete new trained model, selected domain evidence and all other current release requirements. This fixture alone does not meet the paired release conditions.
4. Before an authorized ref update, re-fetch main and stop on mismatch. Independently fetch any released immutable artifacts and compare digests, membership and expected test evidence. Record any receipt/check failure without labeling it published.

## Next distinct candidate

**SW-09-06 On-device model optimization**: an offline deployment sizing report for an openly licensed linear-weight model, comparing measured int8 versus float storage and actual held-out prediction agreement on local fixtures. Recheck live and private states first. Do not call this candidate built, tested or scheduled for publication.
