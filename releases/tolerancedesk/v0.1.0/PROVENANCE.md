# Provenance

National Institute of Standards and Technology, [StRD Hahn1 dataset](https://itl.nist.gov/div898/strd/nls/data/LINKS/i-hahn1.shtml) and [NIST/SEMATECH Engineering Statistics Handbook, Copper Thermal Expansion](https://www.itl.nist.gov/div898/handbook/pmd/section6/pmd641.htm). The table records 236 measured temperature/response observations from a NIST study. The captured file contains 236 pairs and seven certified rational model parameters. We use the observations to fit our own model and independently use the certified published parameters for the numerical comparison fixture. The archive does not redistribute the full NIST source file, only transformed, attributed benchmark input points and derived numerical outputs. NIST records are credited separately; original utility and weights are MIT.

    curl -fL https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Hahn1.dat -o Hahn1.dat
    python tolerancedesk.py train Hahn1.dat replay
    diff -r verified-run replay
    python nist_fixture.py Hahn1.dat nist-replay
    cmp data/reference.json nist-replay/reference.json
    cmp data/rational-input.json nist-replay/rational-input.json
    python rational_example.py data/rational-input.json > observed.json
    python tolerancedesk.py compare data/reference.json observed.json

Hahn1.dat SHA-256: 7e885af48e18a222033a66cb22b491f0f5bc761b652142c0d9b28132daf63956. Reference inputs are unchanged temperatures; tolerance bounds are original test choices, not claimed NIST calibration uncertainty. The changed candidate intentionally sets one value to zero for a negative test, and is not labeled observed source data.
