# RoomLoad model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

**Purpose:** Estimate a missing combined water-heater/air-conditioner circuit reading only when the same hour has whole-home, kitchen and laundry observations from non-overlapping circuits. The output is provisional, never a replacement measurement. This tool is not a forecast, individual-device disaggregation, safety monitor, or billing system.

**Model:** Machine-readable integer median tables. The selected model conditions on 250 Wh residual-load bins and six-hour clock segments; thin joint bins fall back to residual medians, then weekday/weekend hourly medians. Training requires 18 observations for residual and joint groups. Predictions are clamped between zero and the available physical residual. Out-of-range residuals abstain.

**Data and evaluation:** Raw 2,075,259 minute-level rows, 34,589 clock-hour blocks, 504 incomplete blocks excluded. Whole-home active power is integrated to rounded Wh; submeters are summed. Initial training through June 2009 used 22,082 complete hours. July–December 2009 used 4,395 validation hours. Joint bins won validation (142.54 Wh vs 158.97 residual-only, 246.45 calendar). Train and validate remained chronologically before the final 7,608 eligible 2010 hours used once for evaluation. The true target remained unavailable to prediction. Holdout MAE: joint 125.95715037 Wh, residual-only 137.3568612 Wh, clock 268.5090694 Wh, and all residual 500.36908517 Wh. Coverage is reported on complete eligible hours; actual missing intervals need not resemble that cohort. The historical dataset records one household, not cross-household generalization.

**Reproduce:** Fetch the exact source ZIP, [documented here](../../releases/roomload/v0.1.0/PROVENANCE.md). Run `python roomload.py train upstream.zip replay` and compare all four output files with [verified-run](../../releases/roomload/v0.1.0/verified-run/). The complete [weights](../../releases/roomload/v0.1.0/verified-run/weights.json) and [evaluation](../../releases/roomload/v0.1.0/verified-run/evaluation.json) are provided, with code and an independently testable real example.
