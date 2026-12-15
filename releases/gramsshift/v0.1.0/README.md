# GramsShift v0.1.0

Find the lowest estimated emissions window for a fixed-length batch job using a local grid-intensity snapshot. Enter a UTC day, earliest and latest half-hour slot, job duration, constant electrical draw and a carbon budget. The planner scores every contiguous candidate, reports projected grams against the earliest alternative, and refuses to recommend a window when none fits. It does not schedule jobs, send traffic, control the grid or change infrastructure.

    python gramsshift.py plan data/neso-snapshot.json.gz verified-run/weights.json verified-run/fixture.json
    python gramsshift.py plan data/neso-snapshot.json.gz verified-run/weights.json data/infeasible.json
    python gramsshift.py plan data/neso-snapshot.json.gz verified-run/weights.json verified-run/fixture.json --method fitted

Python 3.11 or newer. The accepted example recommends 22:00–00:00 UTC for the archival workload, with 1,617 projected grams versus 1,774.5 for the first permitted window. The second exits 1 and reports the minimum candidate without approving it. Bad inputs, out-of-range power, or mismatched weights/snapshot exit 2. A request's last slot is inclusive; slot 0 starts at 00:00 UTC. The optional fitted profile underperformed prior-day persistence, so the default is the prior day. Forecast comparisons are not verified emissions reductions, marginal-emissions estimates or live operational advice.

StackWeft SW-02-06/SWO-0258, narrow passive power-intensity planning subset inspired by the facilities power category and its [Vertiv reference design](https://www.vertiv.com/49eb5c/globalassets/documents/ai-hub-reference-design/vertiv-360ai-reference-design-015.pdf). This does not size power systems, provision cooling or control any data centre.

Supported by National Energy SO Open Data. [Model card](MODEL-CARD.md) · [Data, license and exact calculation](PROVENANCE.md).
