# TransitBench review queue v0.1.2

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Use this opt-in local workflow when reviewing a batch of archived Kepler screening records. It proposes a disposition only when the fitted policy found a reliable route on the development split. It leaves the rest in a review queue and retains the original tree's disposition for comparison. It returns one digest-bound JSON receipt. It does not change the default v0.1.0 or the v0.1.1 tree.

## Run it

    python transit_triage.py queue verified-run/example.json 84996e268a5985645c1c8c70c2f569e32ec56c054670a33713793ac2d3d4271f --out queue.json
    python transit_triage.py verify verified-run/example.json 84996e268a5985645c1c8c70c2f569e32ec56c054670a33713793ac2d3d4271f queue.json

Input is the original TransitBench JSON format, up to 500 distinct archived objects. Each row appears once. The receipt contains the archived object ID, input digest, fitted calibration fraction and the reason for the route. Incomplete or unsupported input gets a review entry, and a modified receipt fails exact replay. Existing output files are not overwritten.

## What was measured

The bundled depth-five tree supplies a score. A fitted monotonic mapping groups equal scores and pools neighboring groups when their class proportions are out of order. Fit that mapping and both class routes using only the original 1,649 supported development rows. Each proposed class had to reach at least 90% observed agreement with at least 30 development observations. The false-positive-like route qualified; no candidate-like route qualified. That class always goes to review.

The frozen test contains 1,578 supported records from separate host stars. The policy proposed a label for 568 (36.0% coverage) and agreed with the archived label on 531 (93.5% of those proposals). It sent 1,010 to review. The always-decide tree agreed on 1,328 of 1,578; it makes a decision on every row, so compare coverage as well as agreement. Labels are historical NASA pipeline dispositions, not independent planetary confirmations.

The ZIP contains all fitted tree, base-transform and calibration data. See [source and terms](PROVENANCE.md) for the NASA CSV and exact digest. Refit without touching the published default:

    python transit_triage.py fit dr25.csv refit

See [the model card](MODEL-CARD-TRIAGE.md) for scope and evaluation.
