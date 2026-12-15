# ToleranceDesk v0.1.0

Use one offline test gate to catch numeric regressions in calculators, model exports and cross-language rewrites. Give it stable expected IDs, finite decimal values, absolute and relative tolerances, and candidate outputs. It reports precisely which outputs are missing, unexpected or out of tolerance. It never runs or imports candidate code.

    python tolerancedesk.py compare data/reference.json data/candidate-fp64.json
    python tolerancedesk.py compare data/reference.json data/candidate-regression.json
    python tolerancedesk.py predict verified-run/weights.json verified-run/fixture.json

Requires Python 3.10 or newer. Exit 0 is a pass, 1 a well-formed numerical comparison that failed, and 2 invalid input. Use --reference-pin SHA256 to lock expected bytes. The rule is absolute error ≤ max(absolute tolerance, relative tolerance × absolute expected value). Decimal strings preserve input precision; JSON fractional numbers are deliberately not accepted. Unrecognized observation IDs fail rather than being ignored.

The included real benchmark uses ten recorded temperatures from NIST Hahn1 and the publisher's certified rational formula. Decimal expected values are evaluated independently of the shipped FP64 Horner example. One deliberately altered candidate fails. The separately fitted complete model demonstrates export and local inference on measured thermal-expansion data; it is not the source of gate truth.

StackWeft SW-17-02 Software testing support, narrow test verification subset referenced by [Diffblue Cover](https://www.diffblue.com/products/) SWO-0183. ToleranceDesk does not generate enterprise test suites, execute user code, certify engineering results or implement Diffblue compatibility.

[Model card](MODEL-CARD.md) · [Reference and reproducibility](PROVENANCE.md)
