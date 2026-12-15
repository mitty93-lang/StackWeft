# ToleranceDesk Hahn1 model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

This complete model predicts the NIST-recorded copper thermal-expansion response from an input temperature in kelvin, within the fitting range only. The model uses a centered, scaled Chebyshev basis and exports its full polynomial coefficients as finite decimal strings. It is a research export benchmark, not the NIST certified rational model, a materials specification or a safety sign-off.

158 fit observations, 43 development and 35 held out, with identical temperature values always grouped together. Endpoint groups are fit by design so holdout tests interpolation. Development chooses degree eight from a fixed set (2, 3, 4, 6, 8). All 35 held-out MAEs use the same split: fitted degree eight 0.13056, fixed quadratic 1.69238 and constant mean 4.27969 on the publisher response scale. Responses were not used in split construction. There is no evidence for extrapolation or generalization to different material, manufacturing method or lab conditions.

The numerical software gate is a separate reference. It uses NIST's certified rational-function coefficients with decimal arithmetic to test a separate float64 Horner evaluator at ten authentic input points.

[Data and training replay](https://github.com/mitty93-lang/StackWeft/blob/f974c46f382f371a34e7d4ac1415e7d264ba1516/releases/tolerancedesk/v0.1.0/PROVENANCE.md)

[Complete source](https://github.com/mitty93-lang/StackWeft/tree/f974c46f382f371a34e7d4ac1415e7d264ba1516/releases/tolerancedesk/v0.1.0) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/f974c46f382f371a34e7d4ac1415e7d264ba1516/releases/tolerancedesk/StackWeft-tolerancedesk-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/f974c46f382f371a34e7d4ac1415e7d264ba1516/releases/tolerancedesk/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/f974c46f382f371a34e7d4ac1415e7d264ba1516/releases/tolerancedesk/v0.1.0/verified-run/evaluation.json)
