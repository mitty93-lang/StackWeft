# AccordDesk v0.1.0

Bring a data collection plan and an approved local agreement register together before any collection, retention, training or export. AccordDesk verifies the cited evidence bytes, matches the exact dataset revision and confirms that the requested purpose, recipient, date and completed obligations are in the approved register. It holds requests on missing evidence, changed scope, expiry or withdrawal. It does not perform a transfer, infer permissions from source text or accept a listing as a contract.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-03-06, collection agreement intake and change-control workflow. MIT; standard-library Python 3.10+, offline. The operational decisions are local policy facts, not legal opinions or source-owner permissions. Existing RightsPin normalizes declared licenses; AccordDesk consumes independently decided controls and enforces their exact scope. No new model; policy decisions are deterministic and twelve reviewed cases do not qualify a learned substitute.

From the extracted archive:

```sh
python -B accords.py fixtures/policy.json fixtures/requests.json fixtures --policy-sha256 523d40da57207107d6cf462070388bd85865d308633cc88d54d6b3c8befa177c --requests-sha256 87d651f0912f4dbd5f618a6f3f809cf2b190210193a77550d00bcea4b461099c
python -B -m unittest discover -v
```

Exit 0 means every listed request passed the chosen local agreements, 1 means at least one hold, and 2 rejects malformed or changed inputs. Use independently supplied digests and grant only the exact scoped combination. For mixed policy outcomes, consume the per-request eligibility rather than the exit code alone.

The 12 example requests are authored workflow cases, not historical collections. Four authentic documented StackWeft source releases supply real underpinning evidence (USGS, NOAA, UCI and PyPI metadata); exact links in fixtures/sources.json. The local example policies deliberately vary restrictions and dates. Dataset-list membership alone would accept 12/12; AccordDesk passes five and holds seven. The expanded policy examples do not restrict or reinterpret the upstream sources' actual rights. No raw subject data, identities, credentials, or new external approval was obtained.
