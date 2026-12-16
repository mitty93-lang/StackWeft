# ComputeWeave v0.1.0

Plan which batch jobs fit on a small worker pool before sending any work to it. Specify a duration estimate, arrival, deadline, worker demand and prerequisites per job; add unavailable workers during maintenance. ComputeWeave produces a feasible plan plus an explicit hold queue, and a separate verifier checks that the proposed schedule respects deadlines, dependency completion and resource capacity. It does not connect to or administer a cluster.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-02-05, initial offline orchestration planning. MIT. Standard-library Python 3.10+.

```sh
python -B computeweave.py bound/workload.json --sha256 8203df9fb0b737162b8cdaf37a0008af949dd7b26455c1f10a3bf89b1a95f92f plan > computed.json
python -B computeweave.py bound/workload.json --sha256 8203df9fb0b737162b8cdaf37a0008af949dd7b26455c1f10a3bf89b1a95f92f verify computed.json --plan-sha256 5f81c97797a4ab8e48eac397735944575f0df7135d538778b706377a0b844fa4
python -B -m unittest discover -v
```

Intervals use integer seconds relative to the workload epoch; end time is exclusive. A planner success means the returned plan is valid and may include held jobs. The verifier proves placement feasibility, not global optimality or impossibility of a held job. First-in-first-out and least-slack are deterministic non-preemptive policies, not optimal solvers. If runtime estimates change, validate the new plan before handing it off.

**Measured stress replay.** Fourteen genuine historical build duration measurements (113–187 seconds each) come from the public StackWeft GitHub Jobs API, retained with exact run, attempt, commit, timestamps and raw response hashes. In the clearly authored scenario (simultaneous arrival, two worker slots, one maintenance interval, seven tight deadlines), least-slack admitted 9 jobs including two tight-deadline jobs; FIFO admitted 7 including zero tight-deadline jobs. Both plans were independently checked at all start and finish boundaries. This describes the scenario, not a real concurrent production deployment or a general optimizer guarantee.

Primary endpoint pattern: [GitHub Actions jobs](https://docs.github.com/en/rest/actions/workflow-jobs), fixed repository, each run/attempt in bound/actual-jobs.json. Downloaded data consisted of public factual job metadata, not logs, actors, commands or private files. The derive script recreates the authored scenario from those pinned saved source responses and the corresponding run list; the projection is sufficient to replay public package planning without network. No new model trained: fourteen records from one type of successful workflow are insufficient for defensible learned runtime estimates.
