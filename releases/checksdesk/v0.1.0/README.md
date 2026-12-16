# ChecksDesk v0.1.0

Build an offline incident support queue from a saved StackWeft workflow history. A green latest run does not prove the same code revision ever passed. ChecksDesk distinguishes a confirmed same-revision success, a later success on a different revision, and a failure with no later successful evidence. It records the exact CI run, attempt and failed step for follow-up. It neither retries CI nor sends alerts.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-12-06, offline CI incident evidence and handoff. MIT. Python 3.10+.

```sh
python -B checksdesk.py evidence/actions-facts.json --sha256 8819ba8bff8f0299a56e21847e47e9c1d610acc48c66010b2898cf4a80a208b1
python -B -m unittest discover -v
```

The example returns 1 because follow-up remains. Exit 0 means observed incident recovery evidence on all included failed commits, 1 means unresolved evidence, and 2 means invalid input. A later attempt must start after or at the failed attempt's last recorded update, share workflow/branch/event and match the commit for a recovery. GitHub's update timestamp is used as a conservative available end marker, not as measured repair time. A hold means this snapshot lacks a qualifying match, not that a fault remains live or that anyone caused an outage. The approved repo is fixed; the report constructs click-through URLs from numeric identifiers and interprets no commands.

The actual bounded historical sample contained 102 unique completed attempts after deduplication: 91 successes and 11 failures on one lane. The current badge was green, but all 11 failures lacked a same-commit recovery in the captured window. Independent SQLite matched those 11 decisions, and the GitHub Jobs API supplied the exact failed verification step for all 11. This is a historical evidence queue, not a current incident claim. No prediction model fitted: 11 negative labels from one repository and one workflow do not qualify a separate supervised incident model.

Source: [GitHub REST workflow runs](https://docs.github.com/en/rest/actions/workflow-runs) and [workflow jobs](https://docs.github.com/en/rest/actions/workflow-jobs), captured 2026-12-16 from the public StackWeft repository. Inputs were the latest 100 runs, the bounded failure-only listing and each observed failed attempt's job query; those raw JSON hashes are retained in evidence. Only public factual run IDs, attempt/lane/commit/timing/status and bounded build-step labels are redistributed. It does not include logs, actor identities, messages, contents of failed tasks, or private metadata.
