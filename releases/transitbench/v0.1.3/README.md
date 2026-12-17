# TransitBench v0.1.3 — Bounded human-review plans

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Use on archived Kepler screening records already processed by the fixed v0.1.2 review queue. The plan schedules nothing. It produces a bounded list for a person to review, a deferred list, and a separate list of records needing usable input. It leaves previous proposed labels unchanged and does not call them discoveries. The first pass takes one item per host star before repeat visits. Ordering within a host is stable by archived object ID; the ordering is not a scientific priority score.

    python -B transit_triage.py queue verified-run/example.json 84996e268a5985645c1c8c70c2f569e32ec56c054670a33713793ac2d3d4271f --out queue.json
    python -B review_plan.py verified-run/example.json queue.json 84996e268a5985645c1c8c70c2f569e32ec56c054670a33713793ac2d3d4271f 3 > plan.json
    python -B review_plan.py verified-run/example.json queue.json 84996e268a5985645c1c8c70c2f569e32ec56c054670a33713793ac2d3d4271f 3 --verify plan.json

Use a new output filename; the CLI itself prints to stdout. Both the input batch and the old queue are replayed under the exact published triage policy before the plan is issued. Existing default and weights are byte unchanged. For full retrospective reproduction use `python -B reproduce.py dr25.csv` on the exact NASA source CSV described in PROVENANCE.md (no raw CSV is included). At capacity 200, the held archive's queue covers 200 host stars on the first pass, versus 131 under archived-object-ID order. The complete 1,010-item queue is preserved. This illustrates review breadth only, not improved label accuracy, new observations, or planetary confirmation. Run `python -B -m unittest -q` for local program tests.
