# AssuranceDocket v0.1.0

Assemble a local pre-review evidence docket for an AI release. Pin its manifest externally, confirm the supplied records haven't changed, and see which requirements are missing or held before expanding an approved scope. This is an internal readiness workflow, not a certification process, identity check or external attestation.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-15-05, initial readiness evidence. MIT. Python 3.10+, offline. No new model fitted.

```sh
python -B docket.py demo/manifest.json --sha256 e4c8f3e80a947a4291d6ea041c04ece01c5d7d6ad5b587a1e706022055a840a3 demo --profile historical-study
python -B docket.py demo/manifest.json --sha256 e4c8f3e80a947a4291d6ea041c04ece01c5d7d6ad5b587a1e706022055a840a3 demo --profile expanded-pilot
python -B -m unittest discover -v
```

Genuine public FlowLesson evidence satisfies four declared historical-study requirements. Expanded pilot holds on absent external validation and monitoring plan. An inventory check would accept either because the documents exist. The demonstration-role labels record local test decisions, not real independent reviewers. Author names, claims and findings are self-declared; the program validates pins and the local policy, not the underlying quality of the review. A fully substituted manifest can only be detected with a known external anchor. Exit 0 means ready for internal review, 1 means hold, and 2 means invalid input.

Source data: exact public artifacts pinned to StackWeft artifact commit 097b077a77d8ad192d1b609dfb6371a5f936f950, under releases/flowlesson/v0.1.0. Model card and source notes preserve their project notices; evaluation and reconciliation are original derived evidence from USGS public-domain observations. The [NIST AI RMF](https://doi.org/10.6028/NIST.AI.100-1) informed the evidence categories but does not define these two local profiles or certify them.
