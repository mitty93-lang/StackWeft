# FrameReview duration model

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Complete single-feature regularized regression for frame count on archived Japanese /ae/ utterances. Fit on 435 observed frame sequences, with 205 observed sequences from three entirely held-out speaker groups. Held-out mean absolute error 4.05306 frames vs 4.4341463 for a fixed training median. Only early acoustic feature movement is modeled; no speaker identifier or sex field is a model input. This small historic study does not establish recording quality, general speech performance or speaker identification. Training-error threshold suggests review only; it cannot accept a record.

[Exact ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/c09535f1b64b4ff07ffde40e5d7e4874a39e57eb/releases/framereview/StackWeft-framereview-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/c09535f1b64b4ff07ffde40e5d7e4874a39e57eb/releases/framereview/v0.1.0/verified-run/weights.json)
